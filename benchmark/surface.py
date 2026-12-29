"""Matched CT textures and geometry errors for the four cases in hole_xy.jpg.

After replay_holes.py run "python benchmark/surface.py validation". This
renders a thin CT slab along each fitted surface, without any ink classifier.
"""

from __future__ import annotations

import argparse
import csv
from io import BytesIO
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from harness import _signed_error
from matplotlib.patches import Rectangle
from replay import load
from scipy.ndimage import map_coordinates

SITES = (
    "0841_w00__hole40_02",
    "0841_w00__hole40_00",
    "1667_w030__hole40_08",
    "1667_w030__hole40_11",
)
DARK, MUTED = "#0d2539", "#465d70"
UNCOVERED, FRAME = "#15ebef", "#ffe383"
MAX_ERROR = 6.4


def texture(xyz, ct, origin, factor=5):
    """Bilinearly interpolate XYZ, then sample CT along this surface's normals."""
    xyz = np.asarray(xyz, dtype=float)
    if not np.isfinite(xyz).all() or np.any(xyz < 0):
        raise ValueError("A complete, finite mesh is required for this render")
    grid = np.meshgrid(
        *(np.arange((n - 1) * factor + 1) / factor for n in xyz.shape[:2]),
        indexing="ij",
    )
    local = xyz - origin
    p = np.stack(
        [
            map_coordinates(channel, grid, order=1)
            for channel in np.moveaxis(local, 2, 0)
        ],
        axis=-1,
    )
    dy, dx = np.gradient(p, axis=(0, 1))
    normal = np.cross(dx, dy)
    lengths = np.linalg.norm(normal, axis=2, keepdims=True)
    if np.any(lengths < 1e-12):
        raise ValueError("Degenerate mesh normal")
    normal /= lengths
    slab = np.zeros(p.shape[:2], dtype=float)
    for offset in (-1, 0, 1):
        zyx = np.moveaxis(p + offset * normal, 2, 0)[::-1]
        slab += map_coordinates(ct, zyx, order=1, output=float, cval=np.nan)
    if not np.isfinite(slab).all():
        raise ValueError("CT crop does not contain the full surface slab")
    return slab / 3


def error_map(ref, normals, target, prediction, score, spacing):
    """Show true forward errors. Check coverage and credit against the replay CSV."""
    # These four 70 x 70 grids have complete surfaces and no out-of-range vertices.
    q = np.asarray(prediction, dtype=float)
    lo, hi = ref.min((0, 1)) - 100, ref.max((0, 1)) + 100
    if not np.all((q >= 0) & (q >= lo) & (q <= hi)):
        raise ValueError("Incomplete mesh or out-of-range coordinates")
    err = np.abs(
        _signed_error(
            ref[target].astype(float),
            normals[target].astype(float),
            q,
            np.ones_like(target),
        )
    )
    covered = np.isfinite(err)
    cutoff = spacing / 2
    credit = np.clip((cutoff - err[covered]) / (cutoff - 2), 0, 1).sum() / len(err)
    if round(float(covered.mean()), 4) != float(score["coverage"]) or round(
        float(credit), 4
    ) != float(score["score"]):
        raise ValueError("Geometry disagrees with the recorded coverage or score")
    return err.reshape(40, 40)


def read_site(work, site, scores):
    name = "pherc" + site
    path = work / "cases2" / name / "arrays.npz"
    meta, ct, origin, _, known, target = load(path, work)
    with np.load(path) as a:
        ref, normals = a["P"], a["N"]
    if (
        target.shape != (70, 70)
        or target.sum() != 1600
        or not target[15:55, 15:55].all()
        or not np.array_equal(known, ~target)
    ):
        raise ValueError(
            f"{name}: expected a 40 × 40 hole with 15 known cells on each side"
        )
    images = [texture(ref, ct, origin)]
    errors, points = [], []
    for method, folder in [("PF_ct", "baseline/ct"), ("Lamina", "outputs")]:
        q = np.load(work / folder / (name + ".npy"))
        if not np.array_equal(ref[known], q[known]):
            raise ValueError(f"{name}: approved collar changed")
        score = scores[name, method]
        errors.append(error_map(ref, normals, target, q, score, meta["spacing_vox"]))
        images.append(texture(q, ct, origin))
        points.append(100 * float(score["score"]))
    return site, images, errors, points


def render(rows, out):
    side, gap, left, top = 2.16, 0.075, 1.63, 1.24
    cols = [left + j * (side + gap) + (0.16 if j >= 3 else 0) for j in range(5)]
    width = cols[-1] + side + 0.14
    bottom = top + len(rows) * (side + gap) - gap
    height = bottom + 0.85
    fig = plt.figure(figsize=(width, height), facecolor="white")

    def box(x, y, w, h):
        return [x / width, 1 - (y + h) / height, w / width, h / height]

    def text(x, y, msg, size=10.5, color=DARK, bold=False, align="left"):
        fig.text(
            x / width,
            1 - y / height,
            msg,
            ha=align,
            va="center",
            fontsize=size,
            color=color,
            weight="bold" if bold else "normal",
        )

    text(0.14, 0.26, "CT texture along the surface", 16, bold=True)
    text(
        0.14,
        0.61,
        "Each outline marks the hidden 40 × 40 square in a 70 × 70 mesh.",
        11,
        MUTED,
    )
    text(cols[3], 0.26, "Absolute normal error", 16, bold=True)
    text(cols[3], 0.61, "Hidden square only, in level-2 voxels", 11, MUTED)
    titles = [
        "Published mesh",
        "Papyrus Fill (CT)",
        "Lamina",
        "Papyrus Fill (CT)",
        "Lamina",
    ]
    for x, title in zip(cols, titles):
        text(x + side / 2, 1, title, 11.5, bold=True, align="center")
    text(0.14, 1, "Score / 100", 10.5, MUTED)
    cmap = plt.get_cmap("magma").copy()
    cmap.set_bad(UNCOVERED)
    for i, (site, images, errors, points) in enumerate(rows):
        y = top + i * (side + gap)
        text(0.14, y + 0.37, "PHerc. " + site[:4], 11.6, bold=True)
        text(0.14, y + 0.64, "Site " + site[-2:], 10.8, MUTED)
        for j, method in enumerate(["PF", "Lamina"]):
            text(0.14, y + 1.03 + 0.25 * j, method, 10)
            text(
                left - 0.14, y + 1.03 + 0.25 * j, f"{points[j]:.2f}", 10, align="right"
            )
        delta = points[1] - points[0]
        text(
            0.14,
            y + 1.71,
            f"{delta:+.2f} pts".replace("-", "−"),
            11.4,
            "#006a55" if delta >= 0 else "#ab3f19",
            bold=True,
        )
        low, high = np.percentile(images, [1, 99])
        for j, image in enumerate(images + errors):
            ax = fig.add_axes(box(cols[j], y, side, side))
            ax.set_axis_off()
            if j < 3:
                ax.imshow(
                    image,
                    cmap="gray",
                    interpolation="bilinear",
                    vmin=low,
                    vmax=high,
                    extent=(-0.1, 69.1, 69.1, -0.1),
                )
                ax.add_patch(
                    Rectangle((14.5, 14.5), 40, 40, fill=False, ec=FRAME, lw=1.1)
                )
            else:
                ax.imshow(
                    image, cmap=cmap, interpolation="nearest", vmin=0, vmax=MAX_ERROR
                )

    text(
        0.14,
        bottom + 0.27,
        "Each row uses one grayscale range for all three surfaces.",
        10.2,
        MUTED,
    )
    text(
        0.14,
        bottom + 0.55,
        "CT intensity is averaged at −1, 0 and +1 voxel along each local normal.",
        10.2,
        MUTED,
    )
    ramp_width = 2.55
    key = fig.add_axes(box(cols[3], bottom + 0.17, ramp_width, 0.15))
    key.set_axis_off()
    key.imshow(np.linspace(0, 1, 256)[None, :], aspect="auto", cmap=cmap)
    for tick in [0, 2, 4, MAX_ERROR]:
        text(
            cols[3] + ramp_width * tick / MAX_ERROR,
            bottom + 0.52,
            "≥6.4" if tick == MAX_ERROR else str(tick),
            10,
            MUTED,
            align="center",
        )
    missing = fig.add_axes(box(cols[3] + 2.94, bottom + 0.19, 0.18, 0.18))
    missing.set_xticks([])
    missing.set_yticks([])
    missing.set_facecolor(UNCOVERED)
    for spine in missing.spines.values():
        spine.set_visible(False)
    text(cols[3] + 3.20, bottom + 0.28, "Uncovered", 10.5)
    out.parent.mkdir(exist_ok=True, parents=True)
    for dpi in (154, 140, 128, 118, 108, 96):
        stream = BytesIO()
        fig.savefig(
            stream,
            format="jpg",
            dpi=dpi,
            pil_kwargs={"quality": 86, "optimize": True, "subsampling": 0},
        )
        if stream.tell() < 480_000:
            out.write_bytes(stream.getvalue())
            break
    else:
        raise ValueError("JPEG too large")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--csv", type=Path, help="Defaults to WORK/holes.csv")
    parser.add_argument("--out", type=Path, default=Path("results/surface.jpg"))
    args = parser.parse_args()
    with (args.csv or args.work / "holes.csv").open(newline="") as fp:
        scores = {(r["case"], r["method"]): r for r in csv.DictReader(fp)}
    render([read_site(args.work, site, scores) for site in SITES], args.out)


if __name__ == "__main__":
    main()
