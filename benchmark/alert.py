"""Replay warning candidates for leave-one-out discrepancies on five simulated marks.

Defaults to reporting all archived trials. Run with --build and an unused
--csv path to regenerate directly from the bundled geometry, offline.
"""

import argparse
import csv
from itertools import product
from pathlib import Path
from statistics import mean

import numpy as np

from benchmark import review_budget, review_inputs
from lamina.consistency import advice, suspect
from lamina.guidance import LIMIT, plan

ARCHIVE = review_budget.ROOT / "results/alert.csv"
TAG = ("earlier", "later")
MODES = ("Guide5", "Jitter5")
SHIFTS = (0, 8, 12)


def second_look(gram, ids, moves):
    """Return (standard warning, proposed site, largest, next largest)."""
    original = suspect(gram, ids, moves)
    if len(ids) != 5:
        return original, original, original, None, None
    ranked = []
    for i, site in enumerate(ids):
        keep = ids != site
        other = ids[keep]
        coefficients = np.linalg.solve(gram[np.ix_(other, other)], moves[keep])
        residual = abs(moves[i] - gram[site, other] @ coefficients)
        ranked.append((float(residual), int(site)))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    peak = ranked[0][0]
    runner = ranked[1][0]
    lowered = ranked[0][1] if peak > 7 else None
    hint = original
    if hint is None:
        hint = advice(gram, ids, moves)
    return original, lowered, hint, round(peak, 6), round(runner, 6)


def simulate(case, group):
    panel, name, q, _, _, k, s, _ = case
    gram = plan(q, k, s).gram
    for mode in MODES:
        depths = np.array(review_budget.depths(group[mode]))
        ids = np.flatnonzero(np.isfinite(depths))
        for site, delta in [(None, 0), *product(ids, (-8, 8, -12, 12))]:
            shifts = depths.copy()
            if site is not None:
                shifts[site] += delta
                if abs(shifts[site]) > LIMIT:
                    continue
            old, lowered, new, peak, next_peak = second_look(gram, ids, shifts[ids])
            yield {
                "panel": panel,
                "case": name,
                "mode": mode,
                "site": site,
                "delta": delta,
                "standard": old,
                "over_seven": lowered,
                "with_hint": new,
                "peak": peak,
                "runner_up": next_peak,
            }


def build(path):
    groups = {g["Guide5"]["case"]: g for g in review_budget.read()}
    rows = [r for c in review_inputs.cases() for r in simulate(c, groups[c[1]])]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(path):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    for cohort, mode, size in product(TAG, MODES, SHIFTS):
        subset = [
            r
            for r in rows
            if (r["panel"] in ("prospective", "eight")) == (cohort == "later")
            and r["mode"] == mode
            and abs(int(r["delta"])) == size
        ]
        groups = {r["case"] for r in subset}
        for key in ("standard", "over_seven", "with_hint"):

            def hit(row, column=key):
                return bool(row["site"]) and row["site"] == row[column]

            correct = sum(map(hit, subset))
            wrong = sum(bool(r[key]) and r[key] != r["site"] for r in subset)
            weighted = mean(
                mean(hit(r) for r in subset if r["case"] == name) for name in groups
            )
            print(
                cohort,
                mode,
                size,
                key,
                "n",
                len(subset),
                "correct",
                correct,
                "wrong",
                wrong,
                "no alarm",
                len(subset) - correct - wrong,
                "case-mean hit rate",
                round(weighted, 5),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--csv", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.build:
        if args.csv.exists():
            parser.error("Use a new --csv path")
        build(args.csv)
    summarize(args.csv)
