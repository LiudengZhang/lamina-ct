"""Compare automatic site placement to a symmetric five-point control.

Run after guided_test.py, for example
    OPENBLAS_NUM_THREADS=1 python benchmark/site_control.py freshA freshB --out results/control.csv

Use the same Adaptive proposal, normal, simulation, update, and scoring mask
for both policies. Every method is scored outside the union of both complete
site lists. Unavailable intersections consume their query but have no effect.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from guided_test import intersect, measure
from scipy.sparse.linalg import splu

from lamina.flow import axes, differences
from lamina.guidance import Plan

FIXED = np.array([[35, 35], [25, 25], [25, 45], [45, 25], [45, 45]], dtype=int)


def common_plans(q, k, s, sites):
    """Restrict one plate covariance to two lists of five candidate indices."""
    m = k | s
    points = np.vstack((sites, FIXED))
    if (
        points.shape != (10, 2)
        or not ((points >= 0) & (points < 70)).all()
        or not s[tuple(points.T)].all()
    ):
        raise ValueError("Invalid requested sites")
    if len(np.unique(sites, axis=0)) != 5:
        raise ValueError("Expected five different guided sites")
    normal = np.zeros_like(q, dtype=float)
    normal[m] = axes(q.astype(float), m)
    d, h = differences(m)
    g, b = d[:, s[m]], h[:, s[m]]
    a = splu((b.T @ b + 0.003 * (g.T @ g)).tocsc())
    index = np.full(s.shape, -1, int)
    index[s] = np.arange(s.sum())
    rhs = np.zeros((s.sum(), 10))
    rhs[index[tuple(points.T)], np.arange(10)] = 1
    columns = np.zeros((*s.shape, 10))
    columns[s] = a.solve(rhs)
    plans = {}
    for name, sl in (("Guide", slice(0, 5)), ("Fixed", slice(5, 10))):
        chosen = points[sl]
        u = columns[..., sl]
        gram = u[tuple(chosen.T)]
        plans[name] = Plan(chosen, normal, u, gram, np.zeros(5))
    keep = s.copy()
    keep[tuple(points.T)] = False
    return plans, keep


def run(f, work):
    name = f.parent.name
    folder = work / "guided"
    old = json.loads((folder / (name + ".json")).read_text())
    meta = json.loads((f.parent / "case.json").read_text())
    q = np.load(folder / (name + "_Adaptive.npy"))
    with np.load(f) as z:
        k, s = z["K"], z["S"]
    expected = np.zeros((70, 70), bool)
    expected[15:55, 15:55] = True
    if (
        old["name"] != name
        or not np.array_equal(expected, s)
        or not np.array_equal(~s, k)
    ):
        raise ValueError(f"{name}: expected a 40x40 square with a full collar")
    plans, grid = common_plans(q, k, s, np.asarray(old["sites"], dtype=int))
    # All site coordinates are now fixed. Only the simulation and scorer use P and N.
    with np.load(f) as z:
        p, n = z["P"], z["N"]
    outcomes = {}
    for key, model in plans.items():
        shifts = [
            intersect(p, k | s, q[r, c], model.normal[r, c]) for r, c in model.sites
        ]
        outcomes[key] = np.round(np.array(shifts) * 2) / 2
    if not np.array_equal(
        outcomes["Guide"], np.asarray(old["depths"], dtype=float), equal_nan=True
    ):
        raise ValueError(f"{name}: guide depths differ from guided_test")

    def row(method, prop, queries=0, accepted=0):
        if not np.array_equal(prop[k], p[k]) or not np.isfinite(prop[s]).all():
            raise ValueError(f"{name}/{method}: invalid proposal")
        return dict(
            case=name,
            method=method,
            queries=queries,
            accepted=accepted,
            scored=int(grid.sum()),
            **measure(p, n, prop, k, s, grid, meta["spacing_vox"]),
        )

    rows = [row("Adaptive", q)]
    for count in (1, 5):
        for key, model in plans.items():
            shifts = outcomes[key][:count]
            take = np.flatnonzero(np.isfinite(shifts))
            prop = model.apply(q, take, shifts[take]).astype("f4")
            method = f"{key}{count}"
            if key == "Guide":
                saved = np.load(folder / (name + "_" + method + ".npy"))
                np.testing.assert_allclose(prop, saved, atol=1e-5, rtol=0)
                prop = saved
            rows.append(row(method, prop, count, len(take)))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    seen = set()
    rows = []
    for work in args.work:
        cases = sorted((work / "cases2").glob("*/arrays.npz"))
        if not cases:
            raise ValueError(f"No cases under {work}")
        for f in cases:
            if f.parent.name in seen:
                raise ValueError(f"Duplicate case {f.parent.name}")
            seen.add(f.parent.name)
            rows.extend(run(f, work))
    args.out.parent.mkdir(exist_ok=True, parents=True)
    with args.out.open("w", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(seen)} cases, {len(rows)} rows in {args.out}")


if __name__ == "__main__":
    main()
