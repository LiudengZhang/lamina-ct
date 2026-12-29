"""Regenerate the paired plot and tables from the 24-site follow-up CSV.

From the repository root, run python benchmark/report.py. To use fresh
predictions, pass the CSV produced by replay_holes.py as the first argument.
"""

from __future__ import annotations

import argparse
import csv
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
METHODS = ("Lamina", "PF_ct", "ThinPlate")
SCROLLS = {"0841": "PHerc0841 w00", "1667": "PHerc1667 w030"}
DARK, MUTED, ACCENT = "#0d2539", "#465d70", "#c11a55"


def points(x, signed=False):
    """Convert hundredths of a point to two decimals, rounding half up."""
    v = (Decimal(str(float(x))) / 100).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
    return f"{v:+.2f}" if signed else f"{v:.2f}"


def read_panel(path):
    checks = json.loads((HERE / "hole_checks.json").read_text())
    names = sorted(checks)
    if len(names) != 24:
        raise ValueError("Expected the 24 follow-up sites")
    rows = {}
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            key = row["case"], row["method"]
            if (
                key in rows
                or key[0] not in checks
                or key[1] not in METHODS
                or row["split"] != "followup_holes"
                or row["scroll"] != key[0][5:9]
                or int(row["cells"]) != 1600
            ):
                raise ValueError(f"Unexpected or duplicate record {key}")
            rows[key] = row
    if len(rows) != len(names) * len(METHODS):
        raise ValueError("Each site requires three predictions")

    def metric(field):
        a = np.array([[float(rows[n, m][field]) for m in METHODS] for n in names])
        if not np.all((a >= 0) & (a <= 1)):
            raise ValueError(f"Invalid {field}")
        # harness.evaluate fractions are stored to four decimal places.
        return np.rint(a * 10_000).astype(int)

    zero = np.array(
        [checks[n]["zero_known"] + checks[n]["zero_target"] > 0 for n in names]
    )
    flag = np.array([bool(rows[n, "PF_ct"]["flag"].strip()) for n in names])
    return names, metric("score"), metric("wrong_sheet"), zero, flag


def scroll_mask(names, scroll):
    return np.array([name[5:9] == scroll for name in names])


def summary(panel):
    names, scores, wrong, zero, flag = panel
    fail = wrong > 1000
    gain = scores[:, 0] - scores[:, 1]
    groups = [
        ("All sites", np.ones(len(names), dtype=bool)),
        *((label, scroll_mask(names, k)) for k, label in SCROLLS.items()),
        ("Omit sites with zero CT¹", ~zero),
        ("Omit flagged sites²", ~flag),
        ("Omit sites with either condition", ~(zero | flag)),
    ]
    lines = [
        "# Surface recovery on 24 enclosed gaps",
        "",
        (
            "The two CT solvers received the same approved collar around each hidden square. "
            "The thin plate uses the collar geometry alone. Each site has equal weight."
        ),
        "",
        "![Paired geometry scores at every site](paired.svg)",
        "",
        "## Scores and paired differences",
        "",
        (
            "Scores range from 0 to 100. Higher scores indicate closer agreement with the published trace. "
            "Differences are Lamina minus Papyrus Fill CT, in points. Wins require a strictly higher score."
        ),
        "",
        "| Sites | n | Lamina | Papyrus Fill CT | Thin plate | Mean difference | Median difference | Wins |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, mask in groups:
        v = gain[mask]
        cells = [
            label,
            str(len(v)),
            *map(points, scores[mask].mean(0)),
            points(v.mean(), True),
            points(np.median(v), True),
            str((v > 0).sum()),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines.extend(
        [
            "",
            (
                "¹ Exclude both PHerc1667 sites with zero CT intensity at one or more reference vertices. "
                "Site 00 had 1,600 of 1,600 target vertices at zero. Site 09 had 52. "
                "The checks used reference positions solely to characterize the inputs."
            ),
            "",
            (
                "² Exclude the three sites that Papyrus Fill flagged for review. This selection depends "
                "on the comparator. The main analysis scores every proposal, including those flagged."
            ),
            "",
            "## Failures",
            "",
            (
                "A site fails when more than 10% of the 1,600 target vertices lack coverage or "
                "have an absolute normal error of at least half the nominal sheet spacing. "
                "The percentages in parentheses are the mean fractions of affected vertices across sites."
            ),
            "",
            "| Sites | Lamina | Papyrus Fill CT | Thin plate |",
            "|---|---:|---:|---:|",
        ]
    )
    for label, mask in groups:
        cells = [
            f"{n}/{mask.sum()} ({points(p)}%)"
            for n, p in zip(fail[mask].sum(0), wrong[mask].mean(0))
        ]
        lines.append("| " + " | ".join([label, *cells]) + " |")
    lines.extend(
        [
            "",
            "## Individual sites",
            "",
            (
                "Bold scores mark failures by the same rule. The last column identifies sites omitted "
                "only in the sensitivity checks."
            ),
            "",
            "| Scroll | Site | Lamina | Papyrus Fill CT | Thin plate | Difference | Notes |",
            "|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for i, name in enumerate(names):
        vals = [
            f"**{points(x)}**" if bad else points(x)
            for x, bad in zip(scores[i], fail[i])
        ]
        notes = ", ".join(
            label
            for test, label in [(zero[i], "Zero CT"), (flag[i], "Export warning")]
            if test
        )
        line = [SCROLLS[name[5:9]], name[-2:], *vals, points(gain[i], True), notes]
        lines.append("| " + " | ".join(line) + " |")
    lines.extend(
        [
            "",
            (
                "The follow-up used new sites on two previously examined sheets. Padded CT volumes can "
                "overlap. These paired comparisons describe reconstruction of enclosed gaps on these "
                "sheets. They cannot establish readability, accuracy on other scrolls or performance "
                "on open edges."
            ),
            "",
            (
                "[Protocol](../benchmark/HOLES.md) · [All measurements](holes.csv) · "
                "[CT coverage](../benchmark/hole_checks.json)"
            ),
            "",
        ]
    )
    return "\n".join(lines)


def figure(panel, path):
    names, scores, wrong, zero, flag = panel
    colors = (ACCENT, DARK)
    fig = plt.figure(figsize=(11.8, 7.45), facecolor="white")

    def title(x, y, text, size=10, color=DARK, weight="normal", align="left"):
        fig.text(
            x, y, text, fontsize=size, weight=weight, color=color, va="center", ha=align
        )

    title(0.045, 0.944, "Enclosed gaps in two papyrus sheets", 19, weight="bold")
    diff = scores[:, 0] - scores[:, 1]
    title(
        0.045,
        0.887,
        f"Lamina scored higher at {(diff > 0).sum()} of {len(names)} sites. "
        f"Mean difference {points(diff.mean(), True)} points, median {points(np.median(diff), True)}.",
        11,
        MUTED,
    )
    for x, j, lab in [(0.044, 0, "Lamina"), (0.197, 1, "Papyrus Fill CT")]:
        title(x, 0.828, "●" if j == 0 else "◆", 13, colors[j])
        title(x + 0.019, 0.828, lab, 10, colors[j], "bold")
    title(0.39, 0.828, "Surface agreement score   /   100", 10, MUTED)
    title(0.952, 0.828, "Δ = Lamina − Papyrus Fill CT", 10, MUTED, align="right")
    for i, (code, label) in enumerate(SCROLLS.items()):
        mask = scroll_mask(names, code)
        x0 = 0.085 + i * 0.48
        width = 0.337
        ax = fig.add_axes([x0, 0.158, width, 0.535])
        ax.set_xlim(min(40, 10 * np.floor(scores[:, :2].min() / 1000)), 101.5)
        ax.set_ylim(11.65, -0.65)
        ax.set_xticks(np.arange(ax.get_xlim()[0], 101, 10))
        ax.tick_params(length=0, labelsize=9, colors=MUTED, pad=6)
        ax.set_yticks([])
        for side in ax.spines.values():
            side.set_visible(False)
        ax.grid(axis="x", color="#dce4eb", lw=0.7)
        ax.set_axisbelow(True)
        title(x0 - 0.04, 0.757, label, 12, weight="bold")
        title(
            x0 + width + 0.05,
            0.757,
            "Mean Δ  " + points(diff[mask].mean(), True),
            10,
            MUTED,
            "bold",
            "right",
        )
        for y, k in enumerate(np.flatnonzero(mask)):
            a, b = scores[k, :2] / 100
            ax.plot([a, b], [y, y], color="#9aaeba", lw=2.1, solid_capstyle="round")
            ax.scatter(
                [b],
                [y],
                s=47,
                color=DARK,
                marker="D",
                edgecolor="white",
                lw=0.55,
                zorder=3,
            )
            ax.scatter(
                [a],
                [y],
                s=49,
                color=ACCENT,
                marker="o",
                edgecolor="white",
                lw=0.75,
                zorder=4,
            )
            trans = ax.get_yaxis_transform()
            mark = ("*" if zero[k] else "") + ("†" if flag[k] else "")
            ax.text(
                -0.115,
                y,
                names[k][-2:] + mark,
                transform=trans,
                fontsize=9.3,
                color=MUTED,
                va="center",
            )
            ax.text(
                1.149,
                y,
                points(diff[k], True),
                transform=trans,
                ha="right",
                va="center",
                fontsize=9.5,
                weight="bold",
                color=ACCENT if a > b else DARK,
            )
        for j in [0, 1]:
            failures = (wrong[mask, j] > 1000).sum()
            title(
                x0 - 0.04 + j * 0.174,
                0.072,
                f"{'Lamina' if j == 0 else 'Papyrus Fill CT'} failures   {failures}/{mask.sum()}",
                9.2,
                colors[j],
                "bold",
            )
    title(
        0.045,
        0.027,
        "*  Zero CT samples      †  Papyrus Fill warning      "
        "A site fails if over 10% of its vertices are uncovered or at least half a sheet spacing from the trace.",
        8.6,
        MUTED,
    )
    fig.savefig(
        path,
        dpi=132,
        metadata={"Software": "Matplotlib"},
        pil_kwargs={"optimize": True},
    )
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "csv", type=Path, nargs="?", default=HERE.parent / "results/holes.csv"
    )
    parser.add_argument("--out", type=Path, default=HERE.parent / "results")
    opts = parser.parse_args()
    opts.out.mkdir(exist_ok=True, parents=True)
    data = read_panel(opts.csv)
    (opts.out / "summary.md").write_text(summary(data), encoding="utf-8")
    figure(data, opts.out / "paired.png")
