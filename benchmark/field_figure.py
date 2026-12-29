"""Render matched XY and surface views of both PHerc0814 gaps from the saved editors."""

import argparse
import base64
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import zarr
from fig import section
from surface import texture

GOLD = "#FFE48D"
CYAN = "#4BFFE0"
PINK = "#FF7CAA"


def load(work, size):
    page = (work / f"gap_{size}.html").read_text(encoding="utf8")
    d = json.JSONDecoder().raw_decode(page.split("const data=", 1)[1])[0]

    def mesh(raw):
        return (
            np.frombuffer(base64.b64decode(raw), "<f8").reshape(d["h"], d["w"], 3) - 1.5
        ) / 4

    k = np.frombuffer(base64.b64decode(d["grid"]), "u1").reshape(d["h"], d["w"]) == 1
    new, plate = mesh(d["xyz"]), mesh(d["xy"]["prior"])
    vol = zarr.open_array(str(work / f"gap_{size}.zarr" / "2"), mode="r")
    origin = np.asarray(vol.attrs["origin_xyz"])
    assert (~k).sum() == size and np.array_equal(plate[k], new[k])
    # Draw each method's own three-sample mean slab with shared contrast.
    ct = vol[:]
    surface = [texture(q, ct, origin) for q in (plate, new)]
    x, y, z = d["xy"]["start"]
    z += d["xy"]["frame"]
    w, h, _ = d["xy"]["size"]
    img = ct[
        z - origin[2],
        y - origin[1] : y - origin[1] + h,
        x - origin[0] : x - origin[0] + w,
    ]
    return k, plate, new, surface, x, y, z, w, h, img


def plot(work, output):
    fig = plt.figure(figsize=(13.6, 8.75), facecolor="#F7F7F4")
    dark = "#122935"

    def text(x, y, txt, size=11, bold=False):
        fig.text(
            x / 13.6,
            1 - y / 8.75,
            txt,
            va="center",
            fontsize=size,
            weight="bold" if bold else "normal",
            color=dark,
        )

    def axis(x, y, w, h):
        a = fig.add_axes([x / 13.6, 1 - (y + h) / 8.75, w / 13.6, h / 8.75])
        a.axis("off")
        return a

    text(0.24, 0.30, "PHerc0814   /   Should these two gaps stay open?", 18, True)
    text(
        0.24,
        0.66,
        "Each row shows the same region of the public mesh. Its missing coordinates have no reference trace.",
        11,
    )
    for i, t in enumerate(
        ("Input mesh", "Rim-only fit", "Lamina CT fit", "Same XY slice")
    ):
        text(0.24 + (2.72 * i), 1.08, t, 12, True)
    for j, size in enumerate((1158, 893)):
        k, plate, new, slabs, x, y, z, w, h, img = load(work, size)
        top = 1.29 + j * 3.52
        lo, hi = np.percentile(slabs, [1, 99.6])
        mask = np.repeat(np.repeat(k, 5, axis=0), 5, axis=1)[2:-2, 2:-2]
        for col, slab in enumerate((slabs[1], *slabs)):
            a = axis(0.24 + col * 2.72, top, 2.58, 3.08)
            if col == 0:
                # Conservative cutout. Do not display interpolated input triangles touching a gap.
                from scipy.ndimage import binary_erosion

                visible = binary_erosion(mask, iterations=3, border_value=1)
                slab = np.ma.masked_where(~visible, slab)
            cm = plt.get_cmap("gray").copy()
            cm.set_bad("#122935")
            a.imshow(slab, cmap=cm, vmin=lo, vmax=hi, interpolation="nearest")
            a.contour(mask.astype(float), levels=[0.5], colors=[GOLD], linewidths=0.64)
        hxy = 4.61 * h / w
        a = axis(8.4, top + 0.01, 4.61, hxy)
        low, high = np.percentile(img, [0.5, 99.8])
        a.imshow(img, cmap="gray", vmin=low, vmax=high, interpolation="bilinear")
        for q, domain, color in ((plate, ~k, PINK), (new, ~k, CYAN), (new, k, GOLD)):
            # Reverse columns so the historical section helper cuts along
            # the native OBJ diagonal (row+1, col) to (row, col+1).
            line = section(q[:, ::-1], domain[:, ::-1], z) - [x, y]
            if line.size:
                from matplotlib.collections import LineCollection

                c = LineCollection(
                    line, colors=color, linewidths=1.05, capstyle="round"
                )
                c.set_path_effects(
                    [pe.Stroke(linewidth=2.15, foreground="#0E1927"), pe.Normal()]
                )
                a.add_collection(c)
        a.set_xlim(-0.5, w - 0.5)
        a.set_ylim(h - 0.5, -0.5)
        text(
            0.24,
            top + 3.26,
            f"{size:,} missing vertices   /   L2 z = {z}   /   {z * 4 + 1.5:.1f} in level-zero voxels",
            10,
            True,
        )
    text(
        0.24,
        8.49,
        "Gold   fixed rim          Pink   rim-only interpolation          Green   CT proposal          Inspect adjacent slices before accepting either fit.",
        10,
    )
    fig.savefig(output, dpi=155, pil_kwargs={"quality": 94})
    plt.close(fig)


if __name__ == "__main__":
    ps = argparse.ArgumentParser(description=__doc__)
    ps.add_argument("work", type=Path)
    ps.add_argument("--out", type=Path, default=Path("results/natural.jpg"))
    args = ps.parse_args()
    plot(args.work, args.out)
