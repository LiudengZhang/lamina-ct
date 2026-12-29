"""Render the contiguous repair experiment and export two complete L0 meshes."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from fig import DARK, KNOWN, MUTED, PRED, TRUTH, section, stroke
from matplotlib.patches import Rectangle
from replay import load
from scipy.ndimage import map_coordinates

from lamina.cli import _write


def render(p, volume, origin):
    """Five samples per mesh interval. Trilinear mean through three normal levels."""
    r = np.arange((len(p) - 1) * 5 + 1) / 5
    grid = np.stack(np.meshgrid(r, r, indexing="ij"))
    xyz = np.stack(
        [map_coordinates(a, grid, order=1) for a in p.transpose(2, 0, 1)], axis=2
    )
    n = np.cross(*np.gradient(xyz, axis=(0, 1)))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    return np.mean(
        [
            map_coordinates(
                volume,
                (xyz - origin + d * n).transpose(2, 0, 1)[::-1],
                order=1,
                output="f4",
            )
            for d in [-1, 0, 1]
        ],
        axis=0,
    )


def assemble(work, data):
    # Use the central patch of each previously fetched crop. Nothing is
    # blended across repaired boundaries. The outer 15-cell rims overlap.
    names = ["P", "PF_ct", "Lamina"]
    canvases = [np.zeros((896, 896), "f4") for _ in names]
    for i, f in enumerate(sorted((work / "cases2").glob("*/arrays.npz"))):
        _, ct, origin, *_ = load(f, work)
        r, c = np.array(divmod(i, 3)) * 55
        for base, key in zip(canvases, names):
            img = render(data[key][r : r + 70, c : c + 70], ct, origin)
            base[r * 5 : r * 5 + 346, c * 5 : c * 5 + 346] = img
    return canvases


def main(work, out, export):
    z = np.load(work / "combined.npz")
    images = assemble(work, z)
    vm = np.percentile(images[0], [0.5, 99.5])
    pitch = z["pitch_um"]
    fig = plt.figure(figsize=(13.2, 8.15), facecolor="white")

    def label(x, y, s, size=10, color=DARK, bold=False, **kw):
        fig.text(
            x,
            y,
            s,
            ha=kw.get("ha", "left"),
            va="center",
            color=color,
            fontsize=size,
            weight="bold" if bold else "normal",
        )

    label(0.014, 0.957, "Nine repairs on one continuous papyrus surface", 17, bold=True)
    label(
        0.014,
        0.913,
        "PHerc1667   /   w030      ·      8.64 mm field      ·      14,400 hidden vertices      ·      18,000 fixed vertices",
        10,
        MUTED,
    )
    for j, (title, a) in enumerate(
        zip(["Published trace", "Papyrus Fill  ·  CT only", "Lamina"], images)
    ):
        x = 0.014 + 0.326 * j
        label(x + 0.16, 0.855, title, 12, bold=True, ha="center")
        ax = fig.add_axes([x, 0.309, 0.32, 0.32 * 13.2 / 8.15])
        ax.imshow(a, cmap="gray", vmin=vm[0], vmax=vm[1], interpolation="lanczos")
        ax.set_axis_off()
        if j == 0:
            for rr, cc in np.ndindex(3, 3):
                ax.add_patch(
                    Rectangle(
                        (72.5 + 275 * cc, 72.5 + 275 * rr),
                        200,
                        200,
                        linewidth=0.9,
                        edgecolor=KNOWN,
                        facecolor="none",
                    )
                )
        ax.plot([28, 28 + 1000 / pitch], [861, 861], lw=3, color="white")
        ax.text(
            28,
            838,
            "1 mm",
            color="white",
            fontsize=9,
            bbox={"fc": DARK, "alpha": 0.78, "lw": 0, "pad": 2},
        )
    label(
        0.014,
        0.271,
        "Boxes mark hidden squares on the reference. Both repairs use the same CT contrast and viewing depth.",
        10,
        MUTED,
    )
    # Inspect the central tile at its median reference z.
    f = sorted((work / "cases2").glob("*/arrays.npz"))[4]
    _, vol, o, _, k, s = load(f, work)
    p = z["P"][55:125, 55:125]
    depth = int(np.rint(np.median(p[s, 2])))
    xy = vol[depth - o[2]]
    lo, hi = np.percentile(xy[xy > 0], [1, 99.5])
    mid = section(p, s, depth).mean((0, 1))
    width = 300
    height = width * 0.193 * 8.15 / (0.32 * 13.2)
    label(0.014, 0.204, "Centre tile in axial CT", 12, bold=True)
    label(0.014, 0.164, f"Level 2     /     z = {depth}", 10, MUTED)
    for j, (name, color) in enumerate(
        [("Approved rim", KNOWN), ("Published trace", TRUTH), ("Proposed trace", PRED)]
    ):
        y = 0.116 - 0.037 * j
        fig.add_artist(
            Rectangle(
                (0.015, y - 0.008), 0.029, 0.016, transform=fig.transFigure, color=DARK
            )
        )
        fig.add_artist(
            Rectangle(
                (0.016, y - 0.003), 0.027, 0.006, transform=fig.transFigure, color=color
            )
        )
        label(0.054, y, name, 9)
    for j, key in enumerate(["PF_ct", "Lamina"]):
        ax = fig.add_axes([0.34 + 0.326 * j, 0.026, 0.32, 0.193])
        ax.set_axis_off()
        ax.imshow(
            xy,
            extent=(
                o[0] - 0.5,
                o[0] + xy.shape[1] - 0.5,
                o[1] + xy.shape[0] - 0.5,
                o[1] - 0.5,
            ),
            cmap="gray",
            vmin=lo,
            vmax=hi,
        )
        ax.set_xlim(mid[0] - width / 2, mid[0] + width / 2)
        ax.set_ylim(mid[1] + height / 2, mid[1] - height / 2)
        stroke(ax, section(p, s | k, depth), TRUTH, 2.4, 0.9)
        stroke(ax, section(z[key][55:125, 55:125], s | k, depth), PRED, 1.05)
        stroke(ax, section(p, k, depth), KNOWN, 2, 0.8)
    fig.savefig(out, dpi=155, pil_kwargs={"quality": 90, "optimize": True})
    if export:
        for key in ("PF_ct", "Lamina", "P"):
            _write(
                export / (key + ".tifxyz"),
                z[key] * 4 + 1.5,
                {"scale": [0.05, 0.05]},
                None,
            )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--export", type=Path)
    a = ap.parse_args()
    main(a.work, a.out, a.export)
