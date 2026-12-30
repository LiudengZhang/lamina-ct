"""Replay isolated far-edge points with band marching and joint fitting."""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

from lamina import flow
from lamina.bends import cells

from . import edge_pins, edge_prior, side_transfer
from .edge_fit import EdgeVolume
from .edge_prior import ROOT
from .review_budget import evaluate, largest

CASES = json.loads(Path(__file__).with_suffix(".json").read_text())
TABLE = ROOT / "results/edge_offset.csv"
PACKS = ("edge_offset_dev.npz", "edge_offset.npz", "edge_offset_noise.npz")
PAIRS = ("top", "direct_top", "bottom", "direct_bottom")
SITES = {
    "auto": (),
    "top": (1,),
    "bottom": (2,),
    "one": (0,),
    "two": (1, 2),
    "three": (0, 1, 2),
}
SHIFTS = ("minus1", "plus1", "minus8", "plus8")


def seed_for(q, k, s, points, mode, shift):
    """Only the approved strip and explicit XYZ are available to the fit."""
    seed = np.where(k[..., None], q, -1.0).astype(float)
    known = k.copy()
    xy = edge_pins.sites(s)
    for j, point in zip(SITES[mode.removeprefix("direct_")], points, strict=True):
        known[xy[j]] = True
        seed[xy[j]] = point
    if shift:
        if mode not in PAIRS:
            raise ValueError("Perturb one off-center point only")
        point = known & s
        normal = flow.axes(q.astype(float), k | s)[point[k | s]]
        seed[point] = (seed[point] + shift * normal).astype("f4")
    return seed, known, s & ~known


def trials(group):
    if group == "next":
        yield "auto", ""
        for mode in ("one", "three"):
            yield mode, ""
    yield "two", ""
    for shift in ("", *SHIFTS) if group == "next" else ("",):
        for mode in PAIRS:
            yield mode, shift


def request(case, p, k, s, q, mode, shift):
    xy = edge_pins.sites(s)
    points = [p[xy[j]] for j in SITES[mode.removeprefix("direct_")]]
    inputs = seed_for(q, k, s, points, mode, edge_pins.NOISE[shift] if shift else 0)
    prefix = case["name"] + "_"
    if mode != "auto":
        prefix += mode + "_" + (shift + "_" if shift else "")
    return prefix, inputs


def build(mesh, cache, folder):
    if side_transfer.draw(mesh, 2026122918, side_transfer.CASES) != CASES:
        raise ValueError("Different extension windows")
    folder.mkdir(parents=True, exist_ok=False)
    old, new, stress = {}, {}, {}

    def windows():
        for group, case, p, _, k, s, q in edge_pins.panels():
            yield group, case, p, k, s, q
        for case in CASES:
            p, k, s = side_transfer.geometry(case, mesh)
            prefix = case["name"] + "_"
            new[prefix + "strip"] = p[k]
            new[prefix + "reference"] = p[s]
            yield "next", case, p, k, s, np.where(k[..., None], p, -1.0)

    for group, case, p, k, s, q in windows():
        for mode, shift in trials(group):
            dst = stress if shift else new if group == "next" else old
            prefix, args = request(case, p, k, s, q, mode, shift)
            volume = EdgeVolume(cache, key=case.get("ct"))
            start = time.process_time()
            pred = flow.trace(*args, volume, march=mode in ("auto", "top", "bottom"))
            cpu = time.process_time() - start - volume.read_cpu
            dst[prefix + "cpu_s"] = round(cpu, 5)
            dst[prefix + "blocks"] = len(volume.seen)
            dst[prefix + "ct_sha256"] = volume.digest.hexdigest()
            dst[prefix + "V1"] = pred[s].astype("<f4")
            if mode == "auto":
                q[s] = dst[prefix + "V1"]
            print(prefix, flush=True)
    for name, data in zip(PACKS, (old, new, stress), strict=True):
        with (folder / name).open("xb") as f:
            np.savez_compressed(f, **data)


def replay(folder=ROOT / "examples"):
    from itertools import chain

    with (
        np.load(folder / PACKS[0]) as old,
        np.load(folder / PACKS[1]) as new,
        np.load(folder / PACKS[2]) as stress,
    ):
        for group, case, p, n, k, s, q in chain(
            edge_pins.panels(),
            (item[:-1] for item in edge_prior.strip_cases(new, CASES, "next")),
        ):
            grid = s.copy()
            for pt in edge_pins.sites(s):
                grid[pt] = False
            automatic = evaluate(p, n, q, k, s, grid, case["spacing_vox"])[0]
            for mode, shift in trials(group):
                data = stress if shift else new if group == "next" else old
                prefix, (seed, known, solve) = request(case, p, k, s, q, mode, shift)
                pred = q.copy()
                pred[s] = data[prefix + "V1"]
                np.testing.assert_array_equal(pred[known], seed[known])
                bad, score, missing = evaluate(
                    p, n, pred, k, s, grid, case["spacing_vox"]
                )
                if mode in ("top", "bottom"):
                    previous = bad
                direct = mode.startswith("direct_")
                base = previous if direct else automatic
                yield {
                    "case": case["name"],
                    "group": group,
                    "method": mode,
                    "shift": edge_pins.NOISE[shift] if shift else 0,
                    "scored": int(grid.sum()),
                    "traced": int(solve.sum()),
                    "score": score,
                    "missing": missing,
                    "bad": int(bad.sum()),
                    "largest": largest(bad),
                    "bends": len(cells(pred, k | s, s)),
                    "baseline": mode[7:] if direct else "auto",
                    "base_failed": int(10 * base.sum() > grid.sum()),
                    "fixed": int((base & ~bad).sum()),
                    "added": int((bad & ~base).sum()),
                    "failed": int(10 * bad.sum() > grid.sum()),
                    "cpu_s": round(float(data[prefix + "cpu_s"]), 5),
                    "blocks": int(data[prefix + "blocks"]),
                    "ct_sha256": str(data[prefix + "ct_sha256"]),
                }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--folder", type=Path, default=ROOT / "examples")
    ap.add_argument("--build", nargs=2, type=Path, metavar=("MESH_CACHE", "CT_CACHE"))
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()
    if args.build:
        build(*args.build, args.folder)
    rows = list(replay(args.folder))
    if args.csv:
        with args.csv.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with TABLE.open() as f:
            for row, old in zip(rows, csv.DictReader(f), strict=True):
                if any(str(v) != old[k] for k, v in row.items() if k != "cpu_s"):
                    raise ValueError(
                        f"Changed result for {row['case']} {row['method']} {row['shift']}"
                    )
    for group in ("matched", "pilot", "repeat", "next"):
        for delta in (0, -1, 1, -8, 8) if group == "next" else (0,):
            a = [
                r
                for r in rows
                if r["group"] == group
                and r["shift"] == delta
                and r["method"].startswith("direct_")
            ]
            print(
                group,
                delta,
                len(a),
                {
                    k: sum(r[k] for r in a)
                    for k in (
                        "base_failed",
                        "failed",
                        "fixed",
                        "added",
                        "bad",
                        "missing",
                        "bends",
                    )
                },
            )


if __name__ == "__main__":
    main()
