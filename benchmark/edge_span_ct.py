"""Compare actual XY intersections with a common post-fit CT crop per window."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

from .edge_figure import xy_plane
from .edge_fit import EdgeVolume
from .edge_span import panels


def render(cache, path):
    from .fig import section

    fig, axes = plt.subplots(4, 3, figsize=(13, 8))
    fig.subplots_adjust(
        left=0.114, right=0.99, top=0.89, bottom=0.03, hspace=0.08, wspace=0.035
    )
    fig.suptitle("Where the bridge meets the opposite strip", fontsize=18, y=0.99)
    for i, row in enumerate(panel for panel in panels() if panel[0] == "test"):
        _, case, p, _, _, s, q, _, bundle, _, _, _ = row
        name = case["name"]
        z = int(np.rint(np.median(p[s, 2])))
        ref = section(p, s, z)
        # Align the display with the chart from near to far, after fitting.
        axis = (p[8:88, 127, :2] - p[8:88, 48, :2]).mean(0, dtype=float)
        axis /= np.linalg.norm(axis)
        rot = np.array([axis, [-axis[1], axis[0]]], float)
        curve = ref.reshape(-1, 2) @ rot.T
        center = (curve.min(0) + curve.max(0)) / 2
        width = int(
            np.ceil(
                max(280, np.ptp(curve[:, 0]) + 80, 2.2 * (np.ptp(curve[:, 1]) + 60))
            )
        )
        x, y = np.rint(center).astype(int)
        bounds = (
            x - width // 2,
            x + width // 2,
            y - round(width / 4.4),
            y + round(width / 4.4),
        )
        vol = EdgeVolume(cache, key=case["ct"])
        raw = xy_plane(vol, z, rot.T, bounds)
        print(name, z, vol.digest.hexdigest(), flush=True)
        bridge = q.copy()
        bridge[s] = bundle[name + "_opp8_V1"]
        for j, mesh in enumerate((q, bridge, p)):
            ax = axes[i, j]
            l, r, t, b = bounds
            ax.imshow(
                raw,
                extent=(l - 0.5, r - 0.5, b - 0.5, t - 0.5),
                cmap="gray",
                vmin=0,
                vmax=200,
            )
            ax.add_collection(
                LineCollection(
                    section(mesh, s, z) @ rot.T,
                    colors=["#ffad62", "#42f7cb", "#87cfff"][j],
                    linewidths=1.3,
                )
            )
            ax.set(xlim=(l, r), ylim=(b, t), xticks=[], yticks=[])
            if not j:
                ax.set_ylabel(
                    f"PHerc{name[5:9]}\nWindow {name[-1]}\nz = {z}",
                    rotation=0,
                    va="center",
                    labelpad=41,
                )
            if not i:
                ax.set_title(["One strip + CT", "Two strips + CT", "Withheld mesh"][j])
    fig.savefig(path, dpi=155, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    render(args.cache, args.out)
