"""Measure paired single-process CPU time on in-memory local CT, with exact checks."""

import argparse
import csv
import hashlib
import time
from pathlib import Path

import numpy as np

from lamina import alternative, fast

from .match_predict import crop, inputs
from .match_reference import load


def compare(source, cache, reverse, frozen=None):
    p, k, s = inputs(source)
    ct, origin = crop(p, k, s, cache)
    meta = {
        "case": source.name,
        "first": "fast" if reverse else "standard",
        "vertices": int(s.sum()),
    }
    results = {}
    for label in ("fast", "standard") if reverse else ("standard", "fast"):
        start = time.process_time()
        out = (
            fast.trace(p, k, s, ct, origin, adaptive=True)
            if label == "fast"
            else alternative.trace(p, k, s, ct, origin)
        )
        meta[label + "_cpu_s"] = round(time.process_time() - start, 5)
        results[label] = out
    a, b = results["standard"], results["fast"]
    if not np.array_equal(p[~s], b[~s]) or not np.isfinite(b).all():
        raise ValueError("Invalid fast estimate")
    meta["max_delta_vox"] = float(np.max(np.abs(a[s] - b[s])))
    coords = b[s].astype("<f4")
    np.testing.assert_array_equal(a[s].astype("<f4"), coords)
    if frozen:
        with np.load(frozen / (source.name + ".npz")) as z:
            np.testing.assert_array_equal(z["Adaptive"], coords)
    meta["export_sha256"] = hashlib.sha256(coords).hexdigest()
    return meta


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mesh", type=Path)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--predictions", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    rows = []
    for i, case in enumerate(load()):
        row = compare(args.mesh / case, args.cache, bool(i % 2), args.predictions)
        rows.append(row)
        print(
            case,
            row["standard_cpu_s"],
            row["fast_cpu_s"],
            row["max_delta_vox"],
            flush=True,
        )
    with args.out.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    a, b = (sum(row[k + "_cpu_s"] for row in rows) for k in ("standard", "fast"))
    print(
        f"Adaptive, CPU seconds summed over {len(rows)} fits   {a:.3f} -> {b:.3f}  ({100 * (1 - b / a):.1f}% less)"
    )


if __name__ == "__main__":
    main()
