"""Evaluate one suggested location on automatic fills, counting every target site.

Run from the Lamina repository with its runtime dependencies installed.
python -m benchmark.priority --csv work/focus.csv
"""

import argparse
import csv
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt

from benchmark import review_budget, review_inputs
from lamina.focus import focus
from lamina.guidance import plan
from lamina.opposed import rim_offsets


def evaluate_case(case):
    panel, name, q, p, n, k, s, spacing = case
    model = plan(q, k, s)
    offsets = rim_offsets(model, q, k, s)
    result = focus(offsets, s)
    if result is None:
        raise ValueError(f"No rim disagreement in {name}")
    suggested, value = result
    # Closest target to the rounded mean. Always on the chart, even on a concave gap.
    rc = np.argwhere(s)
    centre = np.floor(rc.mean(axis=0) + 0.5)
    centre = rc[((rc - centre) ** 2).sum(axis=1).argmin()]
    points = {"centre": centre, "first": model.sites[0], "focus": suggested}
    # Consult published geometry only after committing to all three positions.
    bad, score, missing = review_budget.evaluate(p, n, q, k, s, s, spacing)
    dist = distance_transform_edt(~bad) if bad.any() else np.full(s.shape, np.inf)
    result = {
        "panel": panel,
        "case": name,
        "vertices": int(s.sum()),
        "bad": int(bad.sum()),
        "missing": missing,
        "score": score,
        "peak_vox": round(value, 6),
        "random_hit5": round(float(np.mean(dist[s] <= 5)), 6),
    }
    for key, pt in points.items():
        r, c = map(int, pt)
        d2 = ((rc - pt) ** 2).sum(axis=1)
        result.update(
            {
                f"{key}_r": r,
                f"{key}_c": c,
                f"{key}_hit0": int(bad[r, c]),
                f"{key}_hit2": int(dist[r, c] <= 2),
                f"{key}_hit5": int(dist[r, c] <= 5),
                f"{key}_bad5": int(np.sum(bad[s] & (d2 <= 25))),
                f"{key}_neighbours5": int(np.sum(d2 <= 25)),
            }
        )
    return result


def summarize(rows):
    for group in (
        "earlier",
        "later",
        "freshA",
        "freshB",
        "atlas",
        "prospective",
        "eight",
    ):
        panels = {
            "earlier": ("freshA", "freshB", "atlas"),
            "later": ("prospective", "eight"),
        }.get(group, (group,))
        cohort = [r for r in rows if r["panel"] in panels]
        affected = [r for r in cohort if r["bad"]]
        if not cohort:
            continue
        print(
            group,
            len(cohort),
            len(affected),
            "with any bad. Expected random hits",
            round(sum(r["random_hit5"] for r in affected), 2),
        )
        for key in ("centre", "first", "focus"):
            print(
                key,
                "hit0/2/5 and bad5",
                *[
                    sum(r[f"{key}_{x}"] for r in affected)
                    for x in ("hit0", "hit2", "hit5", "bad5")
                ],
            )
        print(
            "gained/lost",
            sum(r["focus_hit5"] > r["centre_hit5"] for r in affected),
            sum(r["focus_hit5"] < r["centre_hit5"] for r in affected),
        )
        alarm = [r for r in cohort if r["peak_vox"] >= 8.0]
        print(
            "peak >=8",
            len(alarm),
            "affected",
            sum(r["bad"] > 0 for r in alarm),
            "focus hit",
            sum(r["focus_hit5"] for r in alarm),
        )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--earlier", action="store_true")
    args = ap.parse_args()
    cases = review_inputs.earlier() if args.earlier else review_inputs.cases()
    rows = [evaluate_case(c) for c in cases]
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    with args.csv.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summarize(rows)


if __name__ == "__main__":
    main()
