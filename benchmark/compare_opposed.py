"""Compare two uses of the same five simulated answers, paired within each gap."""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

from benchmark import review_budget as budget
from lamina.guidance import plan

MODES = ("Guide5", "Jitter5")
ARCHIVE = budget.ROOT / "results/opposed.csv"


def compare(case, group):
    from lamina.opposed import apply

    panel, name, q, p, n, known, target, spacing = case
    model = plan(q, known, target)
    grid = target.copy()
    grid[tuple(model.sites.T)] = False
    initial = budget.evaluate(p, n, q, known, target, grid, spacing)[0]

    for mode in MODES:
        row = group[mode]
        depths = np.array(budget.depths(row))
        ids = np.flatnonzero(np.isfinite(depths))
        moves = depths[ids]
        usual = model.apply(q, ids, moves)
        fit = apply(model, q, known, target, ids, moves)
        pins = tuple(model.sites[ids].T)
        if not np.array_equal(fit[known], q[known]) or not np.allclose(
            fit[pins], usual[pins], rtol=0, atol=1e-7
        ):
            raise ValueError(f"Changed rim or marked depth in {name}")

        def stats(surface):
            bad, score, missing = budget.evaluate(
                p, n, surface.astype("f4"), known, target, grid, spacing
            )
            added = bad & ~initial
            return {
                "score": score,
                "bad": int(bad.sum()),
                "missing": missing,
                "corrected": int((initial & ~bad).sum()),
                "added": int(added.sum()),
                "largest_bad": budget.largest(bad),
                "largest_added": budget.largest(added),
            }

        # Reject a replay on different inputs instead of silently mixing baselines.
        if any(abs(row[key] - val) > 0.001 for key, val in stats(usual).items()):
            raise ValueError(f"{name} {mode} differs from review_budget.csv")

        def peak(surface):
            return round(
                float(np.linalg.norm(surface[target] - q[target], axis=1).max()), 5
            )

        yield {
            "case": name,
            "panel": panel,
            "mode": mode,
            **stats(fit),
            "max_shift_vox": peak(fit),
            "global_max_shift_vox": peak(usual),
        }


def paired(rows, groups):
    """Join by case and simulated answers, checking the same point accounting."""
    pending = {(case, mode) for case in groups for mode in MODES}
    out = []
    for row in rows:
        case, mode = row["case"], row["mode"]
        if (case, mode) not in pending:
            raise ValueError(f"Unexpected or duplicate pair {case} {mode}")
        pending.remove((case, mode))
        group = groups[case]
        old = group[mode]
        new = dict(row)
        for key in ("score", "global_max_shift_vox", "max_shift_vox"):
            new[key] = float(row[key])
        for key in (
            "bad",
            "missing",
            "corrected",
            "added",
            "largest_bad",
            "largest_added",
        ):
            new[key] = int(row[key])
        shift = new["global_max_shift_vox"]
        if not (
            old["panel"] == new["panel"]
            and 0 <= shift < np.inf
            and 0 <= new["max_shift_vox"] < np.inf
            and 0 <= new["score"] <= 100
            and 0 <= new["missing"] <= new["bad"] <= old["scored"]
            and 0 <= new["largest_bad"] <= new["bad"]
            and 0 <= new["largest_added"] <= new["added"] <= new["bad"]
            and 0 <= new["corrected"] <= group["Adaptive"]["bad"]
            and group["Adaptive"]["bad"] + new["added"] - new["corrected"] == new["bad"]
        ):
            raise ValueError(f"Inconsistent comparison {case} {mode}")
        out.append(({**old, "max_shift_vox": shift}, new))
    if pending:
        raise ValueError(f"Missing {len(pending)} pairs")
    return out


def summaries(pairs):
    for mode in MODES:
        for panel, names in (
            ("earlier", ("freshA", "freshB", "atlas")),
            ("later", ("prospective", "eight")),
        ):
            subset = [
                (a, b) for a, b in pairs if b["mode"] == mode and b["panel"] in names
            ]
            delta = np.array([b["score"] - a["score"] for a, b in subset])
            for method, rows in zip(("global", "opposed"), zip(*subset), strict=True):
                yield {
                    "panel": panel,
                    "mode": mode,
                    "method": method,
                    "cases": len(rows),
                    "score": round(float(np.mean([r["score"] for r in rows])), 4),
                    "wins_vs_global": int((delta > 0).sum())
                    if method == "opposed"
                    else "",
                    "ties": int((delta == 0).sum()) if method == "opposed" else "",
                    "losses_vs_global": int((delta < 0).sum())
                    if method == "opposed"
                    else "",
                    "zero_bad": sum(r["bad"] == 0 for r in rows),
                    **{
                        k: sum(r[k] for r in rows)
                        for k in ("bad", "missing", "corrected", "added")
                    },
                    "max_new_cluster": max(r["largest_added"] for r in rows),
                    "max_shift_vox": max(r["max_shift_vox"] for r in rows),
                }


def write(stream, rows):
    writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--build", type=Path, help="Parent of prepared review_budget work directories"
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=ARCHIVE,
        help="Input CSV, or new output with --build",
    )
    args = parser.parse_args()
    groups = {g["Adaptive"]["case"]: g for g in budget.read()}
    if args.build:
        if args.csv.exists():
            parser.error("Specify an unused --csv path when rebuilding")
        rows = [r for c in budget.cases(args.build) for r in compare(c, groups[c[1]])]
        paired(rows, groups)
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("x", newline="") as f:
            write(f, rows)
    with args.csv.open(newline="") as f:
        pairs = paired(csv.DictReader(f), groups)
    write(sys.stdout, list(summaries(pairs)))


if __name__ == "__main__":
    main()
