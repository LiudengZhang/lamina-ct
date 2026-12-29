"""Retrospective simulated review on 12 previously analyzed PHerc0139 windows.

Every row for a window excludes the union of both five-site sets, including
the unedited baseline. The half-voxel answers use the hidden geometry.
Jitter uses one seeded vector of signs per case in query order. Stress
changes just the first answer by ±8 and skips a sign for both layouts if
either first response would exceed the editor limit. No clipping of stress
offsets. The fixed local taper applies only to the single-mark field.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.sparse.linalg import splu

from benchmark.match_fresh import MANIFEST
from benchmark.match_predict import inputs
from benchmark.review_budget import evaluate, intersect
from lamina.flow import differences
from lamina.guidance import LIMIT, Plan, plan
from lamina.halfstep import midpoint
from lamina.local import taper

REFERENCE = MANIFEST.parents[1] / "results" / "match_budget.csv"


def cross(normal, k, s):
    """Same regularized plate as the planner, with a fixed center and four arms."""
    pts = np.argwhere(s)
    origin = pts.min(0)
    if s.sum() != 6400 or not np.array_equal(pts.max(0) - origin, [79, 79]):
        raise ValueError("Expected an 80 x 80 target")
    sites = origin + [[40, 40], [40, 20], [40, 60], [20, 40], [60, 40]]
    mask = k | s
    d, h = differences(mask)
    g, b = d[:, s[mask]], h[:, s[mask]]
    solve = splu((b.T @ b + 0.003 * (g.T @ g)).tocsc())
    columns = np.zeros((*s.shape, 5))
    columns[(*sites.T, np.arange(5))] = 1
    columns[s] = solve.solve(columns[s])
    return Plan(sites, normal, columns, columns[tuple(sites.T)], np.zeros(5))


def scenarios(name, answers):
    yield "reference", answers
    seed = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)
    noise = np.random.default_rng(seed).choice([-1.0, 1.0], 5)
    yield "jitter", np.clip(answers + noise, -LIMIT, LIMIT)
    for change in (-8, 8):
        altered = answers.copy()
        altered[:, 0] += change
        if np.all(np.isfinite(altered[:, 0]) & (abs(altered[:, 0]) <= LIMIT)):
            yield f"first{change:+d}", altered


def replay(folder, predictions, row):
    name = row["name"]
    seed, k, s = inputs(folder)  # Same 15-cell collar and 8-cell padding as the CLI.
    q = seed.astype("f4")
    with np.load(predictions / (name + ".npz")) as z:
        q[s] = midpoint(z["Adaptive"], z["Polish"])
    planner = plan(q, k, s)
    fixed = cross(planner.normal, k, s)
    models = (planner, fixed)
    grid = s.copy()
    for model in models:
        grid[tuple(model.sites.T)] = False
    scored = int(grid.sum())

    # Neither layout sees withheld coordinates. Open the reference only now.
    with np.load(folder / "arrays.npz") as z:
        if hashlib.sha256(z["P"].astype("<f4").tobytes()).hexdigest() != row["sha256"]:
            raise ValueError("Reference mismatch")
        start = (z["S"].shape[0] - len(s)) // 2
        panel = (slice(start, start + len(s)),) * 2
        np.testing.assert_array_equal(s, z["S"][panel])
        p, n = z["P"][panel], z["N"][panel]
    answers = np.array(
        [
            [intersect(p, k | s, q[r, c], model.normal[r, c]) for r, c in model.sites]
            for model in models
        ]
    )
    answers = np.round(answers * 2) / 2
    base, base_score, _ = evaluate(p, n, q, k, s, grid, row["spacing_vox"])
    before = int(base.sum())
    cache = {}
    for scenario, values in scenarios(name, answers):
        for layout, model, depths in zip(
            ("planner", "cross"), models, values, strict=True
        ):
            for method, count in [("standard1", 1), ("local1", 1), ("standard5", 5)]:
                ids = np.flatnonzero(np.isfinite(depths[:count]))
                field = model.response(ids, depths[ids])
                if method == "local1":
                    field = taper(field, model.sites[0])
                if not np.allclose(
                    field[tuple(model.sites[ids].T)], depths[ids], atol=1e-7, rtol=0
                ):
                    raise ValueError("Shifted a marked site")
                fit = (q + field[..., None] * model.normal).astype("f4")
                key = fit[s].tobytes()
                if key not in cache:
                    cache[key] = evaluate(p, n, fit, k, s, grid, row["spacing_vox"])
                bad, score, missing = cache[key]
                after = int(bad.sum())
                yield {
                    "case": name,
                    "scenario": scenario,
                    "layout": layout,
                    "method": method,
                    "sites_rc": " ".join(f"{r},{c}" for r, c in model.sites[:count]),
                    "depths_vox": " ".join(
                        f"{d:g}" if np.isfinite(d) else "NA" for d in depths[:count]
                    ),
                    "scored": scored,
                    "before": before,
                    "fixed": int((base & ~bad).sum()),
                    "added": int((bad & ~base).sum()),
                    "bad": after,
                    "net_fixed": before - after,
                    "missing": missing,
                    "failed_before": int(before * 10 > scored),
                    "failed": int(after * 10 > scored),
                    "score_before": base_score,
                    "score": score,
                }


def report(rows):
    for group in dict.fromkeys((r["scenario"], r["layout"], r["method"]) for r in rows):
        block = [r for r in rows if (r["scenario"], r["layout"], r["method"]) == group]
        totals = {
            key: sum(r[key] for r in block)
            for key in ("before", "fixed", "added", "bad", "net_fixed", "failed")
        }
        rescued = sum(r["failed_before"] and not r["failed"] for r in block)
        harmed = sum(r["failed"] and not r["failed_before"] for r in block)
        scores = [r["score"] for r in block]
        worst = max(r["bad"] / r["scored"] for r in block)
        print(
            *group,
            len(block),
            totals,
            "rescued",
            rescued,
            "harmed",
            harmed,
            "mean",
            round(float(np.mean(scores)), 3),
            "lowest",
            round(min(scores), 3),
            "worst bad %",
            round(worst * 100, 3),
            "max added",
            max(r["added"] for r in block),
        )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mesh", type=Path)
    ap.add_argument("predictions", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    rows = []
    for row in json.loads(MANIFEST.read_text())["windows"]:
        rows.extend(replay(args.mesh / row["name"], args.predictions, row))
        print(row["name"], len(rows), flush=True)
    if args.out:
        with args.out.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with REFERENCE.open(newline="") as f:
            if list(csv.DictReader(f)) != [
                {k: str(v) for k, v in row.items()} for row in rows
            ]:
                raise ValueError("Results differ from the archived replay")
    report(rows)


if __name__ == "__main__":
    main()
