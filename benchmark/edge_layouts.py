"""Rebuild the rejected point layouts with no opposite strip. Development only."""

import argparse
import csv
import time
from pathlib import Path

import numpy as np

from lamina import flow

from . import edge_pins, edge_span
from .edge_fit import EdgeVolume
from .edge_span import ROOT
from .review_budget import evaluate, largest


def layouts(s):
    far = edge_pins.sites(s)
    r, c = far[0]
    return {
        "three": far,
        "triangle": [(r, c - 40), *far[1:]],
        "inset": [(y, x - 20) for y, x in far],
        "dense": [(r - 15, c), (r + 15, c), *far],
        "interior": [(y, x - 40) for y, x in far[1:]] + far,
    }


def panels():
    for group, case, p, n, k, s, q in edge_pins.panels():
        if group == "matched":
            yield case, p, n, k, s, q
    for row in edge_span.panels():
        if row[0] != "test":
            yield row[1:7]


def run(cache, case, q, k, s, points):
    a = np.where(k[..., None], q, -1.0).astype(float)
    known = k.copy()
    for pt, value in points:
        a[pt] = value
        known[pt] = True
    volume = EdgeVolume(cache, key=case.get("ct"))
    start = time.process_time()
    pred = flow.trace(a, known, s & ~known, volume, march=False)
    return (
        pred[s].astype("f4"),
        round(time.process_time() - start - volume.read_cpu, 5),
        volume.digest.hexdigest(),
    )


def rows(cache, solve=run):
    for case, p, n, k, s, q in panels():
        choices = layouts(s)
        grid = s.copy()
        for xy in choices.values():
            for pt in xy:
                grid[pt] = False
        for mode, xy in choices.items():
            fitted, cpu, digest = solve(
                cache, case, q, k, s, [(pt, p[pt]) for pt in xy]
            )
            a = q.copy()
            a[s] = fitted
            for pt in xy:
                np.testing.assert_array_equal(a[pt], p[pt])
            bad, score, missing = evaluate(p, n, a, k, s, grid, case["spacing_vox"])
            if mode == "three":
                baseline = bad
            outer = s & (np.indices(s.shape)[1] > np.where(s)[1].max() - 20)
            yield {
                "case": case["name"],
                "layout": mode,
                "scored": int(grid.sum()),
                "bad": int(bad.sum()),
                "failed": int(10 * bad.sum() > grid.sum()),
                "score": score,
                "missing": missing,
                "largest": largest(bad),
                "outer": int((bad & outer).sum()),
                "fixed": int((baseline & ~bad).sum()),
                "added": int((bad & ~baseline).sum()),
                "cpu_s": cpu,
                "ct_sha256": digest,
            }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", type=Path, required=True)
    args = ap.parse_args()
    with (ROOT / "results/edge_layouts.csv").open() as f:
        for row, saved in zip(rows(args.cache), csv.DictReader(f), strict=True):
            if any(str(v) != saved[k] for k, v in row.items() if k != "cpu_s"):
                raise ValueError(f"Changed {row['case']} {row['layout']}")
            print(row["case"], row["layout"], row["bad"], flush=True)
