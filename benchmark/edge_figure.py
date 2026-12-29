"""Draw two PHerc0139 side extensions, including the largest Lamina loss.

The reference selects a common display plane after inference. All four
columns use the same contrast, orientation, coordinates and physical scale.
"""

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib
import numpy as np
from scipy.ndimage import map_coordinates

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle

from benchmark.edge_fit import EdgeVolume
from benchmark.edge_score import BUNDLE, load, unpack
from benchmark.harness import evaluate
from benchmark.match_cases import check_control

# Rigid clockwise rotations put the approved strip on the left.
# Bounds are pixel coordinates in the rotated full-resolution XY plane.
CASES = {
    "w059": ("0139_w059__04_extend_side_k64_s80__L2", 45, (-42, 742, 3521, 3745)),
    "w058": (
        "0139_w058__04_extend_side_k40_s40__L2",
        135,
        (-4415, -3967, -1825, -1697),
    ),
}
# Hash of ordered rendering boxes and their uncompressed voxel data.
# The solver reads different boxes and has its own independent digest.
DISPLAY_HASH = {
    "w059": "a45bac48dccccf313bd1bf9bec583864d508890b023d35d1d6292a1789b63031",
    "w058": "bde5e7f396105b5fb9e2169360c2fbfa275a4cee3f4345051142fc3c946d5361",
}
FACTOR = 5
DARK = "#102834"
TEXT = "#193541"
MUTED = "#445e69"
GOLD = "#ffda77"
COLORS = [GOLD, "#ff9567", "#42f7cb", "#82d5ff"]


def read(volume, points):
    """Read a padded XYZ box. EdgeVolume verifies the needed Zarr chunks."""
    lo = np.floor(points.min(0)).astype(int) - 3
    hi = np.ceil(points.max(0)).astype(int) + 4
    if (lo < 0).any() or (hi > volume.shape[::-1]).any():
        raise ValueError("CT box is out of bounds")
    return volume[tuple(map(slice, lo[::-1], hi[::-1]))], lo


def slab(mesh, volume):
    from surface import texture

    # Overlap adjacent tiles by one mesh column on each side. Discard the
    # padding after evaluating normals to keep the same central differences.
    factor = FACTOR
    pieces = []
    for i in range(0, mesh.shape[1], 48):
        j = min(i + 48, mesh.shape[1])
        start = max(i - 1, 0)
        tile = mesh[:, start : j + 1]
        ct, origin = read(volume, tile.reshape(-1, 3))
        image = texture(tile, ct, origin, factor)
        pieces.append(image[:, (i - start) * factor : (j - start) * factor])
    out = np.hstack(pieces)
    assert out.shape == tuple((size - 1) * factor + 1 for size in mesh.shape[:2])
    return out


def xy_plane(volume, z, rotation, bounds):
    left, right, top, bottom = bounds
    v, u = np.mgrid[top:bottom, left:right]
    xy = np.stack([u, v], axis=-1) @ rotation.T
    image = np.empty_like(u, dtype=float)
    half = (right - left) // 2
    for cols in (slice(0, half), slice(half, None)):
        patch = xy[:, cols]
        points = np.column_stack((patch.reshape(-1, 2), np.full(patch.size // 2, z)))
        ct, lo = read(volume, points)
        image[:, cols] = map_coordinates(
            ct[z - lo[2]],
            np.moveaxis(patch - lo[:2], 2, 0)[::-1],
            order=1,
            output=float,
            cval=np.nan,
        )
    if not np.isfinite(image).all():
        raise ValueError("CT does not cover the requested plane")
    return image


def render(cache, out, key):
    # Existing plotting helpers import their neighboring scripts by name.
    sys.path.insert(0, str(BUNDLE.parents[1] / "benchmark"))
    from fig import section

    name, angle, bounds = CASES[key]
    cosine, sine = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
    rotation = np.array([[cosine, sine], [-sine, cosine]])
    left, right, top, bottom = np.array(bounds) - 0.5
    row = load()[name]
    case = row["case"]
    with np.load(BUNDLE) as data:
        p, n, k, s, q = unpack(data, case)
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        (directory / "case.json").write_text(json.dumps(case))
        np.savez(directory / "arrays.npz", P=p, N=n, K=k, S=s)
        control = evaluate(directory, q["E"])
        check_control(control, row["E"])
        counts = [control["wrong_sheet"], evaluate(directory, q["V1"])["wrong_sheet"]]
    y, x = np.where(k | s)
    box = np.s_[y.min() : y.max() + 1, x.min() : x.max() + 1]
    surfaces = [q["E"][box], q["V1"][box], p[box]]
    volume = EdgeVolume(cache)
    z = int(np.rint(np.median(p[s, 2])))
    planes = [slab(mesh, volume) for mesh in surfaces]
    lo, hi = np.percentile(planes, [1, 99.35])
    # Compute the first column separately. Its normals at the boundary
    # should depend only on the approved strip, even in this illustration.
    size, known = case["case"]["size"], case["case"]["known"]
    h, w = planes[0].shape
    strip = slab(p[k].reshape(size, known, 3), volume)
    planes.insert(0, np.pad(strip, ((0, 0), (0, size * FACTOR)), mode="edge"))
    xy = xy_plane(volume, z, rotation, bounds)
    if volume.digest.hexdigest() != DISPLAY_HASH[key]:
        raise ValueError("Unexpected CT data in the display crops")
    black, white = np.percentile(xy[xy > 0], [0.5, 99.7])
    print(name, "XY", z, "chunks", len(volume.seen), "CT", volume.digest.hexdigest())
    print("Severe or missing fractions", counts)

    width, height = 14.8, 5.55
    fig = plt.figure(figsize=(width, height), facecolor="#f7f9f8")

    def label(x, y, text, size=11, color=TEXT, bold=False, align="left"):
        fig.text(
            x,
            y,
            text,
            ha=align,
            va="center",
            size=size,
            color=color,
            weight="bold" if bold else "normal",
        )

    mm = np.sqrt(case["target_mm2"])
    label(0.017, 0.931, "PHerc0139   /   One-sided extension", 17, bold=True)
    label(
        0.983,
        0.931,
        f"Winding {key[1:]}    ·    Site 2    /    {mm:.1f} mm target    /    9.362 µm voxels",
        12,
        MUTED,
        align="right",
    )
    labels = [
        "Approved strip",
        "Thin-plate extrapolation",
        "Lamina V1",
        "Hidden reference",
    ]
    notes = [
        f"{known} columns supplied",
        *[f"{v:.2%} severe or missing" for v in counts],
        f"{size} × {size} vertices withheld",
    ]
    tile = 0.233
    top_h = tile * width / height * h / w
    lower_h = tile * width / height * xy.shape[0] / xy.shape[1]
    seam = (known - 0.5) * FACTOR
    fixed = section(p, k, z) @ rotation
    for i, (name, note) in enumerate(zip(labels, notes, strict=True)):
        x = 0.017 + i * (0.966 - tile) / 3
        label(x, 0.815, name, 13, bold=True)
        label(x, 0.753, note, 11, MUTED)
        ax = fig.add_axes([x, 0.715 - top_h, tile, top_h])
        ax.set_axis_off()
        ax.imshow(
            planes[i],
            cmap="gray",
            vmin=lo,
            vmax=hi,
            interpolation="bilinear",
        )
        if i == 0:
            ax.add_patch(
                Rectangle((seam, -0.5), w - seam, h, facecolor=DARK, edgecolor="none")
            )
            ax.text(
                (w + seam) / 2,
                h / 2,
                f"Target\n{size * size:,} vertices",
                color="white",
                ha="center",
                va="center",
                size=11,
                linespacing=1.35,
            )
        for color, lw in [(DARK, 3), (GOLD, 1.2)]:
            ax.axvline(seam, color=color, lw=lw)

        cut = fig.add_axes([x, 0.126, tile, lower_h])
        cut.set_axis_off()
        cut.imshow(
            xy,
            cmap="gray",
            vmin=black,
            vmax=white,
            extent=(left, right, bottom, top),
            interpolation="bilinear",
        )

        def curve(seg, color, axis=cut):
            if (
                not len(seg)
                or (seg < [left, top]).any()
                or (seg > [right, bottom]).any()
            ):
                raise ValueError("Image would clip a surface intersection")
            for tone, lw in [(DARK, 2.9), (color, 1.5)]:
                axis.add_collection(
                    LineCollection(seg, colors=tone, linewidths=lw, capstyle="round")
                )

        if i:
            curve(section(surfaces[i - 1], (k | s)[box], z) @ rotation, COLORS[i])
        curve(fixed, GOLD)
        cut.set_xlim(left, right)
        cut.set_ylim(bottom, top)
    label(
        0.017,
        0.337,
        f"Same CT slice below    /    XY at z = {z}    ·    Rotated {angle}°",
        10.5,
        MUTED,
    )
    label(
        0.983,
        0.337,
        "Gold marks the approved strip and its boundary.",
        10.5,
        MUTED,
        align="right",
    )
    label(
        0.017,
        0.061,
        "Surface texture above averages three CT samples along the normal. Error rates cover the full target.",
        10.2,
        MUTED,
    )
    label(
        0.983, 0.061, "Vesuvius Challenge  ·  CC BY-NC 4.0", 9.5, MUTED, align="right"
    )
    fig.savefig(out, dpi=160, pil_kwargs={"quality": 93})
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--cache",
        type=Path,
        required=True,
        help="Public Zarr cache. Fetch missing CT chunks.",
    )
    ap.add_argument("--out", type=Path, required=True, help="New JPEG file")
    ap.add_argument("--case", choices=CASES, default="w059")
    args = ap.parse_args()
    if args.out.exists():
        ap.error("Choose a new output file")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    render(args.cache, args.out, args.case)


if __name__ == "__main__":
    main()
