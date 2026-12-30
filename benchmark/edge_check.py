"""Export a worked PHerc1667 example or chart errors on the four later positions."""

import argparse
import csv
from pathlib import Path

import numpy as np

from lamina import cli

from .edge_pins import BUNDLE, panels, sites
from .review_budget import evaluate


def export(out):
    out.mkdir(parents=True, exist_ok=False)
    _, case, p, _, k, s, q = next(
        item for item in panels() if item[1]["name"] == "pherc1667_w030__side_1"
    )
    # Convert the local level-two positions to level zero for VC and the pins file.
    meta = {"scale": [0.05, 0.05]}

    def write(name, xyz, mask):
        full = np.where(mask[..., None], xyz * 4 + 1.5, -1).astype("f4")
        cli._write(out / (name + ".tifxyz"), full, meta, mask.astype("u1") * 255)

    write("Input", p, k)
    write("Automatic", q, k | s)
    with np.load(BUNDLE) as data:
        for mode, count in (("one", 1), ("three", 3)):
            with (out / (mode + ".csv")).open("x", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["row", "col", "x", "y", "z"])
                for pt in sites(s)[:count]:
                    writer.writerow([*pt, *(p[pt] * 4 + 1.5).tolist()])
            candidate = q.copy()
            candidate[s] = data[case["name"] + "_" + mode + "_V1"]
            write(mode, candidate, k | s)
    (out / "CREDITS.txt").write_text(
        "PHerc1667 w030. G. Angelotti et al., Vesuvius Challenge, 2026. CC BY-NC 4.0.\n"
        "Local crops, synthetic masks and simulated XYZ from the hidden surface.\n"
        "https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\n"
    )


def figure(path):
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap

    fig, axes = plt.subplots(4, 3, figsize=(8, 9))
    fig.subplots_adjust(
        left=0.23, right=0.98, bottom=0.05, top=0.87, hspace=0.32, wspace=0.05
    )
    fig.suptitle("Far-edge checks on four additional windows", fontsize=16, y=0.98)
    fig.text(
        0.5,
        0.925,
        "Red = large error or no match     •     Gold = simulated XYZ constraint",
        ha="center",
    )
    with np.load(BUNDLE) as data:
        for i, (group, case, p, n, k, s, q) in enumerate(
            row for row in panels() if row[0] == "repeat"
        ):
            grid = s.copy()
            for pt in sites(s):
                grid[pt] = False
            for j, mode in enumerate(("auto", "one", "three")):
                a = q.copy()
                if j:
                    a[s] = data[case["name"] + "_" + mode + "_V1"]
                bad, _, _ = evaluate(p, n, a, k, s, grid, case["spacing_vox"])
                ax = axes[i, j]
                ax.imshow(
                    bad[s].reshape(80, 80),
                    vmin=0,
                    vmax=1,
                    cmap=ListedColormap(["#e6eef1", "#b83441"]),
                    interpolation="nearest",
                )
                ax.set_xticks([])
                ax.set_yticks([])
                ax.set_xlabel(
                    f"{bad.sum():,} / {grid.sum():,}   ({100 * bad.sum() / grid.sum():.1f}%)",
                    fontsize=10,
                )
                if i == 0:
                    ax.set_title(("Automatic", "One point", "Three points")[j])
                if j == 0:
                    ax.set_ylabel(
                        f"PHerc{case['name'][5:9]}\nWindow {case['name'][-1]}",
                        rotation=0,
                        labelpad=46,
                        va="center",
                    )
                for r, c in sites(s)[: (0, 1, 3)[j]]:
                    ax.plot(
                        c - 48,
                        r - 8,
                        "o",
                        color="#ffbd3f",
                        mec="#343434",
                        ms=6,
                        clip_on=False,
                    )
    fig.savefig(path, dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    cmd = ap.add_mutually_exclusive_group(required=True)
    cmd.add_argument("--out", type=Path)
    cmd.add_argument("--figure", type=Path)
    args = ap.parse_args()
    if args.out:
        export(args.out)
    else:
        figure(args.figure)
