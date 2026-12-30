"""Shift the entire second strip along its own normals before fitting the bridge."""

import argparse
import csv
import time
from pathlib import Path

import numpy as np

from lamina import flow
from lamina.bends import cells

from .edge_fit import EdgeVolume
from .edge_span import ROOT, fit, inputs, panels
from .review_budget import evaluate, largest

BUNDLE = ROOT / "examples/edge_span_stress.npz"
TABLE = ROOT / "results/edge_span_stress.csv"
SHIFTS = (-1, 1, -8, 8)


def shifted(seed, known, delta):
    normal = np.zeros_like(seed)
    normal[known] = flow.axes(seed, known)
    far = np.s_[8:88, 128:136]
    return inputs(seed[8:88, 8:48], (seed[far] + delta * normal[far]).astype("f4"))


def trials():
    for row in panels():
        if row[0] == "test":
            for delta in SHIFTS:
                yield row, delta, row[1]["name"] + f"_{delta}_"


def build(cache, path):
    arrays = {}
    if path.exists():
        raise FileExistsError(path)
    for row, delta, prefix in trials():
        args = shifted(row[-3], row[-2], delta)
        vol = EdgeVolume(cache, key=row[1]["ct"])
        start = time.process_time()
        pred = fit("opp8", *args, vol)
        arrays[prefix + "cpu_s"] = round(time.process_time() - start - vol.read_cpu, 5)
        arrays[prefix + "V1"] = pred[args[2]].astype("f4")
        arrays[prefix + "blocks"] = len(vol.seen)
        arrays[prefix + "ct_sha256"] = vol.digest.hexdigest()
    with path.open("xb") as f:
        np.savez_compressed(f, **arrays)


def replay(path=BUNDLE):
    with np.load(path) as data:
        for row, delta, prefix in trials():
            _, case, p, n, k, s, q, _, exact, seed, known, _ = row
            full, approved, target = shifted(seed, known, delta)
            full[target] = data[prefix + "V1"]
            a = q.copy()
            a[s] = exact[case["name"] + "_opp8_V1"]
            base = evaluate(p, n, a, k, s, s, case["spacing_vox"])[0]
            a[s] = full[target]
            bad, score, missing = evaluate(p, n, a, k, s, s, case["spacing_vox"])
            yield {
                "case": case["name"],
                "shift": delta,
                "bad": int(bad.sum()),
                "missing": missing,
                "score": score,
                "largest": largest(bad),
                "bends": len(cells(full, approved | target, target)),
                "fixed": int((base & ~bad).sum()),
                "added": int((bad & ~base).sum()),
                "base_failed": int(10 * base.sum() > s.sum()),
                "failed": int(10 * bad.sum() > s.sum()),
                "cpu_s": round(float(data[prefix + "cpu_s"]), 5),
                "blocks": int(data[prefix + "blocks"]),
                "ct_sha256": str(data[prefix + "ct_sha256"]),
            }


def evidence(cache, path):
    """Count weak regions and test a rejected correlation screen without labels."""
    from lamina.support import support

    with np.load(path) as noisy:
        for row in panels():
            group, case, _, _, _, _, _, _, data, seed, known, target = row
            left = known.copy()
            left[:, :40] = False
            left[:, 48:] = False
            right = known.copy()
            right[:, :128] = False
            volume = EdgeVolume(cache, key=case["ct"])

            def average(a, mask, volume=volume):
                rays = flow.sample(
                    volume, np.zeros(3), a[mask], flow.axes(a, mask), np.arange(-6, 7)
                )
                return rays.mean(axis=0)

            near = average(seed, left)
            for delta in (0, *SHIFTS):
                a = shifted(seed, known, delta)[0] if delta else seed.copy()
                corr = np.corrcoef(near, average(a, right))[0, 1]
                if not delta:
                    a[target] = data[case["name"] + "_opp8_V1"]
                elif group == "test":
                    a[target] = noisy[case["name"] + f"_{delta}_V1"]
                else:
                    yield case["name"], delta, round(float(corr), 5), "", "", ""
                    continue
                report = support(a, known, target, volume)
                yield (
                    case["name"],
                    delta,
                    round(float(corr), 5),
                    report["reason"],
                    report["black"],
                    report["largest"],
                )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build", type=Path, metavar="CT_CACHE")
    ap.add_argument("--bundle", type=Path, default=BUNDLE)
    ap.add_argument("--csv", type=Path)
    ap.add_argument(
        "--signal",
        type=Path,
        metavar="CT_CACHE",
        help="Recheck strip profiles and proposed surfaces",
    )
    args = ap.parse_args()
    if args.signal:
        import sys

        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(
            ["case", "shift", "correlation", "reason", "black", "largest_weak"]
        )
        writer.writerows(evidence(args.signal, args.bundle))
        raise SystemExit(0)
    if args.build:
        build(args.build, args.bundle)
    rows = list(replay(args.bundle))
    if args.csv:
        with args.csv.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    else:
        with TABLE.open() as f:
            for r, old in zip(rows, csv.DictReader(f), strict=True):
                if any(str(v) != old[k] for k, v in r.items() if k != "cpu_s"):
                    raise ValueError(f"Changed stress result {r['case']} {r['shift']}")
    for delta in SHIFTS:
        a = [r for r in rows if r["shift"] == delta]
        print(
            delta,
            {
                k: sum(r[k] for r in a)
                for k in ("bad", "fixed", "added", "failed", "missing", "bends")
            },
        )
