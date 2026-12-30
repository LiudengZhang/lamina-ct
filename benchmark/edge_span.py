"""Compare two fixed strips with one-sided extension on identical masked squares."""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

from lamina import alternative, extend, flow
from lamina.bends import cells

from . import edge_offset, edge_prior, side_transfer
from .edge_fit import EdgeVolume
from .edge_prior import ROOT
from .review_budget import evaluate, largest

BASE = Path(__file__)
PILOT = json.loads(BASE.with_suffix(".json").read_text())
TEST = json.loads(BASE.with_name("edge_span_test.json").read_text())
EARLIER = side_transfer.CASES + edge_offset.CASES
BUNDLE = ROOT / "examples/edge_span.npz"
TABLE = ROOT / "results/edge_span.csv"
METHODS = ("one", "plate", "opp8", "adapt")


def inputs(strip, far):
    """No withheld XYZ are accepted here. Use the same selector as the CLI."""
    seed = np.full((96, 144, 3), -1.0, dtype=float)
    seed[8:88, 8:48] = strip.reshape(80, 40, 3)
    seed[8:88, 128:136] = far
    k, s = extend.select(seed, None, (8, 48), "right", 80, 40, bridge=True, quiet=True)
    return seed, k, s


def fit(mode, seed, k, s, volume):
    if mode == "plate":
        return flow.init(seed, k, s)
    if mode == "adapt":
        # Experimental wider spectrum. Always evaluated separately.
        start = flow.init(seed, k, s)
        d = flow.differences(k)[0]
        pitch = float(np.median(np.linalg.norm(d @ seed[k], axis=1)))
        reg = alternative.rim_penalty(start, k, s, volume, np.zeros(3))
        return flow._fit(
            seed,
            k,
            s,
            volume,
            np.zeros(3),
            reg,
            alternative.PERIODS,
            pitch,
            start=start,
        )
    if mode in ("one", "opp8"):
        return flow.trace(seed, k, s, volume)
    raise ValueError(mode)


def build(mesh, cache, path):
    if path.exists():
        raise FileExistsError(path)
    if (
        side_transfer.draw(mesh, 2026122919, EARLIER) != PILOT
        or side_transfer.draw(mesh, 2026122920, EARLIER + PILOT, width=128) != TEST
    ):
        raise ValueError("Changed window draw")
    data = {}
    for source in side_transfer.SOURCES:
        xyz = side_transfer.get_mesh(mesh, source)
        for case in EARLIER + PILOT + TEST:
            if case["mesh"] != source["mesh"]:
                continue
            prefix = case["name"] + "_"
            r, c = case["origin"]
            factor = 2 ** int(case["ct"].split("/")[-1])
            far = (xyz[r : r + 80, c + 120 : c + 128] - (factor - 1) / 2) / factor
            data[prefix + "far"] = far
            p, k, s = side_transfer.geometry(case, mesh)
            if case not in EARLIER:
                data[prefix + "strip"] = p[k]
                data[prefix + "reference"] = p[s]
            for mode in ("one", "opp8", "adapt"):
                if mode == "one" and case in EARLIER:
                    continue
                args = (
                    (np.where(k[..., None], p, -1.0).astype(float), k, s)
                    if mode == "one"
                    else inputs(p[k], far)
                )
                vol = EdgeVolume(cache, key=case["ct"])
                start = time.process_time()
                pred = fit(mode, *args, vol)
                cpu = time.process_time() - start - vol.read_cpu
                key = prefix + ("" if mode == "one" else mode + "_")
                data[key + "V1"] = pred[args[2]].astype("<f4")
                data[key + "cpu_s"] = round(cpu, 5)
                data[key + "blocks"] = len(vol.seen)
                data[key + "ct_sha256"] = vol.digest.hexdigest()
                print(case["name"], mode, flush=True)
    with path.open("xb") as f:
        np.savez_compressed(f, **data)


def panels(path=BUNDLE):
    with (
        np.load(path) as bundle,
        np.load(edge_prior.PACK) as first,
        np.load(ROOT / "examples" / edge_offset.PACKS[1]) as second,
    ):
        for group, source, windows in (
            ("old", first, side_transfer.CASES),
            ("old", second, edge_offset.CASES),
            ("pilot", bundle, PILOT),
            ("test", bundle, TEST),
        ):
            for _, case, p, n, k, s, q, _ in edge_prior.strip_cases(
                source, windows, group
            ):
                prefix = case["name"] + "_"
                seed, known, target = inputs(q[k], bundle[prefix + "far"])
                yield group, case, p, n, k, s, q, source, bundle, seed, known, target


def predictions(panel):
    _, case, p, n, k, s, q, source, bundle, seed, known, target = panel
    prefix = case["name"] + "_"
    for mode in METHODS:
        data = source if mode == "one" else bundle
        key = prefix + ("" if mode == "one" else mode + "_")
        if mode == "plate":
            start = time.process_time()
            xyz = fit(mode, seed, known, target, None)[target].astype("f4")
            cpu = time.process_time() - start
        else:
            xyz = data[key + "V1"]
            cpu = float(data[key + "cpu_s"])
        # Keep evaluation on the original domain. No boundary credit from extra triangles.
        surface = q.copy()
        surface[s] = xyz
        bad, score, missing = evaluate(p, n, surface, k, s, s, case["spacing_vox"])
        full = seed.copy()
        full[target] = xyz
        yield (
            mode,
            full,
            bad,
            {
                "score": score,
                "missing": missing,
                "bad": int(bad.sum()),
                "largest": largest(bad),
                "failed": int(10 * bad.sum() > s.sum()),
                "bends": len(cells(full, known | target, target)),
                "cpu_s": round(cpu, 5),
                "blocks": 0 if mode == "plate" else int(data[key + "blocks"]),
                "ct_sha256": "" if mode == "plate" else str(data[key + "ct_sha256"]),
            },
        )


def replay(path=BUNDLE):
    for panel in panels(path):
        group, case = panel[:2]
        refs = {}
        for mode, _, bad, stats in predictions(panel):
            refs[mode] = bad
            yield {
                "group": group,
                "case": case["name"],
                "method": mode,
                **stats,
                "fixed": int((refs["one"] & ~bad).sum()),
                "added": int((bad & ~refs["one"]).sum()),
                "vs_plate_fixed": int((refs["plate"] & ~bad).sum())
                if mode != "one"
                else "",
                "vs_plate_added": int((bad & ~refs["plate"]).sum())
                if mode != "one"
                else "",
            }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bundle", type=Path, default=BUNDLE)
    ap.add_argument("--build", nargs=2, type=Path, metavar=("MESH", "CT"))
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()
    if args.build:
        build(*args.build, args.bundle)
    rows = list(replay(args.bundle))
    if args.csv:
        with args.csv.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with TABLE.open() as f:
            for row, old in zip(rows, csv.DictReader(f), strict=True):
                if any(str(v) != old[k] for k, v in row.items() if k != "cpu_s"):
                    raise ValueError(f"Changed fit {row['case']} {row['method']}")
    for group in ("old", "pilot", "test"):
        for mode in METHODS:
            a = [r for r in rows if r["group"] == group and r["method"] == mode]
            print(
                group,
                mode,
                {
                    k: sum(r[k] for r in a)
                    for k in ("failed", "bad", "missing", "fixed", "added")
                },
            )


if __name__ == "__main__":
    main()
