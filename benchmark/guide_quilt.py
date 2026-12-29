"""Render the reused PHerc1667 field after quilt.py and guided_test.py.

python benchmark/guide_quilt.py quilt results/guide_quilt.jpg --export quilt/review_l0
"""

import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
from fig import DARK, KNOWN, MUTED, PRED, TRUTH, section, stroke
from guide_fig import contrast, read
from guided_test import load_case
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
from surface import texture

from lamina.cli import _write

METHODS = ("PF_CT", "Adaptive", "Guide5")


def assemble(work, scores):
    with scores.open() as stream:
        report = {(r["case"], r["method"]): r for r in csv.DictReader(stream)}
    with np.load(work / "input.npz") as z:
        fixed = z["K"]
        meshes = np.repeat(z["P"][None], 4, axis=0)
    images = np.empty((4, 896, 896), "f4")
    results = []
    for i in range(9):
        name = f"pherc1667_w030__quilt_{i:02d}"
        f = work / "cases2" / name / "arrays.npz"
        _, info, k, s, patches, values = read(work, f, METHODS)
        r, c = np.array(divmod(i, 3)) * 55
        window = np.s_[r : r + 70, c : c + 70]
        np.testing.assert_array_equal(fixed[window], k)
        np.testing.assert_array_equal(meshes[0][window], patches[0])
        for key in METHODS:
            row = report[name, key]
            if values[key] != float(row["score"]) or row["scored"] != "1595":
                raise ValueError(f"Score mismatch for {name}/{key}")
        if report[name, "Guide5"]["accepted"] != "5" or None in info["depths"]:
            raise ValueError("Expected five simulated depths per tile")
        results.append(list(values.values()))
        ct, o = load_case(f, work)
        if hashlib.sha256(ct).hexdigest() != info["ct_hash"]:
            raise ValueError(f"Unexpected CT crop for {name}")
        for image, mesh, patch in zip(images, meshes, patches):
            mesh[window][s] = patch[s]
            image[5 * r : 5 * r + 346, 5 * c : 5 * c + 346] = texture(patch, ct, o)
        if i == 4:
            depth = int(np.rint(np.median(patches[0][s, 2])))
            lines = [section(q, k | s, depth) for q in patches]
            xy = ct[depth - o[2]].copy(), o, depth, lines, section(patches[0], k, depth)
    return meshes, images, np.mean(results, axis=0), xy


def main(args):
    meshes, images, scores, (xy, o, depth, lines, rim) = assemble(
        args.work, args.scores
    )
    fig = plt.figure(figsize=(16, 9))

    def label(x, y, msg, size=11, bold=False, align="left"):
        fig.text(
            x,
            y,
            msg,
            fontsize=size,
            va="center",
            ha=align,
            color=DARK if bold else MUTED,
            weight="bold" if bold else "normal",
        )

    label(
        0.012,
        0.963,
        "Nine local repairs with simulated depth checks on PHerc1667",
        18,
        True,
    )
    label(
        0.012,
        0.922,
        "One continuous 8.64 mm field   /   reused w030 development tiles   /   fixed bands 15 vertices wide separate the gaps",
    )
    titles = ["Published trace"] + [
        f"{m}     {v:.2f}"
        for m, v in zip(("Papyrus Fill CT", "Adaptive", "Guide5"), scores)
    ]
    low, high = contrast(images[0])
    a, b = contrast(xy)
    extent = (
        o[0] - 0.5,
        o[0] + xy.shape[1] - 0.5,
        o[1] + xy.shape[0] - 0.5,
        o[1] - 0.5,
    )
    mid = (lines[0].min((0, 1)) + lines[0].max((0, 1))) / 2
    for j, title in enumerate(titles):
        x = 0.012 + 0.246 * j
        label(x + 0.119, 0.876, title, 13, True, "center")
        ax = fig.add_axes([x, 0.422, 0.238, 0.238 * 16 / 9])
        ax.set_axis_off()
        ax.imshow(images[j], cmap="gray", vmin=low, vmax=high, interpolation="lanczos")
        if j == 0:
            for r, c in np.ndindex(3, 3):
                ax.add_patch(
                    Rectangle(
                        (72.5 + 275 * c, 72.5 + 275 * r),
                        200,
                        200,
                        fill=False,
                        ec=KNOWN,
                        lw=0.85,
                    )
                )
        ax = fig.add_axes([x, 0.079, 0.238, 0.238 * 16 / 9 * 0.70])
        ax.set_axis_off()
        ax.imshow(
            xy, cmap="gray", extent=extent, vmin=a, vmax=b, interpolation="bilinear"
        )
        ax.set_xlim(mid[0] - 130, mid[0] + 130)
        ax.set_ylim(mid[1] + 91, mid[1] - 91)
        stroke(ax, lines[0], TRUTH, 2.3, 0.9)
        if j:
            stroke(ax, lines[j], PRED, 1.1)
        stroke(ax, rim, KNOWN, 2, 0.8)
    label(
        0.012,
        0.397,
        f"Centre tile   /   matched XY section at L2 z = {depth}",
        11,
        True,
    )
    for x, color, key in (
        (0.508, KNOWN, "Fixed band"),
        (0.661, TRUTH, "Published trace"),
        (0.844, PRED, "Proposal"),
    ):
        fig.add_artist(
            Rectangle(
                (x, 0.393),
                0.023,
                0.009,
                transform=fig.transFigure,
                fc=color,
                ec=DARK,
                lw=0.85,
            )
        )
        label(x + 0.029, 0.397, key, 10, True)
    label(
        0.012,
        0.041,
        "Gold boxes show nine related gaps. Only Guide5 received five simulated depths per gap. Mean scores exclude all 45 checks.",
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        args.out,
        dpi=128,
        pil_kwargs={"quality": 87, "subsampling": 0, "optimize": True},
    )
    plt.close(fig)
    if args.export:
        args.export.mkdir(parents=True, exist_ok=False)
        for name, mesh in zip(("Published", *METHODS), meshes):
            _write(
                args.export / (name + ".tifxyz"),
                4 * mesh + 1.5,
                {"scale": [0.05, 0.05]},
                None,
            )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--scores", type=Path, default=Path("results/dev9.csv"))
    ap.add_argument("--export", type=Path)
    main(ap.parse_args())
