"""Illustrate both a threshold crossing and a costly one-point correction."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap

from .bridge_mark import BUNDLE, FEATURES, evaluate, later, mark, reopen


def figure(out):
    fig, axes = plt.subplots(2, 4, figsize=(11, 6.6), width_ratios=(1.3, 1, 1, 1))
    fig.subplots_adjust(
        left=0.07, right=0.98, bottom=0.1, top=0.84, hspace=0.38, wspace=0.18
    )
    palette = ListedColormap(["#e4ebef", "#8f4457", "#068d83", "#d05519"])
    with np.load(BUNDLE) as data:
        for row, (window, depth) in enumerate([(21, -11), (23, 11)]):
            name = f"pherc1667_w030__side_{window}"
            case, q, b, t, (p, n, k, s) = next(
                r for r in later(data) if r[0]["name"] == name
            )
            obs = {key: data[name + "_" + key] for key in FEATURES}
            i, j = obs["sites"][2]
            grid = s.copy()
            for u, v in obs["sites"]:
                if u >= 0:
                    grid[8 + u, 48 + v] = False
            field = mark.move(obs, 2, depth)
            other = mark.apply(q, b, t, "right", field)
            maps = []
            for fit in (q, other):
                pred = np.where(k[..., None], p, -1.0).astype("f4")
                pred[s] = reopen(case, fit[t])
                bad = evaluate(p, n, pred, k, s, grid, case["spacing_vox"])[0]
                maps.append(bad[s].reshape(80, 80))
            a, z = maps
            ax = axes[row, 0]
            ax.plot(np.arange(-16, 17), obs["rays"][2], color="#233745")
            ax.axvline(0, color="#777777", ls=":")
            ax.axvline(depth, color="#007c75")
            ax.set_title(f"Window {window}    /    {depth:+} voxels")
            ax.set_ylabel("CT intensity")
            ax.set_xticks([-16, -8, 0, 8, 16])
            for ax, m, title in zip(
                axes[row, 1:],
                [a, z, 2 * (a & ~z) + 3 * (z & ~a)],
                [
                    f"Before    {a.sum()}",
                    f"After    {z.sum()}",
                    f"{(a & ~z).sum()} fixed, {(z & ~a).sum()} added",
                ],
                strict=True,
            ):
                ax.imshow(m, cmap=palette, vmin=0, vmax=3, interpolation="nearest")
                ax.plot(j, i, "+", color="black", markersize=10)
                ax.set_title(title)
                ax.axis("off")
    fig.suptitle(
        "PHerc1667    /    One simulated depth on a fitted bridge", fontsize=16
    )
    fig.text(
        0.5,
        0.91,
        "Left to right along the bridge. The cross marks the sampled CT profile.",
        ha="center",
    )
    fig.text(
        0.5,
        0.025,
        "Maroon   large error or miss        Teal   fixed        Orange   newly introduced",
        ha="center",
    )
    fig.savefig(out, dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    figure(parser.parse_args().out)
