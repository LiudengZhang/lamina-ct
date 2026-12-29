"""Stress the five-site review with one wrong-layer mark per trial."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np
from guided_test import measure
from site_control import common_plans

from lamina.consistency import suspect
from lamina.guidance import LIMIT


def run_case(work, f):
    """Modify one recorded response at a time, preserving all five exclusions."""
    name = f.parent.name
    dest = work / "guided"
    review = json.loads((dest / (name + ".json")).read_text())
    meta = json.loads((f.parent / "case.json").read_text())
    spacing = float(meta["spacing_vox"])
    layer = round(2 * spacing) / 2
    mesh = np.load(dest / (name + "_Adaptive.npy"))
    ref = np.load(dest / (name + "_Guide5.npy"))
    with np.load(f) as arrays:
        k, s = arrays["K"], arrays["S"]
    sites = np.asarray(review["sites"], dtype=int)
    if name != review["name"] or s.sum() != 1600 or not np.array_equal(k, ~s):
        raise ValueError(f"Unexpected guide case {name}")
    plans, _ = common_plans(mesh, k, s, sites)
    model = plans["Guide"]
    grid = s.copy()
    grid[tuple(sites.T)] = False
    depths = np.array(review["depths"], dtype=float)
    ids = np.flatnonzero(np.isfinite(depths))
    if depths.shape != (5,) or np.any(np.abs(depths[ids]) > LIMIT):
        raise ValueError(f"Unexpected guide depths for {name}")
    clean_flag = suspect(model.gram, ids, depths[ids])
    trials = []
    for site in ids:
        for sign in (-1, 1):
            altered = depths.copy()
            altered[site] += sign * layer
            if abs(altered[site]) > LIMIT:
                continue
            flag = suspect(model.gram, ids, altered[ids])
            trials.append((site, sign, altered, flag))
    if not trials:
        raise ValueError(f"No eligible perturbation for {name}")
    # Guard decisions are complete. Open reference coordinates only for scoring.
    with np.load(f) as arrays:
        p, n = arrays["P"], arrays["N"]
    cache = {}

    def score(values, drop=None, *, verify=False):
        active = ids if drop is None else ids[ids != drop]
        key = tuple((int(i), float(values[i])) for i in active)
        if key not in cache:
            proposal = model.apply(mesh, active, values[active]).astype("f4")
            if verify:
                np.testing.assert_allclose(proposal, ref, atol=1e-5, rtol=0)
                proposal = ref
            if (
                not np.array_equal(proposal[k], p[k])
                or not np.isfinite(proposal[s]).all()
            ):
                raise ValueError(f"Invalid proposal in {name}")
            cache[key] = measure(p, n, proposal, k, s, grid, spacing)
        return cache[key]

    clean = score(depths, verify=True)
    clean_guard = score(depths, clean_flag)
    rows = []
    for site, sign, altered, flag in trials:
        row = {
            "case": name,
            "accepted": len(ids),
            "scored": int(grid.sum()),
            "spacing_vox": round(spacing, 6),
            "offset_vox": sign * layer,
            "site": site,
            "clean_depth": depths[site],
            "wrong_depth": altered[site],
            "clean_flag": clean_flag,
            "wrong_flag": flag,
        }
        for method, result in (
            ("clean", clean),
            ("clean_guard", clean_guard),
            ("wrong", score(altered)),
            ("wrong_guard", score(altered, flag)),
            ("omit", score(altered, site)),
        ):
            row.update({f"{method}_{k}": v for k, v in result.items()})
        rows.append(row)
    return rows


def run(work, out):
    rows = []
    cases = set()
    for folder in work:
        files = sorted((folder / "cases2").glob("*/arrays.npz"))
        if not files:
            raise ValueError(f"No cases in {folder}")
        for f in files:
            if f.parent.name in cases:
                raise ValueError(f"Duplicate case {f.parent.name}")
            cases.add(f.parent.name)
            rows.extend(run_case(folder, f))
        print(f"{len(cases)} cases, {len(rows)} trials so far", flush=True)
    if len(cases) != 57:
        raise ValueError("Expected the 57 new cases")
    out.parent.mkdir(exist_ok=True, parents=True)
    with out.open("w", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def summarize(trials):
    """Return one row per case so each case gets equal weight."""
    first = trials[0]
    metrics = {
        "trials": len(trials),
        "clean_flag": bool(first["clean_flag"]),
        "hit": mean(r["wrong_flag"] == r["site"] for r in trials),
        "other": mean(r["wrong_flag"] not in ("", r["site"]) for r in trials),
        "missed": mean(not r["wrong_flag"] for r in trials),
    }
    for m in ("clean", "clean_guard", "wrong", "wrong_guard", "omit"):
        metrics[m] = mean(float(r[m + "_score"]) for r in trials)
        metrics[m + "_bad"] = mean(float(r[m + "_bad_pct"]) for r in trials)
        metrics[m + "_fail"] = mean(float(r[m + "_bad_pct"]) > 10 for r in trials)
    return metrics


def table(header, rows):
    def line(row):
        return "| " + " | ".join(map(str, row)) + " |"

    return "\n".join(
        [
            line(header),
            line(["---"] + ["---:"] * (len(header) - 1)),
            *(line(r) for r in rows),
        ]
    )


def report(path):
    grouped = defaultdict(list)
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            grouped[row["case"]].append(row)
    cases = {k: summarize(v) for k, v in grouped.items()}
    panels = [("All", cases)]
    for title, prefix in (
        ("PHerc1447", "pherc1447_"),
        ("PHerc0814", "pherc0814_"),
        ("ATLAS", "atlas_"),
    ):
        panels.append((title, {k: r for k, r in cases.items() if k.startswith(prefix)}))
    if [len(group) for _, group in panels] != [57, 16, 15, 26]:
        raise ValueError("Unexpected case identifiers or panel size")
    methods = {
        "clean": "Original Guide5",
        "clean_guard": "Original with flagged mark omitted",
        "wrong": "One shifted mark",
        "wrong_guard": "Shifted trial with flagged mark omitted",
        "omit": "Known shifted mark omitted",
    }

    def avg(panel, key):
        return mean(r[key] for r in panel.values())

    def scores(panel):
        return [f"{avg(panel, m):.3f}" for m in methods]

    def counts(panel):
        return [len(panel), sum(v["trials"] for v in panel.values())]

    def flags(panel):
        return [
            f"{avg(panel, k) * 100:.2f}%"
            for k in ("clean_flag", "hit", "other", "missed")
        ]

    total = sum(map(len, grouped.values()))
    signs = 2 * sum(int(rows[0]["accepted"]) for rows in grouped.values())
    flagged = {name: rows[0] for name, rows in grouped.items() if rows[0]["clean_flag"]}
    hits = sum(r["wrong_flag"] == r["site"] for rows in grouped.values() for r in rows)
    other = sum(
        r["wrong_flag"] not in ("", r["site"])
        for rows in grouped.values()
        for r in rows
    )
    sizes = [r["trials"] for r in cases.values()]
    lines = [
        "# Sensitivity to a single depth error",
        (
            f"Moving one simulated review mark by one nominal sheet spacing lowered the mean score "
            f"from **{avg(cases, 'clean'):.3f}** to **{avg(cases, 'wrong'):.3f}**. "
            f"Omitting the strongest inconsistency above eight voxels gave **{avg(cases, 'wrong_guard'):.3f}** in the shifted trials. "
            f"The same rule flagged {len(flagged)} of {len(cases)} original repairs and gave **{avg(cases, 'clean_guard'):.3f}** on the original panel."
        ),
        (
            "**Ask the reviewer to recheck a flagged mark.** A valid correction can disagree with its neighbours. "
            "The omission experiment measures what would happen if the mark were discarded. "
            "The warning itself leaves every mark in place."
        ),
        (
            "This exploratory stress test deliberately injects one large error. "
            "An offset by a nominal spacing need not land on another actual sheet. "
            "The results cannot establish how often a person will choose a wrong layer, how they will respond to a warning, or how much review time this costs."
        ),
        "## Scores and failures",
        (
            f"The same 57 [guided cases](guided.md) contribute {total} eligible changes. "
            f"We first average the {min(sizes)}–{max(sizes)} trials within each case, then give each case equal weight. "
            "The original measurements repeat across a case’s trials. "
            "The last row uses the identity of the injected mistake to show the effect of skipping just that mark."
        ),
        table(
            ["Evaluation", "Score", "Bad vertices", "Failures"],
            (
                [
                    title,
                    f"{avg(cases, m):.3f}",
                    f"{avg(cases, m + '_bad'):.3f}%",
                    f"{100 * avg(cases, m + '_fail'):.3f}%",
                ]
                for m, title in methods.items()
            ),
        ),
        (
            "Every proposal uses the same 1,595 scored vertices per case, excluding all five planned sites. "
            "Scores range from 0 to 100 with higher values for closer agreement. A vertex counts as bad if uncovered or if its absolute normal error reaches half the nominal spacing. "
            "A trial fails if more than 10% of its vertices are bad. Failure percentages apply the threshold before averaging."
        ),
        table(
            [
                "Panel",
                "Cases",
                "Trials",
                "Original",
                "Original after omission",
                "Shifted",
                "Shifted after omission",
                "Known mistake omitted",
            ],
            ([title, *counts(panel), *scores(panel)] for title, panel in panels),
        ),
        "## Warning outcomes",
        (
            "Original flag is the percentage of unperturbed cases with a warning. The three remaining percentages partition shifted trials. "
            "The rule checks each accepted mark against a prediction made from all other accepted marks. "
            "It can flag at most one site and never sees the reference or which site was shifted."
        ),
        table(
            [
                "Panel",
                "Original flag",
                "Shifted site flagged",
                "Other site flagged",
                "No flag",
            ],
            ([title, *flags(panel)] for title, panel in panels),
        ),
        (
            f"For audit, the raw counts across {total} trials were {hits} shifted sites flagged, "
            f"{other} other sites flagged and {total - hits - other} trials with no flag. "
            "Those counts give extra weight to cases with more eligible changes. The tables use equal case weights."
        ),
        "### Warnings on the original responses",
        table(
            ["Case", "Site ID", "Original", "After omission", "Change"],
            (
                [
                    f"`{name}`",
                    row["clean_flag"],
                    f"{cases[name]['clean']:.3f}",
                    f"{cases[name]['clean_guard']:.3f}",
                    f"{cases[name]['clean_guard'] - cases[name]['clean']:+.3f}",
                ]
                for name, row in flagged.items()
            ),
        ),
        "## Protocol",
        (
            "Use the archived Adaptive mesh, five proposed sites and simulated half-voxel responses. "
            "For each accepted response try both signs of a single displacement of 122.2 µm converted to local voxels and rounded to the nearest half voxel. "
            f"Keep only values within ±16 voxels, including the endpoints. This excludes {signs - total} of {signs} candidate changes without clipping. "
            "Leave all other responses and missing marks unchanged."
        ),
        (
            "With at least three accepted marks, hold out each accepted site i in turn. Let J contain all remaining accepted sites, G be the plate Gram matrix and d the observed signed depths. "
            "Solve `G[J,J] c = d[J]` and compute `abs(d[i] − G[i,J] c)`. "
            "Flag the site with the largest discrepancy only if it strictly exceeds eight voxels. "
            "Exact ties go to the lowest planned site ID. Apply the rule once per proposal. "
            "Each omission recomputes the plate response from the remaining marks."
        ),
        "## Case means",
        "The final column is the percentage of eligible trials in which the rule identified the shifted site.",
        table(
            [
                "Case",
                "Trials",
                "Original",
                "Original after omission",
                "Shifted",
                "Shifted after omission",
                "Known mistake omitted",
                "Shifted site flagged",
            ],
            (
                [
                    f"`{name}`",
                    row["trials"],
                    *[f"{row[m]:.3f}" for m in methods],
                    f"{100 * row['hit']:.1f}%",
                ]
                for name, row in cases.items()
            ),
        ),
        "## Reproduce",
        (
            "After running [guided_test.py](../benchmark/guided_test.py) on all three panels, run the following from the repository root. "
            "The script needs the archived cases and guided outputs only. To regenerate just this report from the trial CSV, use `python benchmark/wrong_layer.py --report-only`."
        ),
        "```sh\nOPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmark/wrong_layer.py freshA freshB atlas\n```",
        (
            "[Trial data](wrong_layer.csv) · [Simulation](../benchmark/wrong_layer.py) · [Warning rule](../lamina/consistency.py) · [Tests](../tests/test_consistency.py)"
        ),
        "Site IDs in the CSV are zero-based indices in the planned list. A blank flag means no warning. All depths and offsets are in local CT voxels.",
    ]
    return "\n\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path, nargs="*")
    p.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "results" / "wrong_layer.csv",
    )
    p.add_argument("--report-only", action="store_true")
    args = p.parse_args()
    if args.out.suffix.lower() != ".csv":
        p.error("--out must be a CSV path")
    if args.report_only:
        if args.work:
            p.error("Omit work directories in report-only mode")
    else:
        if len(args.work) != 3:
            p.error("Supply freshA, freshB and atlas work directories")
        run(args.work, args.out)
    doc = args.out.with_suffix(".md")
    doc.write_text(report(args.out), encoding="utf-8")
    print(doc)


if __name__ == "__main__":
    main()
