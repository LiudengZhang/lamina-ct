"""Show two candidate paths beyond the published PHerc0814 mesh.

Run after benchmark.edge_natural. No vertex is hidden for this example.
Neither the CT textures nor the drawn intersections are a reference.
"""

import argparse
import hashlib
import sys
from pathlib import Path

import matplotlib
import numpy as np
from scipy.ndimage import map_coordinates

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

from benchmark import edge_figure as style
from benchmark.build_holdouts import thin_plate_fill
from benchmark.edge_fit import EdgeVolume
from benchmark.edge_natural import AT
from lamina import cli, extend

DISPLAY_HASH = "4eb6238e6f887a3d581a5851af1b04a414be70cd468dadddd13c58d7a4c8b690"
STRIP = "4bfd4d4c40da97daf48fd0eb5c7215c83b595f654ec8ad79f0c102ee8e97defa"
TARGET = "210e94c8cfb586640dc33033de33cd41504c3e73462a6b375c83ee6869ff449b"


def surfaces(source, proposal):
    p, q = (cli._sheet(path)[0] for path in (source, proposal))
    k, s = extend.select(p, None, AT, "up", 40, 40, follow=True)
    np.testing.assert_array_equal(p[~s], q[~s])
    for points, expected in [(p[k], STRIP), (q[s], TARGET)]:
        if hashlib.sha256(points.astype("<f4").tobytes()).hexdigest() != expected:
            raise ValueError("Use the matching PHerc0814 mesh and edge_natural output")
    y, x = np.where(k | s)
    crop = np.s_[y.min() : y.max() + 1, x.min() : x.max() + 1]
    k, s = k[crop], s[crop]
    if not (k | s).all() or k.sum() != 1650 or s.sum() != 1550:
        raise ValueError("Unexpected edge masks")
    seed = np.where(k[..., None], (p[crop].astype(float) - 1.5) / 4, 0)
    plate = thin_plate_fill(seed.copy(), k, s)
    fit = (q[crop].astype(float) - 1.5) / 4
    np.testing.assert_array_equal(plate[k], fit[k])
    return (seed, plate, fit), k, s


def display_data(meshes, k, s, volume):
    # Orient the grid so that movement up through the native mesh goes
    # toward the right on the page. The gold contour follows the actual mask.
    plate, fit = meshes[1:]
    images = [style.slab(np.rot90(surface, -1), volume) for surface in (plate, fit)]
    lo, hi = np.percentile(images, [1, 99.35])
    h, w = images[0].shape
    mask = map_coordinates(
        np.rot90(k, -1).astype(float), np.mgrid[:h, :w] / style.FACTOR, order=1
    )
    # Show only samples with a fully known interpolation stencil on the input.
    # Edge normals use the thin plate continuation derived from that strip.
    images.insert(0, np.ma.masked_where(mask < 1 - 1e-8, images[0]))

    # A transverse section through the middle of the proposed extension
    # cannot intersect the original strip. Include a second slice at the join.
    join = int(np.rint(np.median(fit[..., 2])))
    outer = int(np.rint(np.median(fit[s, 2])))
    if not (join == 2385 and outer == 2283):
        raise ValueError("Unexpected CT planes")
    panels = []
    for z, top, bottom in [(join, 4028, 4140), (outer, 4020, 4188)]:
        left, right = 2710, 3030
        ct, origin = style.read(
            volume, np.array([[left, top, z], [right - 1, bottom - 1, z]])
        )
        x0, y0, z0 = origin
        plane = ct[z - z0, top - y0 : bottom - y0, left - x0 : right - x0]
        panels.append((z, plane, np.array([left, right, top, bottom]) - 0.5))
    return images, mask, (lo, hi), panels


def render(source, proposal, cache, out):
    # Reuse the same three-depth sampling and exact triangle cuts as edge_figure.
    sys.path.insert(0, str(Path(style.__file__).resolve().parent))
    from fig import section

    meshes, k, s = surfaces(source, proposal)
    volume = EdgeVolume(cache, native_0814=True)
    images, mask, (lo, hi), panels = display_data(meshes, k, s, volume)
    if volume.digest.hexdigest() != DISPLAY_HASH:
        raise ValueError("Unexpected PHerc0814 CT display blocks")
    print("Display CT", len(volume.seen), "blocks", volume.digest.hexdigest())
    black, white = np.percentile(
        np.concatenate([a[a > 0] for _, a, _ in panels]), [0.5, 99.7]
    )
    width, height = 14.2, 9.5
    fig = plt.figure(figsize=(width, height), facecolor="#f7f9f8")

    def label(x, y, text, size=11, color=style.TEXT, bold=False, align="left"):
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

    label(0.017, 0.959, "PHerc0814   /   An open mesh boundary", 17, bold=True)
    label(
        0.983,
        0.959,
        "Segment 46527    /    Level 2    ·    9.596 µm voxels",
        12,
        style.MUTED,
        align="right",
    )
    label(0.017, 0.910, "No reference surface", 12, "#893717", True)
    label(
        0.202,
        0.910,
        "The sheet may be torn. Inspect both proposals before accepting any extension.",
        12,
        style.MUTED,
    )
    label(
        0.017,
        0.567,
        "XY at z = 2385    /    Where the extension meets the strip",
        11.5,
        bold=True,
    )
    label(
        0.983,
        0.567,
        "Gold follows the original edge and marks the fixed section.",
        11,
        style.MUTED,
        align="right",
    )
    label(
        0.017,
        0.345,
        "XY at z = 2283    /    Inside the proposed extension",
        11.5,
        bold=True,
    )
    label(
        0.983,
        0.345,
        "The original strip does not intersect this plane.",
        11,
        style.MUTED,
        align="right",
    )
    label(
        0.017,
        0.035,
        "Top row shows CT texture along each surface. Both XY sections are rotated 180°.",
        10.5,
        style.MUTED,
    )
    label(
        0.983,
        0.035,
        "Vesuvius Challenge  ·  CC BY-NC 4.0",
        10.5,
        style.MUTED,
        align="right",
    )
    tile = 0.313
    cmap = plt.colormaps["gray"].with_extremes(bad=style.DARK)

    def axes(x, ytop, array):
        v = tile * width / height * array.shape[0] / array.shape[1]
        a = fig.add_axes([x, ytop - v, tile, v])
        a.set_axis_off()
        return a

    titles = [
        "Original strip   ·   1,650 fixed",
        "Thin-plate extrapolation",
        "Lamina   ·   1,550 proposed",
    ]
    for j, (title, surface, image) in enumerate(
        zip(titles, meshes, images, strict=True)
    ):
        x = 0.017 + j * (0.966 - tile) / 2
        label(x, 0.856, title, 13, bold=True)
        a = axes(x, 0.831, image)
        a.imshow(image, cmap=cmap, vmin=lo, vmax=hi, interpolation="bilinear")
        for tone, lw in [(style.DARK, 3.1), (style.GOLD, 1.5)]:
            a.contour(mask, levels=[0.5], colors=[tone], linewidths=lw)
        if j == 0:
            a.text(
                0.765,
                0.5,
                "1,550 untraced\nvertices",
                ha="center",
                va="center",
                transform=a.transAxes,
                size=13,
                color="white",
                linespacing=1.4,
            )
        for (z, plane, bounds), ytop in zip(panels, [0.543, 0.321], strict=True):
            b = axes(x, ytop, plane)
            left, right, top, bottom = bounds
            b.imshow(
                plane,
                cmap="gray",
                vmin=black,
                vmax=white,
                extent=[left, right, bottom, top],
                interpolation="bilinear",
            )
            # Preserve native triangle diagonals. Rotate only the XY axes.
            paths = [(section(meshes[0], k, z), style.GOLD)]
            if j:
                paths.insert(0, (section(surface, k | s, z), style.COLORS[j]))
            for seg, color in paths:
                if (seg < [left, top]).any() or (seg > [right, bottom]).any():
                    raise ValueError("Display would clip a surface intersection")
                for tone, lw in [(style.DARK, 3.1), (color, 1.6)]:
                    b.add_collection(
                        LineCollection(
                            seg, colors=tone, linewidths=lw, capstyle="round"
                        )
                    )
            b.set_xlim(right, left)
            b.set_ylim(top, bottom)
    fig.savefig(out, dpi=150, pil_kwargs={"quality": 93})
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--source",
        type=Path,
        required=True,
        help="Original pherc0814_46527 tifxyz directory",
    )
    ap.add_argument(
        "--proposal",
        type=Path,
        required=True,
        help="Output directory from benchmark.edge_natural",
    )
    ap.add_argument(
        "--cache",
        type=Path,
        required=True,
        help="Level 2 Zarr cache. Fetch missing CT chunks.",
    )
    ap.add_argument("--out", type=Path, required=True, help="New JPEG file")
    args = ap.parse_args()
    if args.out.exists():
        ap.error("Choose a new output file")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    render(args.source, args.proposal, args.cache, args.out)


if __name__ == "__main__":
    main()
