"""Replay two exploratory checks on the nine small 40-cell extensions.

The PHerc0814 outline moves 50 cells into the approved prefix for every
method in its panel. Do not compare its metrics to the published square.
"""

import argparse
import csv
import time
from pathlib import Path

import numpy as np

from lamina import extend, flow

from .edge_fit import EdgeVolume
from .edge_score import BUNDLE, load, unpack
from .review_budget import evaluate

# Counts from PHerc0814 at (20, 586), going up and reading columns left to right.
# Geometry derived from Vesuvius Challenge data, CC BY-NC 4.0.
PREFIX = tuple(map(int, "0010001000110011011333333222332222111100"))
TABLE = BUNDLE.parents[1] / "results" / "edge_shapes.csv"


def small_walk(q, k, s, ct):
    """Use the identical 12-cell moving front normally reserved for long edges."""
    edges = flow.differences(k)[0]
    pitch = float(np.median(np.linalg.norm(edges @ q[k], axis=1)))
    return flow._walk(
        q,
        k,
        s,
        ct,
        np.zeros(3),
        reg=4,
        period=(9, 12, 16),
        pitch=pitch,
        anchor=0.6,
        relax=1,
    )


def masked(p, k, s, width):
    r, c = np.argwhere(s).min(0)
    fixed = k.copy()
    fixed[r : r + 40, c : c + 40] = np.arange(40) < np.array(PREFIX)[:, None]
    seed = np.where(fixed[..., None], p, -1.0).astype(float)
    known, target = extend.select(
        seed, None, (r, c), "right", 40, width, follow=True, quiet=True
    )
    if not np.array_equal(known, fixed) or not np.array_equal(target, s & ~fixed):
        raise ValueError("Different retained prefix")
    return seed, known, target


def trials(cache):
    with np.load(BUNDLE) as data:
        for name, row in load().items():
            case = row["case"]
            if case["target_cells"] != 1600:
                continue
            p, n, k, s, methods = unpack(data, case)
            seed = np.where(k[..., None], p, -1.0).astype(float)

            def record(
                panel, method, q, a, t, seconds, *, p=p, n=n, case=case, name=name
            ):
                bad, score, missing = evaluate(p, n, q, a, t, t, case["spacing_vox"])
                return {
                    "case": name,
                    "panel": panel,
                    "method": method,
                    "target": int(t.sum()),
                    "known": int(a.sum()),
                    "bad": int(bad.sum()),
                    "score": score,
                    "missing": missing,
                    "cpu_s": round(seconds, 5),
                }

            yield record(
                "square", "V1", methods["V1"], k, s, float(data[name + "_cpu_s"])
            )
            ct = EdgeVolume(cache)
            start = time.process_time()
            q = small_walk(seed.copy(), k, s, ct).astype("f4")
            elapsed = time.process_time() - start - ct.read_cpu
            yield record("square", "walk", q, k, s, elapsed)
            seed, a, t = masked(p, k, s, case["case"]["known"])
            start = time.process_time()
            q = flow.init(seed, a, t).astype("f4")
            yield record("ragged", "plate", q, a, t, time.process_time() - start)
            ct = EdgeVolume(cache)
            start = time.process_time()
            q = flow.trace(seed, a, t, ct).astype("f4")
            yield record(
                "ragged", "V1", q, a, t, time.process_time() - start - ct.read_cpu
            )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--cache", type=Path, required=True, help="Fetch any missing raw CT chunks here"
    )
    ap.add_argument(
        "--out", type=Path, help="New CSV instead of checking archived geometry scores"
    )
    args = ap.parse_args()
    rows = list(trials(args.cache))
    if args.out:
        with args.out.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    else:
        with TABLE.open() as f:
            for r, old in zip(rows, csv.DictReader(f), strict=True):
                if any(str(v) != old[key] for key, v in r.items() if key != "cpu_s"):
                    raise ValueError("Mismatch on " + r["case"])
        print(len(rows), "verified rows")


if __name__ == "__main__":
    main()
