"""Draw complete maps with the same local error criterion on both outputs."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from . import cross_bridge as cb


def plot(folder, path):
    fig, axes = plt.subplots(6, 6, figsize=(11, 11.5))
    fig.subplots_adjust(
        left=0.06, right=0.99, top=0.9, bottom=0.074, hspace=0.34, wspace=0.05
    )
    colors = ["#e8eef0", "#344654", "#048572", "#d04b25"]
    cmap = ListedColormap(colors)
    for (case, d, key, args, g, ref, _), data in cb.additional(folder):
        if d:
            continue
        name = case["name"]
        num = int(name.split("_")[-1])
        j = 3 * int(name.startswith("pherc1667"))
        old, new = [
            cb.bd.score(*ref, case, q[args[2]])[0][ref[-1]].reshape(80, 80)
            for q in cb.pair(args, g, data[key + "extra"])
        ]
        delta = np.where(old & new, 1, old * 2 + new * 3)
        for idx, (image, label) in enumerate(
            (
                (old, f"Balance   {old.sum()}"),
                (new, f"Cross   {new.sum()}"),
                (delta, f"{(old & ~new).sum()} fixed   /   {(new & ~old).sum()} new"),
            )
        ):
            ax = axes[num - 14, j + idx]
            ax.imshow(
                image.astype(int), interpolation="nearest", cmap=cmap, vmin=0, vmax=3
            )
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
            ax.set_title(label, fontsize=10, pad=4)
            if idx == 0 and not j:
                ax.set_ylabel(f"Window {num}", fontsize=10)
    fig.text(
        0.055,
        0.96,
        "Large errors and misses across all 12 new windows",
        weight="bold",
        fontsize=17,
    )
    for x, label in ((0.29, "PHerc1447   /   w062"), (0.76, "PHerc1667   /   w030")):
        fig.text(x, 0.935, label, fontsize=12, weight="bold", ha="center")
    fig.legend(
        handles=[
            Patch(facecolor=c, label=t)
            for c, t in zip(
                colors,
                ["Within tolerance", "Large error or miss", "Fixed", "Introduced"],
                strict=True,
            )
        ],
        loc="lower center",
        ncol=4,
        frameon=False,
        bbox_to_anchor=(0.5, 0.015),
    )
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--folder", type=Path, default=cb.EXAMPLES)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    plot(args.folder, args.out)
