"""Recompute simulated review from bundled geometry without fetching scan data."""

import argparse
import csv
from multiprocessing import Pool

from benchmark import compare_opposed, review_budget, review_inputs, stress


def recompute(job):
    case, with_stress = job
    rows = list(review_budget.simulate(*case))
    group = {row["method"]: row for row in rows}
    alternative = list(compare_opposed.compare(case, group))
    trials = []
    if with_stress and case[0] in stress.PANELS:
        trials = stress.run_case((case, group["Guide5"], alternative[0]))
    return rows, alternative, trials


def verify(path, computed, keys):
    """Require identical keys, counts and responses. Tolerate score roundoff."""

    def key(row):
        return tuple(str(row[k]) for k in keys)

    with path.open(newline="") as f:
        source = list(csv.DictReader(f))
    expected = {key(row): row for row in source}
    if len(source) != len(expected):
        raise ValueError(f"Duplicate key in {path.name}")
    for row in computed:
        old = expected.pop(key(row), None)
        if old is None or old.keys() != row.keys():
            raise ValueError(f"Unexpected row in {path.name} {key(row)}")
        for name, value in row.items():
            if name.endswith(("score", "max_shift_vox")):
                if abs(float(old[name]) - float(value)) <= 0.001:
                    continue
            elif old[name] == ("" if value is None else str(value)):
                continue
            raise ValueError(
                f"Mismatch in {path.name} {key(row)} {name}: {old[name]} vs {value}"
            )
    if expected:
        raise ValueError(f"Missing rows from {path.name}")
    print(f"{path.name} verified {len(source)} rows", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stress",
        action="store_true",
        help="Also repeat 586 single-mark perturbations",
    )
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if not 1 <= args.workers <= 87:
        parser.error("Choose 1 to 87 workers")
    jobs = [(c, args.stress) for c in review_inputs.cases()]
    if args.workers == 1:
        results = list(map(recompute, jobs))
    else:
        with Pool(args.workers) as pool:
            results = pool.map(recompute, jobs)
    rows = [row for r in results for row in r[0]]
    groups = review_budget.validate(rows)
    verify(review_budget.ARCHIVE, rows, ("case", "method"))
    verify(
        compare_opposed.ARCHIVE,
        (row for r in results for row in r[1]),
        ("case", "mode"),
    )
    for policy in (0, 5, "stop"):
        r = review_budget.summarize(groups, "Guide", policy)
        print(
            f"Guide {policy} | {r['requests']} requests | {r['zero_bad']}/{len(groups)} clear at threshold | {r['bad']} bad"
        )
    if args.stress:
        verify(
            stress.LEDGER,
            (row for r in results for row in r[2]),
            ("case", "site", "offset_vox"),
        )
        stress.summarize(stress.LEDGER)


if __name__ == "__main__":
    main()
