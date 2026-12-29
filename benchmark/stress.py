"""Stress closed-hole edits with exactly one simulated depth change at a time.

From a Lamina checkout
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m benchmark.stress \
        --build /path/to/prepared/cases --csv work/stress.csv --workers 2
    python -m benchmark.stress

Use the archived Guide5 responses for 22 square and eight irregular patches.
Try each sign separately and skip out-of-range marks, never clip. Fixed ±12
(primary) and ±8 selected-level voxels (sensitivity) need not be one exact
layer. Warnings are recorded, never applied. The paired stress test cannot
measure operator error rates. Average trials within each gap before comparing.
"""

import argparse
import csv
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path
from statistics import mean

import numpy as np

from benchmark import review_budget as budget
from benchmark.compare_opposed import ARCHIVE
from lamina import opposed
from lamina.consistency import suspect
from lamina.guidance import LIMIT, plan

LEDGER = budget.ROOT / "results/stress.csv"
PANELS = ("prospective", "eight")
OFFSETS = (12, 8)


def field_stats(bad, score, missing, initial):
    added = bad & ~initial
    return {
        "score": score,
        "bad": int(bad.sum()),
        "missing": missing,
        "corrected": int((initial & ~bad).sum()),
        "added": int(added.sum()),
        "largest_added": budget.largest(added),
        "largest_bad": budget.largest(bad),
    }


def run_case(args):
    case, standard, comparison = args
    panel, name, q, p, n, k, s, spacing = case
    model = plan(q, k, s)
    offsets = opposed.rim_offsets(model, q, k, s)
    grid = s.copy()
    grid[tuple(model.sites.T)] = False
    depths = np.array(budget.depths(standard))
    ids = np.flatnonzero(np.isfinite(depths))
    pins = tuple(model.sites[ids].T)
    initial = budget.evaluate(p, n, q, k, s, grid, spacing)[0]

    def score_pair(values):
        old = model.response(ids, values[ids])
        new = opposed.response(model, ids, values[ids], offsets)
        for field in (old, new):
            if not np.allclose(field[pins], values[ids], rtol=0, atol=1e-7):
                raise ValueError(f"Moved a mark on {name}")
            surface = (q + model.normal * field[..., None]).astype("f4")
            bad, score, missing = budget.evaluate(p, n, surface, k, s, grid, spacing)
            yield bad, field_stats(bad, score, missing, initial)

    clean = list(score_pair(depths))
    for baseline, (_, stats) in zip((standard, comparison), clean, strict=True):
        if any(abs(float(baseline[key]) - val) > 0.001 for key, val in stats.items()):
            raise ValueError(f"Clean replay mismatch on {name}")
    reports = []
    for size in OFFSETS:
        for i in ids:
            for step in (-size, size):
                changed = depths.copy()
                changed[i] += step
                if abs(changed[i]) > LIMIT:
                    continue
                row = {
                    "panel": panel,
                    "case": name,
                    "scored": int(grid.sum()),
                    "site": int(i),
                    "offset_vox": step,
                    "original": depths[i],
                    "altered": changed[i],
                    "warning": suspect(model.gram, ids, changed[ids]),
                }
                for key, (bad, stats), (before, _) in zip(
                    ("global", "opposed"), score_pair(changed), clean, strict=True
                ):
                    stats["new_vs_clean"] = int((bad & ~before).sum())
                    row.update({f"{key}_{k}": v for k, v in stats.items()})
                reports.append(row)
    return reports


def build(parent, dest, workers):
    groups = {g["Guide5"]["case"]: g["Guide5"] for g in budget.read()}
    with ARCHIVE.open(newline="") as f:
        clean = {r["case"]: r for r in csv.DictReader(f) if r["mode"] == "Guide5"}
    jobs = [
        (case, groups[case[1]], clean[case[1]])
        for case in budget.cases(parent)
        if case[0] in PANELS
    ]
    if len({c[0][1] for c in jobs}) != 30 or len(jobs) != 30:
        raise ValueError("Expected 30 later cases")
    with Pool(workers) as pool:
        rows = [r for batch in pool.imap(run_case, jobs) for r in batch]
    dest.parent.mkdir(exist_ok=True, parents=True)
    with dest.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(path):
    with path.open(newline="") as f:
        raw = list(csv.DictReader(f))
    for size in OFFSETS:
        groups = defaultdict(list)
        rows = [r for r in raw if abs(int(r["offset_vox"])) == size]
        for r in rows:
            groups[r["case"]].append(r)
        if len(groups) != 30:
            raise ValueError("Every patch must contribute trials")
        print(f"±{size} voxels, {len(rows)} trials, {len(groups)} cases")
        print(
            "correct warning",
            sum(r["warning"] == r["site"] for r in rows),
            "no warning",
            sum(r["warning"] == "" for r in rows),
        )
        for key in ("score", "bad", "added", "new_vs_clean", "largest_added"):

            def value(r, m, key=key):
                return float(r[f"{m}_{key}"])

            totals = []
            by_case = []
            for m in ("global", "opposed"):
                totals.append(round(sum(value(r, m) for r in rows), 5))
                by_case.append(
                    np.array(
                        [
                            mean(value(r, m) for r in trials)
                            for trials in groups.values()
                        ]
                    )
                )
            factors = 1 if key == "score" else -1
            delta = (by_case[1] - by_case[0]) * factors
            raw_delta = (
                np.array([value(r, "opposed") - value(r, "global") for r in rows])
                * factors
            )

            def wtl(z):
                return (
                    int((z > 1e-8).sum()),
                    int((abs(z) <= 1e-8).sum()),
                    int((z < -1e-8).sum()),
                )

            worst = rows[raw_delta.argmin()]
            print(
                key,
                "totals",
                totals,
                "case means",
                [round(float(a.mean()), 5) for a in by_case],
                "patch W/T/L",
                wtl(delta),
                "trial W/T/L",
                wtl(raw_delta),
                "worst",
                worst["case"],
                worst["site"],
                worst["offset_vox"],
                value(worst, "global"),
                value(worst, "opposed"),
            )
        for m in ("global", "opposed"):
            counts = [int(r[m + "_bad"]) for r in rows]
            # Give every gap one vote even when the admissible offsets vary.
            for metric in ("bad", "added"):
                per_case = [
                    mean(int(r[f"{m}_{metric}"]) / int(r["scored"]) for r in trials)
                    for trials in groups.values()
                ]
                print(m, metric, "case-mean %", round(100 * mean(per_case), 5))
            print(
                m,
                "zero bad",
                counts.count(0),
                "over 10%",
                sum(
                    b > int(r["scored"]) * 0.1
                    for r, b in zip(rows, counts, strict=True)
                ),
                "max added cluster",
                max(int(r[m + "_largest_added"]) for r in rows),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path)
    parser.add_argument("--csv", type=Path, default=LEDGER)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if args.build is not None:
        if args.csv.exists():
            parser.error("Use a new --csv path")
        build(args.build, args.csv, args.workers)
    summarize(args.csv)
