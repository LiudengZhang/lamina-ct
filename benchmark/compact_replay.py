"""Test shorter influence on stored proposals. References only simulate replies and score."""

import argparse
import csv
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import chain
from pathlib import Path

import numpy as np

from benchmark.review_budget import evaluate, intersect, largest
from benchmark.second_mark import cases, transfer
from benchmark.visible_replay import BUNDLE, MANIFEST, midpoint, target
from lamina.compact import localized
from lamina.guidance import Plan, plan
from lamina.opposed import response, rim_offsets
from lamina.signal_sites import support_mask

ARCHIVE = BUNDLE.parents[1] / "results/compact.csv"


def visible():
    s = target()
    with np.load(BUNDLE) as z:
        for info in json.loads(MANIFEST.read_text())["cases"]:
            key = info["name"]

            def arr(k, key=key):
                return z[key + "_" + k]

            q = np.empty((*s.shape, 3), "f4")
            q[s] = midpoint(arr("Adaptive"), arr("Polish"))
            q[~s] = arr("rim")
            ok = support_mask(~s, s, arr("peaks"))
            p = q.copy()
            p[s] = arr("reference")
            assert (
                hashlib.sha256(p.astype("<f4").tobytes()).hexdigest()
                == info["xyz_sha256"]
            )
            dy, dx = np.gradient(p, axis=(0, 1))
            n = np.cross(dx, dy)
            n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
            yield "visible", key, q, p, n, ~s, s, info["spacing_vox"], ok


def replay(case):
    panel, key, q, p, n, k, s, spacing, *other = case
    ok = other[0] if other else s
    m = plan(q, k, s)
    grid = s.copy()
    grid[tuple(m.sites.T)] = False
    models = {0: m}
    for radius in [8, 12, 20, 32] if panel == "visible" else [8, 20]:
        cols, gram = localized(m.columns, m.sites, radius)
        models[radius] = Plan(m.sites, m.normal, cols, gram, m.priorities)
    base, _, _ = evaluate(p, n, q, k, s, grid, spacing)
    z = (
        np.round(
            2
            * np.array(
                [
                    intersect(p, k | s, q[r, c], m.normal[r, c]) if ok[r, c] else np.nan
                    for r, c in m.sites
                ]
            )
        )
        / 2
    )
    seed = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16)
    noisy = np.clip(z + np.random.default_rng(seed).choice([-1.0, 1.0], 5), -16, 16)
    offsets = rim_offsets(m, q, k, s)
    rows = []
    for count, trial, values in [
        (2, "exact", z),
        (5, "exact", z),
        (5, "jitter", noisy),
    ]:
        ids = np.flatnonzero(np.isfinite(values[:count]))
        # Compare both local strategies when the answers disagree beyond
        # the two-voxel full-credit region. Never consult reference errors.
        conflict = (values[ids] > 2).any() and (values[ids] < -2).any()
        options = dict(models)
        if conflict:
            options["opposed"] = m
        for radius, model in options.items():
            if trial == "jitter" and radius not in (0, 8, "opposed"):
                continue
            if radius == "opposed":
                field = response(model, ids, values[ids], offsets)
            else:
                field = model.response(ids, values[ids])
            pred = (q.astype(float) + field[..., None] * model.normal).astype("f4")
            bad, sc, miss = evaluate(p, n, pred, k, s, grid, spacing)
            rows.append(
                {
                    "panel": panel,
                    "case": key,
                    "trial": trial,
                    "requests": count,
                    "used": len(ids),
                    "sigma": radius,
                    "conflict": int(conflict),
                    "depths": " ".join(
                        f"{d:g}" if np.isfinite(d) else "NA" for d in values[:count]
                    ),
                    "scored": int(grid.sum()),
                    "before": int(base.sum()),
                    "bad": int(bad.sum()),
                    "corrected": int((~bad & base).sum()),
                    "added": int((bad & ~base).sum()),
                    "score": sc,
                    "missing": miss,
                    "largest": largest(bad),
                    "failed": int(bad.sum() * 10 > grid.sum()),
                    "overflow": int(abs(field).max() > 18),
                }
            )
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--transfer", nargs=2, type=Path, metavar=("MESH", "PREDICTIONS"))
    ap.add_argument(
        "--out", type=Path, help="Create a new CSV instead of checking the archive"
    )
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    panels = chain(
        visible(), transfer(*args.transfer) if args.transfer else (), cases()
    )
    with ProcessPoolExecutor(args.workers) as pool:
        results = pool.map(replay, panels)
        if args.out:
            with args.out.open("x", newline="") as f:
                writer = None
                for group in results:
                    if writer is None:
                        writer = csv.DictWriter(
                            f, fieldnames=list(group[0]), lineterminator="\n"
                        )
                        writer.writeheader()
                    writer.writerows(group)
                    f.flush()
        else:
            with ARCHIVE.open(newline="") as f:
                expected = [
                    r
                    for r in csv.DictReader(f)
                    if args.transfer or r["panel"] != "transfer"
                ]
            actual = [
                {key: str(val) for key, val in r.items()}
                for group in results
                for r in group
            ]
            if actual != expected:
                raise ValueError("Replay differs from archived rows")
            print(len(actual), "rows verified")


if __name__ == "__main__":
    main()
