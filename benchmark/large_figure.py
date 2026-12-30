"""Read the same held-out normal section through three predictions."""

import argparse
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from lamina.halfstep import midpoint
from lamina.tiles import profiles

from .edge_fit import EdgeVolume
from .harness import _signed_error
from .large_replay import BUNDLE, panels

CASES = {
    "w030": (
        "pherc1667_w030__large_1",
        "95ceec0ff92b7a7d3034ba9a00c494f271c9a8c497bd7e465777fc372f924ee3",
    ),
    "w058": (
        "0139_w058__01_fill_ring_k64_s160__L1",
        "5d3c0e185067d80e75961ffe4d9a5ff770944103222dba0507ab8e10d3303351",
    ),
    "w059": (
        "0139_w059__02_fill_ring_k20_s160__L2",
        "bf09a73c378f51451c8b159a48d56f8cf0eb3569499781ec92737ae54c2d80ed",
    ),
}
INK, TEAL, ORANGE, GREY = "#132f3e", "#017463", "#e76c38", "#506474"


def render(mesh, cache, out, winding):
    name, digest = CASES[winding]
    if winding == "w030":
        from .large_other import panels as other_panels

        source, bundle = other_panels, BUNDLE.with_name("large_other.npz")
        scroll, site = "PHerc1667", 1
    else:
        source, bundle = panels, BUNDLE
        scroll, site = "PHerc0139", None
    key, row, p, n, k, s, *_ = next(source(mesh, name))
    with np.load(bundle) as z:
        a, b = z[key + "_V1"], z[key + "_Polish"]
    errors = []
    for fit in (a, b, midpoint(a, b)):
        q = np.where(k[..., None], p, -1.0).astype(float)
        q[s] = fit
        errors.append(
            _signed_error(p[s].astype(float), n[s].astype(float), q, k | s).reshape(
                160, 160
            )
        )
    cutoff = row["case"]["spacing_vox"] / 2
    status = np.array(
        [np.where(np.isfinite(e), (np.abs(e) >= cutoff).astype(int), 2) for e in errors]
    )
    # Chosen after scoring to expose the remaining errors. This is display only.
    r = int((status[-1] > 0).sum(axis=1).argmax())
    points = p[s].reshape(160, 160, 3)[r].astype(float)
    normals = n[s].reshape(160, 160, 3)[r].astype(float)
    x = np.arange(0, 159.01, 0.2)

    def interpolate(a):
        return np.array([np.interp(x, np.arange(160), col) for col in a.T]).T

    z = np.arange(-24, 25)
    volume = EdgeVolume(cache, key=row["case"].get("ct"))
    rays = profiles(volume, np.zeros(3), interpolate(points), interpolate(normals), z)
    if volume.digest.hexdigest() != digest:
        raise ValueError("Different CT section")
    print(name, "row", r, "display", volume.digest.hexdigest())
    site = row["case"].get("location", site)
    limits = np.percentile(rays, [1, 99.9])
    fig = plt.figure(figsize=(12, 7.75), facecolor="#f8faf9")
    fig.text(
        0.047,
        0.928,
        "Where the repair leaves the sheet",
        fontsize=21,
        weight="bold",
        color=INK,
    )
    fig.text(
        0.047,
        0.878,
        f"{scroll}   /   {winding}   /   site {site}     ·     25,600 hidden vertices     ·     row {r} has the most remaining errors",
        fontsize=12,
        color=GREY,
    )
    cm = ListedColormap(["#dceae6", ORANGE, INK])
    for i, (name, err, mask) in enumerate(
        zip(
            ("Phase only", "Full refinement", "Half step   /   --large"),
            errors,
            status,
            strict=True,
        )
    ):
        l = 0.048 + i * 0.315
        fig.text(
            l, 0.806, name, color=TEAL if i == 2 else INK, fontsize=13, weight="bold"
        )
        fig.text(
            l + 0.273,
            0.806,
            f"{(mask > 0).mean():.2%}",
            ha="right",
            color=INK,
            fontsize=13,
        )
        ax = fig.add_axes([l, 0.355, 0.273, 0.423])
        ax.imshow(mask, cmap=cm, vmin=0, vmax=2, interpolation="nearest", aspect="auto")
        ax.axhline(r, c=INK, lw=1.1, ls=(0, (4, 3)))
        ax.set_axis_off()
        ax = fig.add_axes([l, 0.157, 0.273, 0.172])
        ax.imshow(
            rays.T,
            cmap="gray",
            aspect="auto",
            extent=(-0.1, 159.1, 24.5, -24.5),
            vmin=limits[0],
            vmax=limits[1],
        )
        ax.axhline(0, c="#ffda77", lw=1, ls=(0, (4, 2)))
        ax.plot(err[r], c="#41ffdb", lw=1.6)
        ax.set(xlim=(-0.1, 159.1), ylim=(24.5, -24.5))
        ax.set_axis_off()
    fig.legend(
        handles=[
            Patch(color=ORANGE, label="Large error"),
            Patch(color=INK, label="Missing"),
            Patch(color="#ffda77", label="Reference"),
            Patch(color="#41ffdb", label="Fit"),
        ],
        loc="lower left",
        bbox_to_anchor=(0.039, 0.081),
        frameon=False,
        ncol=4,
        fontsize=10.5,
        labelcolor=INK,
    )
    fig.text(
        0.047,
        0.043,
        "Top   Share of large or missing vertices.      Below   Same CT section along reference normals (±24 voxels). Depth exaggerated.",
        color=GREY,
        fontsize=10.5,
    )
    fig.savefig(out, dpi=155)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mesh", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--winding", choices=list(CASES), default="w058")
    args = ap.parse_args()
    render(args.mesh, args.cache, args.out, args.winding)


if __name__ == "__main__":
    main()
