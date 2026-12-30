"""Replay the long-edge correction without downloading CT or fitting V1 again."""

import argparse
import csv
import time
from pathlib import Path

import numpy as np

from lamina.flow import axes, init

from . import edge_cases, edge_score, side_transfer
from .review_budget import evaluate, largest

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "examples/side_transfer.npz"
TABLE = ROOT / "results/edge_prior.csv"


def stabilize(prediction, known, target):
    """Pull at most one selected-level voxel toward an independent strip fit."""
    q = np.asarray(prediction, dtype=float).copy()
    k, s = np.asarray(known, bool), np.asarray(target, bool)
    if k.shape != s.shape or q.shape != (*s.shape, 3) or (k & s).any():
        raise ValueError("Expected disjoint strip and extension masks")
    domain = k | s
    if not np.isfinite(q[domain]).all() or not k.any() or s.sum() != 6400:
        raise ValueError("Expected a finite strip and a complete 80 by 80 extension")
    # Match the saved V1 proposal at the handoff, without rounding the strip.
    q[s] = q[s].astype("f4")
    plate = init(np.where(k[..., None], q, -1.0), k, s)
    normal = axes(q, domain)[s[domain]]
    other = axes(plate, domain)[s[domain]]
    agreement = np.clip((normal * other).sum(1), 0, 1)
    distance = ((plate[s] - q[s]) * normal).sum(1)
    shift = np.clip(0.05 * distance, -1, 1) * agreement**2
    q[s] += shift[:, None] * normal
    return q


def build(mesh, fits, dest):
    data = {}
    for i, case in enumerate(side_transfer.CASES):
        p, k, s = side_transfer.geometry(case, mesh)
        prefix = case["name"] + "_"
        data[prefix + "strip"] = p[k]
        data[prefix + "reference"] = p[s]
        with np.load(fits / f"{i}.npz") as z:
            for key in ("V1", "cpu_s", "ct_sha256", "blocks"):
                data[prefix + key] = z[key]
    with dest.open("xb") as f:
        np.savez_compressed(f, **data)


def cases(bundle):
    with np.load(edge_score.BUNDLE) as z:
        for item in edge_cases.load().values():
            case = item["case"]
            p, n, k, s, methods = edge_score.unpack(z, case)
            yield "development", case, p, n, k, s, methods["V1"], z
    with np.load(bundle) as z:
        for case in side_transfer.CASES:
            prefix = case["name"] + "_"
            p = np.full((96, 136, 3), -1, "f4")
            k = np.zeros(p.shape[:2], bool)
            s = k.copy()
            k[8:-8, 8:48] = True
            s[8:-8, 48:-8] = True
            p[k] = z[prefix + "strip"]
            q = p.copy()
            q[s] = z[prefix + "V1"]
            p[s] = z[prefix + "reference"]
            # Use one-sided derivatives at the chart boundary, never the padding.
            dy, dx = np.gradient(p[8:-8, 8:-8], axis=(0, 1))
            normal = np.cross(dx, dy)
            n = np.zeros_like(p)
            n[8:-8, 8:-8] = normal / np.maximum(
                np.linalg.norm(normal, axis=2, keepdims=True), 1e-12
            )
            yield (
                ("pilot" if case in side_transfer.CASES[:4] else "repeat"),
                case,
                p,
                n,
                k,
                s,
                q,
                z,
            )


def replay(bundle=PACK):
    for group, case, p, n, k, s, q, z in cases(bundle):
        prefix = case["name"] + "_"
        start = time.process_time()
        long = s.sum() == 6400
        fit = stabilize(q, k, s).astype("f4") if long else q
        extra = time.process_time() - start if long else 0
        np.testing.assert_array_equal(fit[~s], q[~s])
        for method, surface in (("V1", q), ("bounded", fit)):
            bad, score, missing = evaluate(p, n, surface, k, s, s, case["spacing_vox"])
            if method == "V1":
                before = bad
            yield {
                "case": case["name"],
                "group": group,
                "method": method,
                "cells": int(s.sum()),
                "score": score,
                "missing": missing,
                "bad": int(bad.sum()),
                "largest": largest(bad),
                "fixed": int((before & ~bad).sum()),
                "added": int((bad & ~before).sum()),
                "failed": int(10 * bad.sum() > s.sum()),
                "v1_cpu_s": float(z[prefix + "cpu_s"]),
                "extra_cpu_s": round(extra, 5) if method == "bounded" else 0,
                "blocks": int(z[prefix + "blocks"]),
                "ct_sha256": str(z[prefix + "ct_sha256"]),
            }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build", nargs=2, type=Path, metavar=("MESH", "FITS"))
    ap.add_argument("--bundle", type=Path, default=PACK)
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
            for old, row in zip(csv.DictReader(f), rows, strict=True):
                if any(
                    old[key] != str(v)
                    for key, v in row.items()
                    if not key.endswith("cpu_s")
                ):
                    raise ValueError("Changed replay for " + row["case"])
    for group in ("development", "pilot", "repeat"):
        for method in ("V1", "bounded"):
            a = [r for r in rows if r["group"] == group and r["method"] == method]
            print(
                group,
                method,
                "mean",
                round(np.mean([r["score"] for r in a]), 3),
                {
                    k: sum(r[k] for r in a)
                    for k in ("bad", "fixed", "added", "missing", "failed")
                },
            )


if __name__ == "__main__":
    main()
