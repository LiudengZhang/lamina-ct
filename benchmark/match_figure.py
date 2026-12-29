"""Render the same PHerc0139 layer and XY plane for an input and three surfaces."""

import argparse
import hashlib
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle

from .match_predict import crop, inputs
from .match_score import BUNDLE, load, unpack


def render(index, mesh, cache, path):
    # Reuse the existing triangle cuts and three-depth CT renderer.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from fig import section
    from surface import texture

    name, record = list(load().items())[index]
    case = record["case"]
    with np.load(BUNDLE) as z:
        p, _, k, s, q, expected = unpack(z, index, case)
    ct, origin = crop(*inputs(mesh / name), cache)
    if hashlib.sha256(ct).hexdigest() != expected:
        raise ValueError("Different CT window")
    n = case["case"]["size"]
    margin = 15
    start = (len(s) - n) // 2 - margin
    box = np.s_[start:-start, start:-start]
    surfaces = [q["E"][box], q["Adaptive"][box], p[box]]
    slabs = [texture(surf, ct, origin) for surf in surfaces]
    lo, hi = np.percentile(slabs, [1, 99.35])
    z = int(np.rint(np.median(p[s, 2])))
    plane = ct[z - origin[2]]
    zlo, zhi = np.percentile(plane[plane > 0], [0.5, 99.7])
    target = section(p, s, z)
    center = (np.max(target, (0, 1)) + np.min(target, (0, 1))) / 2
    # All methods see exactly the same XY image and physical aspect ratio.
    ink = "#132c36"
    mute = "#49636b"
    colors = ["#f7c96b", "#ffa66d", "#49f4cc", "#8ad8ff"]
    labels = ["Approved rim", "Rim interpolation", "Lamina · CPU", "Hidden reference"]
    fig = plt.figure(figsize=(13, 5.63), facecolor="#f8f9f7")

    def title(x, y, t, fontsize=11, color=ink, bold=False, align="left"):
        fig.text(
            x,
            y,
            t,
            va="center",
            ha=align,
            fontsize=fontsize,
            weight="bold" if bold else "normal",
            color=color,
        )

    title(
        0.014,
        0.95,
        "PHerc0139    /    Winding "
        + case["surface"][-3:]
        + "    ·    Site "
        + str(case["location"]),
        13,
        bold=True,
    )
    title(
        0.985,
        0.95,
        "3.8 mm opening     /     XY slice " + str(z) + "     /     9.362 µm voxels",
        11,
        mute,
        align="right",
    )
    width = 0.235
    height = width * 13 / 5.63
    hh = 0.205
    delta = np.ptp(target, axis=(0, 1))
    span = max(delta[0] + 78, (delta[1] + 45) * height / hh)
    x0 = origin[0] - 0.5
    x1 = x0 + plane.shape[1]
    # For steep cross-sections, crop all columns to the same central field.
    span = min(span, 2 * min(center[0] - x0, x1 - center[0]))
    for j, label in enumerate(labels):
        x = 0.014 + j * 0.246
        title(x, 0.871, label, 12, ink, True)
        a = fig.add_axes([x, 0.294, width, height])
        a.set_axis_off()
        slab = slabs[max(0, j - 1)]
        a.imshow(slab, cmap="gray", vmin=lo, vmax=hi, interpolation="bilinear")
        a.add_patch(
            Rectangle(
                ((margin - 0.5) * 5,) * 2,
                n * 5,
                n * 5,
                facecolor="#142b33" if j == 0 else "none",
                edgecolor=colors[j],
                linewidth=1.05,
            )
        )
        if j == 0:
            a.text(
                0.5,
                0.5,
                "6,400 vertices hidden",
                ha="center",
                va="center",
                transform=a.transAxes,
                color="white",
                fontsize=11,
            )
        b = fig.add_axes([x, 0.075, width, hh])
        b.set_axis_off()
        b.set_facecolor("#142b33")
        x0, y0 = origin[:2] - 0.5
        b.imshow(
            plane,
            cmap="gray",
            vmin=zlo,
            vmax=zhi,
            extent=[x0, x0 + plane.shape[1], y0 + plane.shape[0], y0],
            interpolation="bilinear",
        )

        def line(seg, col, lw, b=b):
            for color, extra in [("#101c24", 1.1), (col, 0)]:
                b.add_collection(
                    LineCollection(seg, colors=color, linewidths=lw + extra)
                )

        if j > 0:
            line(section(surfaces[j - 1], (k | s)[box], z), colors[j], 1.25)
        line(section(p[box], k[box], z), colors[0], 1.2)
        b.set_xlim(center[0] - span / 2, center[0] + span / 2)
        b.set_ylim(
            center[1] + span * hh / height / 2, center[1] - span * hh / height / 2
        )
    title(
        0.014,
        0.034,
        "Surface texture above     /     Same CT section below. Gold marks the fixed rim.",
        10,
        mute,
    )
    title(
        0.985,
        0.034,
        "Vesuvius Challenge data    ·    CC BY-NC 4.0",
        9,
        mute,
        align="right",
    )
    fig.savefig(path, dpi=160, pil_kwargs={"quality": 92})
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mesh", type=Path)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True)
    for i, label in ((7, "match"), (0, "match_hard")):
        render(i, a.mesh, a.cache, a.out / (label + ".jpg"))


if __name__ == "__main__":
    main()
