"""Export four two-sided examples and plot their shared evaluation masks."""

import argparse
from pathlib import Path

import numpy as np

from lamina import cli

from .edge_span import panels, predictions


def export(root):
    root.mkdir(parents=True, exist_ok=False)
    (root / "CREDITS.txt").write_text(
        "PHerc1447 w062 and PHerc1667 w030. G. Angelotti et al., Vesuvius Challenge, 2026. CC BY-NC 4.0.\n"
        "Cropped meshes and simulated blank squares. Level-zero XYZ. Reference is for evaluation only.\n"
        "https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\n"
    )
    for row in panels():
        group, case, p, _, _, s, _, _, _, seed, known, target = row
        if group != "test":
            continue
        folder = root / case["name"]
        folder.mkdir()
        factor = 2 ** int(case["ct"].split("/")[-1])
        scale = 0.25 if factor == 1 else 0.05
        reference = seed.copy()
        reference[target] = p[s]
        crops = {"Input": seed, "Reference": reference}
        crops.update(
            {
                mode: full
                for mode, full, _, _ in predictions(row)
                if mode in ("plate", "opp8")
            }
        )
        for name, arr in crops.items():
            mask = known if name == "Input" else known | target
            coords = np.where(
                mask[..., None], arr * factor + (factor - 1) / 2, -1
            ).astype("f4")
            cli._write(
                folder / (name + ".tifxyz"),
                coords,
                {"scale": [scale] * 2},
                mask.astype("u1") * 255,
            )


def figure(path):
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap

    fig, axes = plt.subplots(4, 3, figsize=(8.6, 8.4))
    fig.subplots_adjust(
        left=0.19, right=0.985, top=0.86, bottom=0.05, hspace=0.37, wspace=0.10
    )
    fig.suptitle("Bridging a blank square between two strips", fontsize=16, y=0.985)
    fig.text(
        0.5,
        0.935,
        "Gold = approved input     ·     Red = large error or missing match",
        ha="center",
    )
    for i, row in enumerate(r for r in panels() if r[0] == "test"):
        name = row[1]["name"]
        for j, (mode, _, bad, stats) in enumerate(predictions(row)):
            if mode == "adapt":
                continue
            grid = np.full((80, 128), 2, dtype=int)
            grid[:, 40:120] = bad[row[5]].reshape(80, 80)
            if mode == "one":
                grid[:, 120:] = 3
            ax = axes[i, j]
            ax.imshow(
                grid,
                vmin=0,
                vmax=3,
                cmap=ListedColormap(["#e2edf1", "#bd3748", "#efbb5c", "#ffffff"]),
                interpolation="nearest",
            )
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_xlabel(
                f"{stats['bad']:,} / 6,400   ({stats['bad'] / 64:.1f}%)", fontsize=10
            )
            if not i:
                ax.set_title(
                    ("One strip + CT", "Two strips · geometry", "Two strips + CT")[j],
                    fontsize=11,
                )
            if not j:
                ax.set_ylabel(
                    f"PHerc{name[5:9]}\nWindow {name[-1]}",
                    rotation=0,
                    va="center",
                    labelpad=43,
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
