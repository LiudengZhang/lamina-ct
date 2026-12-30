"""Rejected one-sided control. Reflect the open boundary without adding any input."""

import argparse
import csv
import time
from pathlib import Path

import numpy as np

from lamina import flow, transverse
from lamina.bends import cells
from lamina.support import _sample

from . import edge_score, edge_span
from .edge_fit import EdgeVolume
from .review_budget import evaluate, largest


def panels():
    with np.load(edge_score.BUNDLE) as data:
        for row in edge_score.load().values():
            case = row["case"]
            p, n, k, s, methods = edge_score.unpack(data, case)
            yield case, p, n, k, s, methods["V1"]
    for _, case, p, n, k, s, q, *_ in edge_span.panels():
        yield case, p, n, k, s, q


def refine(q, k, s, volume):
    _, raw = _sample(q, k, s, volume, (0, 0, 0))
    size = int(np.sqrt(s.sum()))
    crop = raw.reshape(size, -1, 37)[:, -size - 8 :]
    doubled = np.concatenate([crop, crop[:, ::-1]], axis=1)
    step = transverse._offsets(doubled)[:, :size]
    normals = flow.axes(q.astype(float), k | s)[s[k | s]]
    result = q.copy()
    result[s] += normals * step.reshape(-1, 1)
    return result


def rows(cache):
    for case, p, n, k, s, q in panels():
        vol = EdgeVolume(cache, key=case.get("ct"))
        start = time.process_time()
        proposal = refine(q, k, s, vol)
        cpu = time.process_time() - start - vol.read_cpu
        row = {"case": case["name"], "cells": int(s.sum()), "extra_s": round(cpu, 5)}
        bad = []
        for key, mesh in [("base", q), ("mirror", proposal)]:
            mask, quality, miss = evaluate(p, n, mesh, k, s, s, case["spacing_vox"])
            bad.append(mask)
            row[key + "_bad"] = int(mask.sum())
            row[key + "_missing"] = miss
            row[key + "_score"] = quality
            row[key + "_largest"] = largest(mask)
            row[key + "_bends"] = len(cells(mesh, k | s, s))
        row["fixed"] = int((bad[0] & ~bad[1]).sum())
        row["added"] = int((~bad[0] & bad[1]).sum())
        yield row


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--csv", type=Path, required=True)
    args = ap.parse_args()
    results = list(rows(args.cache))
    with args.csv.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=results[0], lineterminator="\n")
        w.writeheader()
        w.writerows(results)
