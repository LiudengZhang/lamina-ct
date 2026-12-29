"""Replay single-mark propagation with a fixed 20-cell Gaussian on older fits.

Use python -m benchmark.other_radius after installing runtime dependencies.
No CT access, refitting, human labels, site selection by outcomes or radius search.
"""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np

from benchmark import review_budget as budget
from benchmark import review_inputs
from lamina.guidance import LIMIT, plan
from lamina.local import taper

ARCHIVE = budget.ROOT / "results/other_radius.csv"
OFFSETS = (0, -1, 1, -8, 8)


def replay(case, group):
    panel, name, q, p, n, k, s, spacing = case
    model = plan(q, k, s)
    grid = s.copy()
    grid[tuple(model.sites.T)] = False
    r, c = model.sites[0]
    base, start_score, _ = budget.evaluate(p, n, q, k, s, grid, spacing)
    old = group["Adaptive"]
    if (
        old["panel"] != panel
        or old["scored"] != grid.sum()
        or old["bad"] != base.sum()
        or abs(start_score - old["score"]) > 0.001
    ):
        raise ValueError(f"Wrong starting geometry on {name}")
    depth = np.round(budget.intersect(p, k | s, q[r, c], model.normal[r, c]) * 2) / 2
    if not np.array_equal([depth], budget.depths(group["Guide1"]), equal_nan=True):
        raise ValueError(f"First mark mismatch on {name}")
    for offset in OFFSETS:
        z = depth + offset
        status = (
            "miss" if not np.isfinite(z) else "out_of_range" if abs(z) > LIMIT else "ok"
        )
        row = {
            "panel": panel,
            "case": name,
            "scored": int(grid.sum()),
            "row": int(r),
            "col": int(c),
            "depth_vox": float(depth) if np.isfinite(depth) else None,
            "offset_vox": offset,
            "status": status,
            "start_bad": int(base.sum()),
            "start_score": start_score,
        }
        if status == "ok":
            field = model.response([0], [z])
            for key, delta in (("standard", field), ("tapered", taper(field, (r, c)))):
                if abs(delta[r, c] - z) > 1e-8 or np.any(delta[~s]):
                    raise ValueError(f"Changed pin or rim on {name}")
                fit = (q + model.normal * delta[..., None]).astype("f4")
                bad, score, missing = budget.evaluate(p, n, fit, k, s, grid, spacing)
                row.update(
                    {
                        key + "_score": score,
                        key + "_bad": int(bad.sum()),
                        key + "_missing": missing,
                        key + "_added": int((bad & ~base).sum()),
                        key + "_corrected": int((base & ~bad).sum()),
                    }
                )
                if key == "standard":
                    for method in ("Guide1", "Jitter1"):
                        ref = group[method]
                        if z == budget.depths(ref)[0] and any(
                            abs(row[key + "_" + m] - ref[m]) > 0.001
                            for m in ("score", "bad", "missing", "added", "corrected")
                        ):
                            raise ValueError(f"{method} mismatch on {name}")
        yield row


def summarize(rows):
    for label, panels in (
        ("all", set(budget.PANELS)),
        ("earlier", {"freshA", "freshB", "atlas"}),
        ("later", {"prospective", "eight"}),
    ):
        for offset in (0, 1, 8):
            trials = [
                r
                for r in rows
                if r["panel"] in panels
                and abs(r["offset_vox"]) == offset
                and r["status"] == "ok"
            ]
            gaps = defaultdict(list)
            for r in trials:
                gaps[r["case"]].append(r)
            stats = []
            for key in ("standard", "tapered"):
                # Average valid signs first so one-sided trials have full gap weight.
                bad = [r[key + "_bad"] for r in trials]
                added = [r[key + "_added"] for r in trials]
                new_pct = 100 * mean(
                    mean(r[key + "_added"] / r["scored"] for r in g)
                    for g in gaps.values()
                )
                score = mean(mean(r[key + "_score"] for r in g) for g in gaps.values())
                stats.append((sum(bad), sum(added), round(new_pct, 4), round(score, 4)))
            saves, harms = [], []
            for fraction in (0, 0.10):
                saves.append(
                    sum(
                        r["tapered_bad"] <= fraction * r["scored"] < r["standard_bad"]
                        for r in trials
                    )
                )
                harms.append(
                    sum(
                        r["standard_bad"] <= fraction * r["scored"] < r["tapered_bad"]
                        for r in trials
                    )
                )
            print(
                label,
                offset,
                len(trials),
                "trials. Pooled bad, pooled added, gap mean added %, gap mean score",
                stats,
                "saves, harms at 0 and 10%",
                list(zip(saves, harms)),
            )


def check(path, rows):
    """Keep every skipped trial but leave all unobserved endpoints empty."""
    with path.open(newline="") as f:
        for archived, observed in zip(csv.DictReader(f), rows, strict=True):
            if archived.keys() != observed.keys():
                raise ValueError("Unexpected columns")
            for key, value in observed.items():
                saved = archived[key]
                if value is None:
                    if saved == "":
                        continue
                    raise ValueError(
                        f"Unexpected data for skipped trial {observed['case']} {key}"
                    )
                if key.endswith("_score") and value is not None:
                    if abs(float(saved) - value) <= 0.001:
                        continue
                elif str(value) == saved:
                    continue
                raise ValueError(f"Replay mismatch in {observed['case']} {key}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, help="Write a new CSV instead of verifying the bundled one"
    )
    args = parser.parse_args()
    start = perf_counter()
    groups = {g["Adaptive"]["case"]: g for g in budget.read()}
    rows = []
    for case in review_inputs.cases():
        rows.extend(replay(case, groups.pop(case[1])))
    if groups or len(rows) != 87 * len(OFFSETS):
        raise ValueError("Incomplete replay")
    fields = list(next(r for r in rows if r["status"] == "ok"))
    records = [{key: row.get(key) for key in fields} for row in rows]
    if args.out:
        with args.out.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    else:
        check(ARCHIVE, records)
    print(dict(Counter(r["status"] for r in rows)))
    summarize(rows)
    print(f"Elapsed {perf_counter() - start:.1f} s including scoring")


if __name__ == "__main__":
    main()
