"""Export both pin locations on all four extra windows, or plot their errors."""

import argparse
import csv
from pathlib import Path

import numpy as np

from lamina import cli

from .edge_offset import CASES, PACKS, PAIRS, ROOT
from .edge_pins import sites
from .edge_prior import strip_cases
from .review_budget import evaluate


def examples():
    with np.load(ROOT / "examples" / PACKS[1]) as data:
        for _, case, p, n, k, s, q, _ in strip_cases(data, CASES):
            proposals = {"auto": q}
            for method in PAIRS:
                a = q.copy()
                a[s] = data[case["name"] + "_" + method + "_V1"]
                proposals[method] = a
            yield case, p, n, k, s, proposals


def export(out):
    out.mkdir(parents=True, exist_ok=False)
    (out / "CREDITS.txt").write_text(
        "PHerc1447 w062 and PHerc1667 w030. G. Angelotti et al., Vesuvius Challenge, 2026. CC BY-NC 4.0.\n"
        "Local crops. Masks and XYZ responses are simulated. All meshes use level-zero XYZ.\n"
        "https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\n"
    )
    for case, p, _, k, s, proposals in examples():
        folder = out / case["name"]
        folder.mkdir()
        factor = 2 ** int(case["ct"].split("/")[-1])
        scale = 0.25 if factor == 1 else 0.05
        offset = (factor - 1) / 2
        for name, a in {"Input": p, **proposals, "Reference": p}.items():
            valid = k if name == "Input" else k | s
            full = np.where(valid[..., None], a * factor + offset, -1).astype("f4")
            cli._write(
                folder / (name + ".tifxyz"),
                full,
                {"scale": [scale] * 2},
                valid.astype("u1") * 255,
            )
        for label, pt in zip(("top", "bottom"), sites(s)[1:], strict=True):
            with (folder / (label + ".csv")).open("x", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["row", "col", "x", "y", "z"])
                writer.writerow([*pt, *(p[pt] * factor + offset).tolist()])


def figure(path):
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap

    fig, axes = plt.subplots(4, 5, figsize=(10, 8.7))
    fig.subplots_adjust(
        left=0.16, right=0.99, bottom=0.05, top=0.86, hspace=0.37, wspace=0.08
    )
    fig.suptitle("What changes with one verified position?", fontsize=17, y=0.99)
    fig.text(
        0.5,
        0.94,
        "Red = large error or no match     •     Gold = simulated XYZ point     •     6,397 scored per map",
        ha="center",
    )
    for i, (case, p, n, k, s, proposals) in enumerate(examples()):
        grid = s.copy()
        for pt in sites(s):
            grid[pt] = False
        for j, a in enumerate(proposals.values()):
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
                f"{bad.sum():,}  ({100 * bad.sum() / grid.sum():.1f}%)", fontsize=10
            )
            if i == 0:
                ax.set_title(
                    (
                        "No point",
                        "Upper · old",
                        "Upper · joint",
                        "Lower · old",
                        "Lower · joint",
                    )[j],
                    fontsize=11,
                )
            if j == 0:
                ax.set_ylabel(
                    f"PHerc{case['name'][5:9]}\nWindow {case['name'][-1]}",
                    rotation=0,
                    labelpad=46,
                    va="center",
                )
            else:
                r, c = sites(s)[1 if j <= 2 else 2]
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
    plt.close(fig)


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
