"""Display a development recovery and a regression against one shared CT grid."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from lamina import flow

from . import cross_bridge as cb
from .guided_test import intersect


def figure(cache, path):
    examples = [("dev", "pherc1447_w062__side_10"), ("new", "pherc1667_w030__side_19")]
    fig, axes = plt.subplots(2, 2, figsize=(12, 5.8), sharex=True, sharey=True)
    fig.subplots_adjust(
        left=0.062, right=0.99, bottom=0.12, top=0.86, hspace=0.32, wspace=0.06
    )
    for i, (group, name) in enumerate(examples):
        record, extra = next(
            (r, z[r[2] + "extra"])
            for r, z in cb.trials(cb.EXAMPLES, group)
            if not r[1] and r[0]["name"] == name
        )
        case, _, _, args, g, ref, _ = record
        p, _, k, s = ref
        a, b, t = args
        fits = list(cb.pair(args, g, extra))
        masks = [cb.bd.score(*ref, case, q[t])[0][s].reshape(80, 80) for q in fits]
        # Illustrate where the classifications changed most, after scoring.
        row = int((masks[0] ^ masks[1]).sum(1).argmax())
        ct = cb.profiles(case, cache, *args)[row, 8:-8].T
        domain = b | t
        normal = flow.axes(a, domain)[t[domain]].reshape(80, 80, 3)[row]
        points = a[t].reshape(80, 80, 3)[row]
        gold = [
            intersect(p, k | s, point, n)
            for point, n in zip(points, normal, strict=True)
        ]
        for j, q in enumerate(fits):
            ax = axes[i, j]
            depth = ((q[t].reshape(80, 80, 3)[row] - points) * normal).sum(1)
            ax.imshow(
                ct,
                cmap="gray",
                aspect="auto",
                interpolation="bilinear",
                extent=(47.5, 127.5, 18.5, -18.5),
                vmin=0,
                vmax=200,
            )
            ax.plot(np.arange(48, 128), gold, color="#7cdfff", lw=1.7, ls="--")
            ax.plot(np.arange(48, 128), depth, color=["#ffb646", "#40ffb5"][j], lw=1.5)
            ax.set_ylim(13, -13)
            label = ["Balance", "Cross"][j]
            ax.set_title(
                f"PHerc{name[5:9]}   /   Window {name[-2:]}   /   Row {row + 8}      {label}",
                fontsize=11,
            )
            if j == 0:
                ax.set_ylabel("Depth (voxels)")
            if i:
                ax.set_xlabel("Grid column")
    fig.suptitle(
        "CT along the initial trace      /      Dashed blue shows the withheld surface",
        fontsize=14,
    )
    fig.savefig(path, dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    figure(args.cache, args.out)
