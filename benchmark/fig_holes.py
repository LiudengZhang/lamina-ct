"""Plot the 24 enclosed-hole repairs on true axial CT sections.

Run after replay_holes.py with "python benchmark/fig_holes.py validation".
The overview shows each scroll's largest gain and loss among examples with
nonzero CT at every reference node. All sites get their own paired figure.
"""

from __future__ import annotations

import argparse
import csv
import json
from io import BytesIO
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from fig import DARK, KNOWN, MUTED, PRED, TRUTH, prep, stroke

LEFT, PANEL, GAP = 1.72, 4.85, 0.10
WIDTH = LEFT + 2 * PANEL + GAP + 0.14


def delta(row):
    baseline, lamina = row["methods"]
    return lamina[1] - baseline[1]


def draw_pair(fig, row, top, height):
    """Plot unrotated XY, unit pixel aspect, shared intensity and scale."""
    x, y = row["corner"]
    width, span = row["dims"]
    ox, oy = row["origin"]
    ct = row["img"]
    ny, nx = ct.shape
    active = ct[ct > 0]
    low, high = np.percentile(active, [1, 99.5]) if len(active) else (0, 255)
    # Minimise overlap between scale bar and the visible traces.
    paths = np.concatenate([row["reference"]] + [p for p, _, _ in row["methods"]])
    u, v = ((paths.reshape(-1, 2) - row["corner"]) / row["dims"]).T
    length = 500 / row["meta"]["pitch_um"]
    margin = length / width + 0.08
    right = ((u > 1 - margin) & (v > 0.8)).sum() <= ((u < margin) & (v > 0.8)).sum()
    xbar = x + (width * 0.96 - length if right else width * 0.04)
    ybar = y + span * 0.93
    for j, (trace, _, _) in enumerate(row["methods"]):
        ax = fig.add_axes(
            [
                (LEFT + j * (PANEL + GAP)) / WIDTH,
                1 - (top + row["height"]) / height,
                PANEL / WIDTH,
                row["height"] / height,
            ]
        )
        ax.set_axis_off()
        ax.imshow(
            ct,
            origin="upper",
            interpolation="bilinear",
            cmap="gray",
            vmin=low,
            vmax=high,
            extent=(ox - 0.5, ox + nx - 0.5, oy + ny - 0.5, oy - 0.5),
        )
        ax.set_xlim(x, x + width)
        ax.set_ylim(y + span, y)
        stroke(ax, row["reference"], TRUTH, 2.8, 1.3)
        stroke(ax, trace, PRED, 1.4)
        stroke(ax, row["known"], KNOWN, 2.8, 1.3)
        halo = [pe.withStroke(linewidth=3.6, foreground="#0b1319")]
        ax.plot(
            [xbar, xbar + length],
            [ybar, ybar],
            lw=2.1,
            color="white",
            solid_capstyle="butt",
            path_effects=halo,
        )
        ax.text(
            xbar + length / 2,
            ybar - 0.026 * span,
            "0.5 mm",
            color="white",
            fontsize=8.5,
            va="bottom",
            ha="center",
            path_effects=halo,
        )


def save(fig, path, summary):
    """Keep both mesh colors distinct with full resolution chroma."""
    for dpi in [120, 112, 105, 96, 90, 82, 76] if summary else [155, 144, 132, 120]:
        data = BytesIO()
        fig.savefig(
            data,
            format="jpg",
            dpi=dpi,
            pil_kwargs={"quality": 84 if summary else 89, "optimize": True, "subsampling": 0},
        )
        if data.tell() < 450_000:
            path.write_bytes(data.getvalue())
            return
    raise RuntimeError(f"File size exceeded for {path}")


def render(rows, path):
    summary = len(rows) > 1
    top = 0.95
    note = "Each image shows the XY section nearest the median target depth. Scores measure the entire hidden area on a 0–100 scale."
    extra = []
    if summary:
        extra.append(
            "Each scroll contributes its largest gain and loss among holes with nonzero CT at every reference vertex."
        )
    else:
        zero = rows[0]["zero"]
        if zero["zero_known"] or zero["zero_target"]:
            extra.append(
                f"Zero-valued CT samples at {zero['zero_target']:,} of 1,600 hidden nodes and {zero['zero_known']:,} of 3,300 collar nodes."
            )
        if rows[0]["methods"][0][2]:
            extra.append("* Papyrus Fill flagged this proposal for review. The displayed score includes it.")
    height = top + sum(r["height"] + 0.51 for r in rows) + 0.39 + 0.25 * len(extra)
    fig = plt.figure(figsize=(WIDTH, height), facecolor="white")

    def label(x, y, msg, size=10, color=DARK, bold=False, center=False):
        fig.text(
            x / WIDTH,
            1 - y / height,
            msg,
            va="center",
            ha="center" if center else "left",
            fontsize=size,
            color=color,
            fontweight="bold" if bold else "normal",
        )

    label(0.14, 0.29, "Repairing gaps in papyrus surfaces", 16, bold=True)
    label(0.14, 0.65, "40 × 40 hidden vertices with a 15-cell collar", 10.5, MUTED)
    for x, title, color in ((5.98, "Collar", KNOWN), (7.40, "Reference", TRUTH), (9.34, "Prediction", PRED)):
        swatch = fig.add_axes([x / WIDTH, 1 - 0.57 / height, 0.31 / WIDTH, 0.18 / height])
        swatch.set_axis_off()
        swatch.plot([0, 1], [0.5, 0.5], color=DARK, linewidth=6.8)
        swatch.plot([0, 1], [0.5, 0.5], color=color, linewidth=4)
        label(x + 0.4, 0.48, title, 10)
    for r in rows:
        for i, title in enumerate(("Papyrus Fill (CT only)", "Lamina")):
            _, score, flag = r["methods"][i]
            start = LEFT + i * (PANEL + GAP)
            text = f"{title}    {score:.2f}" + (" *" if flag else "")
            label(start + PANEL / 2, top + 0.18, text, 11.5, bold=True, center=True)
        top += 0.39
        y = top + r["height"] / 2
        name = r["meta"]["name"]
        label(0.14, y - 0.51, "PHerc. " + name[5:9], 11.4, bold=True)
        label(0.14, y - 0.21, "Site " + name[-2:], 10.5)
        label(0.14, y + 0.04, f"L2   z = {r['depth']}", 9.5, MUTED)
        d = delta(r)
        label(
            0.14,
            y + 0.48,
            f"{d:+.2f} pts".replace("-", "−"),
            11,
            "#006a55" if d > 0 else "#ab3f19",
            bold=True,
        )
        draw_pair(fig, r, top, height)
        top += r["height"] + 0.12
    label(0.14, top + 0.1, note, 9.1, MUTED)
    for i, msg in enumerate(extra):
        label(0.14, top + 0.36 + 0.25 * i, msg, 9.1, MUTED)
    save(fig, path, summary)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--csv", type=Path, help="Defaults to WORK/holes.csv")
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    checks = json.loads(Path(__file__).with_name("hole_checks.json").read_text())
    with (args.csv or args.work / "holes.csv").open(newline="") as handle:
        scores = {(r["case"], r["method"]): r for r in csv.DictReader(handle)}
    args.out.mkdir(parents=True, exist_ok=True)
    selected = []
    for scroll in ("0841", "1667"):
        eligible = []
        for name, check in sorted(checks.items()):
            if name[5:9] != scroll:
                continue
            row = prep(args.work, args.work / "cases2" / name / "arrays.npz", scores)
            row["zero"] = check
            if check["zero_target"] == 0 and check["zero_known"] == 0:
                eligible.append(row)
            render([row], args.out / f"hole_xy_{scroll}_{name[-2:]}.jpg")
        selected.extend([max(eligible, key=delta), min(eligible, key=delta)])
    render(selected, args.out / "hole_xy.jpg")


if __name__ == "__main__":
    main()
