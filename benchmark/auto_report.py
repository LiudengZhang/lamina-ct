"""Build the automated trial tables from published measurements."""

import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1] / "results"
METHODS = ["ThinPlate", "PF_CT", "V1", "Adaptive", "Polish", "Mean", "Blend"]


def read(name, n):
    cases = defaultdict(dict)
    with (ROOT / name).open() as stream:
        for row in csv.DictReader(stream):
            x = cases[row["case"]]
            if row["method"] in x or int(row["vertices"]) != 1600:
                raise ValueError("Duplicate result or wrong evaluation mask")
            x[row["method"]] = float(row["score"])
            x["scan"] = row["scan"]
            x["flags"] = int(row["pf_warning_count"])
            x[row["method"] + "_bad"] = float(row["bad_pct"])
    if len(cases) != n or not all(set(METHODS) <= set(r) for r in cases.values()):
        raise ValueError("Expected complete balanced method coverage")
    return cases


def heading(row):
    return "| " + " | ".join(str(c) for c in row) + " |"


def table(fields, rows):
    return "\n".join(
        [
            heading(fields),
            heading(["---"] + ["---:"] * (len(fields) - 1)),
            *(heading(r) for r in rows),
        ]
    )


def scores(label, rows):
    return [label, len(rows), *(f"{mean(r[m] for r in rows):.3f}" for m in METHODS)]


def contrast(rows, first, base):
    d = [row[first] - row[base] for row in rows]
    signs = [sum(x > 0 for x in d), sum(x == 0 for x in d), sum(x < 0 for x in d)]
    return [
        first + " − " + base,
        f"{mean(d):+.3f}",
        f"{median(d):+.3f}",
        f"{min(d):+.3f}",
        f"{max(d):+.3f}",
        " / ".join(map(str, signs)),
    ]


def report():
    held = read("auto.csv", 22)
    dev = read("auto_dev.csv", 90)
    rows = list(held.values())
    scans = sorted({r["scan"] for r in rows})
    macro = [
        {m: mean(r[m] for r in rows if r["scan"] == s) for m in METHODS} for s in scans
    ]
    groups = [scores("All gaps", rows)]
    for s in ["PHerc1447", "PHerc0814", "ATLAS"]:
        group = [
            row
            for name, row in held.items()
            if (name.startswith("atlas_") if s == "ATLAS" else row["scan"] == s)
        ]
        groups.append(scores(s, group))
    groups.extend(
        [
            scores("Scan means", macro),
            scores("Without PHerc1447", [r for r in rows if r["scan"] != "PHerc1447"]),
            scores("Without PF warning", [r for r in rows if not r["flags"]]),
        ]
    )
    pairs = [
        ("Polish", "Adaptive"),
        ("Polish", "PF_CT"),
        ("Blend", "Adaptive"),
        ("Blend", "PF_CT"),
        ("Blend", "Mean"),
        ("Adaptive", "V1"),
        ("Adaptive", "PF_CT"),
    ]
    output = [
        "# Automatic repair on 22 additional gaps",
        "These 22 patches come from 14 previously sampled scan identifiers. No test target overlaps an earlier chart window on either native grid. PHerc0814 shares some approved rim vertices. ATLAS selections have separate physical bounding boxes. This study measures new locations on familiar scans. [Selection](../benchmark/NEW_REGIONS.md) · [Plan](../benchmark/AUTO_PROTOCOL.md) · [Checksums](auto.sha256)",
        "All methods have the same approved collar and no simulated or manual marks. Each score uses all 1,600 hidden vertices. A score of 100 means full geometric credit under the forward metric. The score gives full credit within two voxels of the reference along its normal, dropping linearly to zero at half the nominal 122.2 µm layer spacing. Missing coverage earns zero. The experiment does not measure ink readability.",
        "## What changed",
        "The primary test adds [one CT registration step](../POLISH.md) to Adaptive. Its mean increase was 0.25 points with a loss of 5.49 points on one PHerc1447 patch. The secondary test uses [geometric blending](../BLEND.md) of Adaptive and Papyrus Fill CT. Compare that method with both inputs and their arithmetic mean. It requires a second proposal. Both extensions are experimental.",
        table(["Panel", "N", *METHODS], groups),
        "The main row weights each gap equally. The last three rows are sensitivity checks. Scan means give equal weight to each of 14 scan identifiers. The overall difference between Blend and PF_CT is concentrated on PHerc1447. Without that scan the difference falls to 0.36 points and the arithmetic mean scores higher than Blend. One PHerc1447 proposal (04) carried a weak-support warning from Papyrus Fill. We kept it in the main table.",
        "## Paired score changes",
        table(
            ["Comparison", "Mean", "Median", "Smallest", "Largest", "Win / tie / loss"],
            [contrast(rows, *p) for p in pairs],
        ),
        "## Large errors and coverage",
        "Bad vertices are uncovered or reach the error cutoff. A patch fails the diagnostic when its bad fraction exceeds 10%. The automatic CT-based methods had no such failures here. A high average cannot exclude individual sheet jumps.",
        table(
            ["Method", "Mean bad %", "Failures"],
            [
                [
                    m,
                    f"{mean(r[m + '_bad'] for r in rows):.3f}",
                    sum(r[m + "_bad"] > 10 for r in rows),
                ]
                for m in METHODS
            ],
        ),
        "![Largest positive and negative changes for each new method with matching CT and XY views](auto.jpg)",
        "The four examples show the extremes of Polish versus Adaptive and Blend versus PF_CT. PHerc1447 region 00 illustrates a limitation of comparing against a single CT method. The simple thin plate scored 99.89 there, higher than Blend.",
        "## All 22 cases",
        table(
            ["Case", *METHODS],
            [
                [f"`{n}`", *(f"{r[m]:.2f}" for m in METHODS)]
                for n, r in sorted(held.items())
            ],
        ),
        "## Development data",
        "The earlier 90 patches were available for experimentation, including tuning the optical flow parameters and blend rule. Only the 22 patches above form the new comparison. The development scores below use the full 1,600-vertex mask. The older guided report uses a different scoring mask.",
        table(
            ["Panel", "N", *METHODS],
            [
                scores("All earlier", list(dev.values())),
                scores(
                    "Earlier 57",
                    [
                        r
                        for n, r in dev.items()
                        if n.startswith(("pherc1447", "pherc0814", "atlas"))
                    ],
                ),
            ],
        ),
        "[New regions](auto.csv) · [Development cases](auto_dev.csv) · [CLI round trip](auto_cli.csv) · [How to rerun](../benchmark/NEW_REGIONS.md)",
    ]
    return "\n\n".join(output) + "\n"


if __name__ == "__main__":
    (ROOT / "auto.md").write_text(report(), encoding="utf-8")
