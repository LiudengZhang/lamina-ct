"""Rebuild results/guided.md from the guided and matched control CSVs."""

import csv
import re
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1] / "results"
MAIN = (
    "ThinPlate",
    "PF_CT",
    "V1",
    "Adaptive",
    "Guide1",
    "Guide3",
    "Guide5",
    "Jitter1",
    "Jitter3",
    "Jitter5",
    "Refit1",
    "Refit5",
)
CONTROL = ("Adaptive", "Guide1", "Fixed1", "Guide5", "Fixed5")
CORE = ("PF_CT", "V1", "Adaptive", "Guide5", "Refit5")


@dataclass(frozen=True)
class Result:
    score: Decimal
    bad: Decimal
    scored: int
    accepted: int
    queries: int

    @property
    def failed(self):
        return self.bad > 10


def read(filename, count, methods=MAIN):
    cases = {}
    with (ROOT / filename).open(newline="") as f:
        for row in csv.DictReader(f):
            case, method = row["case"], row["method"]
            pair = cases.setdefault(case, {})
            r = Result(
                Decimal(row["score"]),
                Decimal(row["bad_pct"]),
                int(row["scored"]),
                int(row["accepted"]),
                int(row["queries"]),
            )
            budget = (
                int(method[-1])
                if method.startswith(("Guide", "Refit", "Jitter", "Fixed"))
                else 0
            )
            if (
                method in pair
                or not 0 <= r.score <= 100
                or not 0 <= r.bad <= 100
                or not 0 <= r.accepted <= r.queries == budget
            ):
                raise ValueError(f"Invalid or repeated measurement for {case} {method}")
            pair[method] = r
    if len(cases) != count:
        raise ValueError(f"Expected {count} cases in {filename}")
    for case, pair in cases.items():
        sizes = {r.scored for r in pair.values()}
        if set(pair) != set(methods) or len(sizes) != 1:
            raise ValueError(f"Incomplete comparison in {filename} for {case}")
        if methods == MAIN:
            if sizes != {1595} or any(
                r.accepted != pair[f"Guide{r.queries}"].accepted
                for r in pair.values()
                if r.queries
            ):
                raise ValueError(f"Unmatched exclusions or review counts for {case}")
        elif not 1590 <= sizes.pop() <= 1595:
            raise ValueError(f"Invalid control exclusions for {case}")
    return cases


def scroll(case):
    match = re.search(r"pherc(\d{4}[AB]?)_", case, re.IGNORECASE)
    if not match:
        raise ValueError(case)
    return "PHerc" + match[1]


def by_scroll(cases):
    for code in sorted(set(map(scroll, cases))):
        yield code, {k: v for k, v in cases.items() if scroll(k) == code}


def table(header, rows):
    def line(row):
        return "| " + " | ".join(map(str, row)) + " |"

    return "\n".join(
        [
            line(header),
            line(["---"] + ["---:"] * (len(header) - 1)),
            *(line(row) for row in rows),
        ]
    )


def aggregate(cases, method):
    obs = [r[method] for r in cases.values()]
    return [
        f"{mean(x.score for x in obs):.3f}",
        sum(x.failed for x in obs),
        f"{mean(x.bad for x in obs):.3f}",
        f"{sum(x.accepted for x in obs)}/{sum(x.queries for x in obs)}"
        if obs[0].queries
        else "—",
    ]


def differences(cases, first, second):
    return {k: row[first].score - row[second].score for k, row in cases.items()}


def compare(cases, first, second):
    changes = differences(cases, first, second).values()
    wins, ties = sum(x > 0 for x in changes), sum(x == 0 for x in changes)
    return [
        f"{mean(changes):+.3f}",
        f"{median(changes):+.3f}",
        f"{min(changes):+.3f}",
        f"{max(changes):+.3f}",
        f"{wins} / {ties} / {len(cases) - wins - ties}",
    ]


def matched(cases, control):
    if cases.keys() != control.keys():
        raise ValueError("Missing or extra cases in matched control")
    for case, row in cases.items():
        for m in ("Guide1", "Guide5"):
            if row[m].accepted != control[case][m].accepted:
                raise ValueError(f"Inconsistent query count in {case}")
    return control


def brief(row):
    score = f"{row.score:.2f}"
    return f"**{score}**" if row.failed else score


def results():
    a, b = read("freshA.csv", 16), read("freshB.csv", 15)
    atlas = read("atlas.csv", 26)
    dev, quilt = read("dev24.csv", 24), read("dev9.csv", 9)
    fresh = a | b
    total = fresh | atlas
    if (
        len(total | dev | quilt) != 90
        or sorted(Counter(map(scroll, atlas)).values()) != [2] * 13
    ):
        raise ValueError("Unexpected case identifiers or panel overlap")
    ctrl_fresh = matched(fresh, read("control.csv", 31, CONTROL))
    ctrl_atlas = matched(atlas, read("control_atlas.csv", 26, CONTROL))
    ctrl_dev = matched(dev, read("control_dev.csv", 24, CONTROL))
    ctrl_quilt = matched(quilt, read("control_dev9.csv", 9, CONTROL))
    ctrl_total = ctrl_fresh | ctrl_atlas

    panels = [
        ("All new cases", total, ctrl_total),
        ("Fresh A + B", fresh, ctrl_fresh),
        ("ATLAS", atlas, ctrl_atlas),
        ("Development 24", dev, ctrl_dev),
        ("Development 9", quilt, ctrl_quilt),
    ]
    edits = differences(total, "Guide5", "Adaptive")
    n_win = sum(x > 0 for x in edits.values())
    n_loss = sum(x < 0 for x in edits.values())
    n_tie = len(edits) - n_win - n_loss
    low, high = min(edits, key=edits.get), max(edits, key=edits.get)
    fixed = compare(ctrl_total, "Guide5", "Fixed5")
    report = [
        "# Guided surface repair on enclosed gaps",
        (
            "Each case hides 40 × 40 vertices inside a known 15-vertex rim. "
            "PHerc1447 and PHerc0814 contribute 31 cases. ATLAS contributes two cases for each of 13 scroll identifiers. "
            "The 57-case mean weights each case equally. The two development panels stay separate."
        ),
        (
            "These measurements quantify agreement with published surfaces. Physical window sizes vary. "
            "Cases from the same scroll can be correlated, and the nine development tiles share borders. "
            "The depth corrections come from a simulation. Human accuracy, review time, ink readability and performance on open edges remain unmeasured."
        ),
        "## Five simulated review requests",
        (
            f"Compared with the same Adaptive proposal before review, Guide5 scored higher on **{n_win} of {len(edits)} new cases**, "
            f"lower on {n_loss} and the same on {n_tie}. The mean change was **{mean(edits.values()):+.3f} points**. "
            f"The largest loss was {edits[low]:+.3f} on `{low}`. The largest gain was {edits[high]:+.3f} on `{high}`."
        ),
        (
            f"Compared with a fixed pattern, automatic placement changed the mean by {fixed[0]} points "
            f"and the median by {fixed[1]} points on the matched mask. "
            "The corrections helped on many squares with either pattern. The comparison gives little evidence for preferring automatic placement."
        ),
        (
            "[Main comparisons](#main-comparisons) · [Paired changes](#paired-score-changes) · [All methods](#all-methods) · "
            "[Fixed sites](#site-placement-with-a-common-scoring-mask) · [By scroll](#by-scroll) · [All cases](#individual-cases)"
        ),
        "## Main comparisons",
        (
            "Each cell gives the mean geometry score on a 0–100 scale and the number of failed cases in parentheses. "
            "Higher scores indicate closer agreement. Every method omits all five planned sites and scores the same 1,595 remaining vertices per case."
        ),
        table(
            ["Panel", "Cases", *CORE],
            (
                [
                    label,
                    len(cases),
                    *[f"{s} ({f})" for s, f, *_ in (aggregate(cases, m) for m in CORE)],
                ]
                for label, cases, _ in panels
            ),
        ),
        (
            "The score gives full credit through two voxels of absolute normal error and decreases linearly to zero at half the nominal 122.2 µm layer spacing. "
            "Uncovered vertices also receive zero. A case fails when more than 10% of scored vertices are uncovered or reach that error cutoff. "
            "Bad % is the mean percentage of these vertices across cases."
        ),
        (
            "ThinPlate uses only the rim. PF_CT is Papyrus Fill 0.5.0 in CT mode. "
            "V1 uses the original Lamina solver. Adaptive estimates a curvature penalty from the rim. All four run without simulated review."
        ),
        (
            "Guide propagates corrections from the first one, three or five sites on Adaptive. "
            "The planner selects all sites before seeing any corrections. "
            "Each request returns the nearest reference intersection within ±16 voxels along the proposed normal, rounded to half a voxel. "
            "A miss still uses the request. Used / asked counts valid responses over attempted requests. "
            "Jitter adds a seeded random shift of +1 or −1 voxel to each response and clips to the same interval. "
            "Refit pins the same unperturbed corrections and runs V1 again."
        ),
        "## Paired score changes",
        (
            "Changes subtract the second method from the first within each case. Low and high are the smallest and largest paired differences in points. "
            "W / T / L counts wins, ties and losses for the first method. Ties require equal scores in the CSVs, which store five decimal places of precision. "
            "Displayed values use fewer decimals. Guide5 receives simulated reference information that V1, PF_CT and Adaptive lack. "
            "Compare Guide5 with Refit5 to hold the requested sites and responses fixed."
        ),
    ]
    comparisons = [
        ("V1", "PF_CT"),
        ("Adaptive", "PF_CT"),
        ("Adaptive", "V1"),
        ("Guide1", "Adaptive"),
        ("Guide3", "Adaptive"),
        ("Guide5", "Adaptive"),
        ("Guide5", "V1"),
        ("Guide5", "PF_CT"),
        ("Guide5", "Refit5"),
        ("Jitter5", "Adaptive"),
        ("Guide5", "Jitter5"),
    ]
    for label, cases, _ in panels:
        report += [
            f"### {label} · {len(cases)} cases",
            table(
                ["First − second", "Mean", "Median", "Low", "High", "W / T / L"],
                ([f"{x} − {y}", *compare(cases, x, y)] for x, y in comparisons),
            ),
        ]
    report += [
        "## All methods",
        "Each row reports the mean score, failed case count, mean bad percentage and simulated responses received.",
    ]
    for label, cases, _ in panels:
        report += [
            f"### {label} · {len(cases)} cases",
            table(
                ["Method", "Score", "Failures", "Bad %", "Used / asked"],
                ([m, *aggregate(cases, m)] for m in MAIN),
            ),
        ]
    report += [
        "## Site placement with a common scoring mask",
        (
            "Fixed1 uses the centre at zero-based row 35 and column 35. Fixed5 adds all four combinations of rows and columns 25 and 45. "
            "Both policies use the same Adaptive mesh, normal intersections, rounding and correction propagation. "
            "The control excludes the union of the two five-site lists at every budget. "
            "Only compare scores within this control because its mask differs from the main comparison."
        ),
    ]
    for label, cases, ctrl in panels:
        sizes = [row["Adaptive"].scored for row in ctrl.values()]
        report += [
            f"### {label} · {len(cases)} cases · {min(sizes)}–{max(sizes)} scored vertices per case",
            table(
                ["Method", "Score", "Failures", "Bad %", "Used / asked"],
                ([m, *aggregate(ctrl, m)] for m in CONTROL),
            ),
            table(
                ["First − second", "Mean", "Median", "Low", "High", "W / T / L"],
                (
                    [f"{x} − {y}", *compare(ctrl, x, y)]
                    for x, y in (
                        ("Guide1", "Fixed1"),
                        ("Guide5", "Fixed5"),
                        ("Guide5", "Adaptive"),
                        ("Fixed5", "Adaptive"),
                    )
                ),
            ),
        ]
    report += [
        "## By scroll",
        (
            "Scores show failure counts in parentheses. Columns marked Common use the matched control mask. "
            "The second table in each group reports mean paired changes in points and W / T / L."
        ),
    ]
    for label, cases, ctrl in panels[1:]:
        scores, paired = [], []
        pairs = [
            ("V1", "PF_CT"),
            ("Adaptive", "PF_CT"),
            ("Adaptive", "V1"),
            ("Guide5", "Adaptive"),
            ("Guide5", "Refit5"),
            ("Guide5", "Fixed5"),
        ]
        for code, group in by_scroll(cases):
            shared = {k: ctrl[k] for k in group}
            row = [code, len(group)]
            for data, methods in ((group, CORE), (shared, ("Guide5", "Fixed5"))):
                for method in methods:
                    score, fail, *_ = aggregate(data, method)
                    row.append(f"{score} ({fail})")
            scores.append(row)
            changes = [code]
            for x, y in pairs:
                data = shared if y == "Fixed5" else group
                d, *_, counts = compare(data, x, y)
                changes.append(f"{d} ({counts})")
            paired.append(changes)
        report += [
            f"### {label}",
            table(["Scroll", "Cases", *CORE, "Common Guide5", "Common Fixed5"], scores),
            table(["Scroll", *[f"{x} − {y}" for x, y in pairs]], paired),
        ]
    report += [
        "## Individual cases",
        (
            "Bold scores indicate failures. The first five scores use the main mask. "
            "Δ is Guide5 minus Adaptive. The last two scores use the common control mask."
        ),
    ]
    for label, cases, ctrl in panels[1:]:
        rows = []
        for case, row in cases.items():
            d = row["Guide5"].score - row["Adaptive"].score
            common = [brief(ctrl[case][m]) for m in ("Guide5", "Fixed5")]
            rows.append(
                [f"`{case}`", *[brief(row[m]) for m in CORE], f"{d:+.3f}", *common]
            )
        report += [
            f"### {label}",
            table(["Case", *CORE, "Δ", "Common Guide5", "Common Fixed5"], rows),
        ]
    links = [
        "freshA",
        "freshB",
        "atlas",
        "dev24",
        "dev9",
        "control",
        "control_atlas",
        "control_dev",
        "control_dev9",
    ]
    report += [
        "## Reproduce the report",
        (
            "Run `python benchmark/guided_summary.py` from the repository root using Python 3.11 or newer. "
            "The script reads the CSV files below and requires only the standard library."
        ),
        " · ".join(f"[{f}.csv]({f}.csv)" for f in links),
        (
            "[Simulation](../benchmark/guided_test.py) · [Fixed sites](../benchmark/site_control.py) · "
            "[PHerc1447](../benchmark/NEW_A.md) · [PHerc0814](../benchmark/NEW_B.md) · "
            "[ATLAS sampling](../benchmark/atlas_panel.py)"
        ),
    ]
    return "\n\n".join(report) + "\n"


if __name__ == "__main__":
    output = ROOT / "guided.md"
    output.write_text(results(), encoding="utf-8")
    print(output)
