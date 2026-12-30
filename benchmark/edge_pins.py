"""Compare no, one and three far-edge XYZ constraints on common vertices."""

import argparse
import csv
import time
from pathlib import Path

import numpy as np

from lamina import extend, flow

from .edge_fit import EdgeVolume
from .edge_prior import PACK, ROOT, cases
from .review_budget import evaluate, largest

BUNDLE = ROOT / "examples/edge_pins.npz"
TABLE = ROOT / "results/edge_pins.csv"
MODES = ("one", "three", "minus1", "plus1", "minus8", "plus8")
STRESS = tuple("three_" + mode for mode in MODES[2:])
NOISE = dict(zip(MODES, (0, 0, -1, 1, -8, 8), strict=True))
STRESS_PACK = BUNDLE.with_name("edge_stress_center.npz")


def panels():
    for group, case, p, n, k, s, q, _ in cases(PACK):
        if s.sum() == 6400:
            yield ("matched" if group == "development" else group), case, p, n, k, s, q


def sites(s):
    return list(extend.far_sites(np.argwhere(s).min(0), "right", 80))


def seed_for(q, k, s, points, mode):
    """Only receive the requested XYZ rows. No reference normals."""
    pin = np.zeros_like(k)
    xy = sites(s)[: 3 if mode.startswith("three") else 1]
    pin[tuple(np.array(xy).T)] = True
    a = np.where(k[..., None], q, -1.0).astype(float)
    for location, point in zip(xy, points, strict=True):
        a[location] = point
    offset = NOISE[mode.removeprefix("three_")]
    if offset:
        center = np.zeros_like(k)
        center[xy[0]] = True
        normal = flow.axes(q.astype(float), k | s)[center[k | s]][0]
        a[center] = (a[center] + offset * normal).astype("f4")
    return a, k | pin, s & ~pin


def build(cache, bundle, modes=MODES):
    arrays = {}
    for _, case, p, _, k, s, q in panels():
        for mode in modes:
            xy = sites(s)[: 3 if mode.startswith("three") else 1]
            a, known, solve = seed_for(q, k, s, [p[pt] for pt in xy], mode)
            volume = EdgeVolume(cache, key=case.get("ct"))
            start = time.process_time()
            pred = flow.trace(a, known, solve, volume)
            cpu = time.process_time() - start - volume.read_cpu
            prefix = case["name"] + "_" + mode + "_"
            arrays[prefix + "V1"] = pred[s].astype("f4")
            arrays[prefix + "cpu_s"] = round(cpu, 5)
            arrays[prefix + "ct_sha256"] = volume.digest.hexdigest()
            arrays[prefix + "blocks"] = len(volume.seen)
    with bundle.open("xb") as f:
        np.savez_compressed(f, **arrays)


def replay(bundle=BUNDLE, stress=STRESS_PACK):
    from .edge_score import BUNDLE as matched

    with (
        np.load(bundle) as fits,
        np.load(stress) as noisy,
        np.load(matched) as old,
        np.load(PACK) as other,
    ):
        for group, case, p, n, k, s, q in panels():
            grid = s.copy()
            for pt in sites(s):
                grid[pt] = False
            for mode in ("auto", *MODES, *STRESS):
                prefix = case["name"] + "_"
                data = old if group == "matched" else other
                pred = q.copy()
                if mode != "auto":
                    prefix += mode + "_"
                    data = noisy if mode in STRESS else fits
                    pred[s] = data[prefix + "V1"]
                    xy = sites(s)[: 3 if mode.startswith("three") else 1]
                    seed, _, _ = seed_for(q, k, s, [p[pt] for pt in xy], mode)
                    for pt in xy:
                        np.testing.assert_array_equal(pred[pt], seed[pt])
                bad, score, missing = evaluate(
                    p, n, pred, k, s, grid, case["spacing_vox"]
                )
                if mode == "auto":
                    base = bad
                yield {
                    "case": case["name"],
                    "group": group,
                    "method": mode,
                    "scored": int(grid.sum()),
                    "score": score,
                    "missing": missing,
                    "bad": int(bad.sum()),
                    "largest": largest(bad),
                    "fixed": int((base & ~bad).sum()),
                    "added": int((bad & ~base).sum()),
                    "failed": int(10 * bad.sum() > grid.sum()),
                    "cpu_s": round(float(data[prefix + "cpu_s"]), 5),
                    "blocks": int(data[prefix + "blocks"]),
                    "ct_sha256": str(data[prefix + "ct_sha256"]),
                }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bundle", type=Path, default=BUNDLE)
    ap.add_argument("--stress-bundle", type=Path, default=STRESS_PACK)
    ap.add_argument("--build", type=Path, metavar="CT_CACHE")
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()
    if args.build:
        if (
            args.bundle.exists()
            or args.stress_bundle.exists()
            or args.bundle.resolve() == args.stress_bundle.resolve()
        ):
            ap.error("Supply two distinct new bundle paths for a rebuild")
        build(args.build, args.bundle)
        build(args.build, args.stress_bundle, STRESS)
    rows = list(replay(args.bundle, args.stress_bundle))
    if args.csv:
        with args.csv.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with TABLE.open() as f:
            for row, old in zip(rows, csv.DictReader(f), strict=True):
                if any(
                    str(value) != old[key]
                    for key, value in row.items()
                    if key != "cpu_s"
                ):
                    raise ValueError(
                        f"Changed result for {row['case']} {row['method']}"
                    )
    for group in ("pilot", "repeat", "matched"):
        for method in ("auto", *MODES, *STRESS):
            a = [r for r in rows if r["group"] == group and r["method"] == method]
            print(
                group,
                method,
                {
                    k: sum(r[k] for r in a)
                    for k in ("bad", "fixed", "added", "missing", "failed")
                },
            )


if __name__ == "__main__":
    main()
