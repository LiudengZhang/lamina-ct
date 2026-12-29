"""Plot exact mesh intersections on median-z CT sections after benchmark replay.

Run from the repository root with "python benchmark/fig.py WORK results/xy.jpg".
Pass --all to also save all section pairs in groups of up to four.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as effects
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from replay import files, load


def section(p, domain, z):
    """Intersect each valid quad's two triangles (00-11 diagonal) with z."""
    valid = domain & np.isfinite(p).all(-1) & (p >= 0).all(-1)
    quad = valid[:-1, :-1] & valid[:-1, 1:] & valid[1:, 1:] & valid[1:, :-1]
    y, x = np.where(quad)
    a, b, c, d = p[y, x], p[y + 1, x], p[y + 1, x + 1], p[y, x + 1]
    triangles = np.stack((a, b, c, a, c, d), axis=1).reshape(-1, 3, 3)
    first = triangles.astype(float)
    second = np.roll(first, -1, axis=1)
    cross = (first[..., 2] < z) != (second[..., 2] < z)
    a, b = first[cross], second[cross]
    t = (z - a[:, 2]) / (b[:, 2] - a[:, 2])
    xy = a[:, :2] + t[:, None] * (b[:, :2] - a[:, :2])
    return xy.reshape(-1, 2, 2)


DARK = "#0d2539"
MUTED = "#465d70"
KNOWN = "#ffe383"
TRUTH = "#4ff5ec"
PRED = "#ff5188"
HEADER = 1.25
FOOTER = 0.95
PAD = 0.12
LEFT = 1.75
WIDTH = 4.85
GAP = 0.09
TOTAL = LEFT + WIDTH * 2 + GAP + PAD


def prep(work, f, scores):
    """Only the reference determines the plane and window. Both columns share them."""
    meta, ct, origin, _, k, s = load(f, work)
    with np.load(f) as data:
        ref = data["P"]
    name = meta["name"]
    depth = int(np.rint(np.median(ref[s, 2])))
    z = depth - origin[2]
    if not 0 <= z < len(ct):
        raise ValueError(f"{name}: section outside CT crop")
    ref_seg = section(ref, s, depth)
    if not len(ref_seg):
        raise ValueError(f"{name}: median depth misses target")
    lo, hi = ref_seg.min((0, 1)), ref_seg.max((0, 1))
    center = (lo + hi) / 2
    # Include CT context around the target, keeping all image pixels square.
    w, h = np.maximum(hi - lo + 64.0, (252, 142))
    box_w, box_h = np.minimum(np.array(ct.shape[1:][::-1]) - 1, [max(w, h * 1.68), max(h, w / 1.68)])
    dims = np.array([box_w, box_h])
    corner = np.clip(center - dims / 2, origin[:2], origin[:2] + ct.shape[1:][::-1] - dims - 1)
    # Quantify absent signal at the reference vertices after solving.
    zz, yy, xx = np.rint(ref[s] - origin).astype(int).T[::-1]
    empty = np.ones(len(zz), bool)
    for dz, dy, dx in np.ndindex(3, 3, 3):
        empty &= ct[zz + dz - 1, yy + dy - 1, xx + dx - 1] == 0
    methods = []
    for method, folder in (("PF_ct", "baseline/ct"), ("Lamina", "outputs")):
        p = np.load(work / folder / (name + ".npy"))
        row = scores[name, method]
        methods.append((section(p, k | s, depth), float(row["score"]) * 100, row["flag"]))
    return {
        "meta": meta,
        "img": ct[z].copy(),
        "origin": origin[:2],
        "depth": depth,
        "empty": empty.sum(),
        "n": len(empty),
        "known": section(ref, k, depth),
        "reference": section(ref, k | s, depth),
        "methods": methods,
        "corner": corner,
        "dims": dims,
        "height": WIDTH * box_h / box_w,
    }


def stroke(ax, segments, color, width, halo=0.0):
    if not len(segments):
        return
    if halo:
        stroke(ax, segments, "#0a1220", width + halo)
    line = LineCollection(segments, colors=color, linewidths=width, capstyle="round")
    ax.add_collection(line)


def render(rows, out):
    h = HEADER + FOOTER + sum(r["height"] + GAP for r in rows)
    fig = plt.figure(figsize=(TOTAL, h), facecolor="white")

    def label(x, y, msg, size=10, color=DARK, bold=False, **kwargs):
        fig.text(
            x / TOTAL,
            1 - y / h,
            msg,
            va="center",
            fontsize=size,
            color=color,
            fontweight="bold" if bold else "normal",
            **kwargs,
        )

    label(PAD, 0.27, "Surface traces on axial CT sections", 16, bold=True)
    label(PAD, 0.61, "Each pair uses the same slice, scale and contrast.", 10, MUTED)
    for x, title, color in (
        (5.80, "Approved", KNOWN),
        (7.42, "Reference", TRUTH),
        (9.14, "Prediction", PRED),
    ):
        ax = fig.add_axes([x / TOTAL, 1 - 0.565 / h, 0.33 / TOTAL, 0.18 / h])
        ax.set_axis_off()
        ax.plot([0, 1], [0.5, 0.5], color=DARK, linewidth=6.5)
        ax.plot([0, 1], [0.5, 0.5], color=color, linewidth=3.8)
        label(x + 0.43, 0.475, title, 10)
    for c, title in enumerate(("Papyrus Fill · CT only", "Lamina")):
        label(LEFT + (WIDTH + GAP) * c + WIDTH / 2, 1.00, title, 12, bold=True, ha="center")
    top = HEADER
    for r in rows:
        meta = r["meta"]
        name = meta["name"]
        scroll = name.split("_")[0].lower().replace("pherc", "")
        task = {"extend": "Extension", "fill": "Hole fill", "context": "Edge"}.get(meta["kind"], meta["kind"])
        tag = "Held out" if "ct" in meta else "Development"
        if scroll == "0211" and "2_extension_sides" in name:
            task = "Two-sided"
        if scroll == "0211" and "beside_edge" in name:
            task = "Edge"
        if r["empty"]:
            task += " †"
        level = "L2" if "ct" in meta else "L0"
        y = top + r["height"] / 2
        label(PAD, y - 0.5, f"PHerc. {scroll}", 11.5, bold=True)
        label(PAD, y - 0.18, task, 10)
        label(PAD, y + 0.085, tag, 9.5, MUTED)
        label(PAD, y + 0.43, f"{level}   z = {r['depth']}", 9, MUTED)
        x0, y0 = r["corner"]
        w, ht = r["dims"]
        ox, oy = r["origin"]
        ny, nx = r["img"].shape
        low, high = np.percentile(r["img"][r["img"] > 0], (1, 99.5))
        # Prefer corners that do not cover the reference or either prediction.
        xy = np.concatenate([r["reference"]] + [seg for seg, _, _ in r["methods"]]).reshape(-1, 2)
        u, v = ((xy - r["corner"]) / r["dims"]).T
        d = 500 / meta["pitch_um"] / w + 0.07
        right = ((u > 1 - d) & (v > 0.78)).sum() <= ((u < d) & (v > 0.78)).sum()
        left = ((u < 0.22) & (v < 0.20)).sum() <= ((u > 0.78) & (v < 0.20)).sum()
        for j, (prediction, score, flag) in enumerate(r["methods"]):
            ax = fig.add_axes(
                [
                    (LEFT + (WIDTH + GAP) * j) / TOTAL,
                    1 - (top + r["height"]) / h,
                    WIDTH / TOTAL,
                    r["height"] / h,
                ]
            )
            ax.set_axis_off()
            ax.imshow(
                r["img"],
                origin="upper",
                interpolation="bilinear",
                cmap="gray",
                vmin=low,
                vmax=high,
                extent=(ox - 0.5, ox + nx - 0.5, oy + ny - 0.5, oy - 0.5),
            )
            ax.set_xlim(x0, x0 + w)
            ax.set_ylim(y0 + ht, y0)
            stroke(ax, r["reference"], TRUTH, 2.45, 1.1)
            stroke(ax, prediction, PRED, 1.18)
            stroke(ax, r["known"], KNOWN, 2.45, 1.0)
            score_text = f"{score:.1f}" + (" *" if flag else "")
            ax.text(
                0.022 if left else 0.978,
                0.96,
                score_text,
                ha="left" if left else "right",
                va="top",
                transform=ax.transAxes,
                fontsize=11.5,
                fontweight="bold",
                color="white",
                bbox={"facecolor": "#0a1722", "edgecolor": "none", "alpha": 0.86, "pad": 3.0},
            )
            length = 500 / meta["pitch_um"]
            xbar, ybar = x0 + (w * 0.965 if right else w * 0.035 + length), y0 + ht * 0.925
            halo = [effects.withStroke(linewidth=3.4, foreground="#0b1319")]
            ax.plot(
                [xbar - length, xbar],
                [ybar, ybar],
                color="white",
                lw=1.9,
                solid_capstyle="butt",
                path_effects=halo,
            )
            ax.text(
                xbar - length / 2,
                ybar - 0.025 * ht,
                "0.5 mm",
                color="white",
                fontsize=8,
                va="bottom",
                ha="center",
                path_effects=halo,
            )
        top += r["height"] + GAP
    label(
        PAD,
        top + 0.15,
        "Numbers give the full target score (0–100). The slice is at the median depth of the reference target.",
        9.5,
    )
    if any(row["methods"][0][2] for row in rows):
        label(
            PAD,
            top + 0.43,
            "* Papyrus Fill flagged the proposal for review. The score includes that proposal.",
            9.3,
            MUTED,
        )
    for r in rows:
        if r["empty"]:
            label(
                PAD,
                top + 0.70,
                f"† {r['empty']:,} of {r['n']:,} target vertices have a 3 × 3 × 3 neighbourhood of zero-valued CT voxels around the reference.",
                9.3,
                MUTED,
            )
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=138, pil_kwargs={"quality": 88, "optimize": True} if out.suffix == ".jpg" else {})
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--csv", type=Path, default=Path("results/cases.csv"))
    parser.add_argument("--all", action="store_true", help="Also draw all cases in benchmark order")
    args = parser.parse_args()
    inputs = files(args.work)
    with args.csv.open(newline="") as f:
        scores = {(r["case"], r["method"]): r for r in csv.DictReader(f)}
    primary = [2, 1, 7, 15]
    cases = {i: prep(args.work, inputs[i], scores) for i in (range(len(inputs)) if args.all else primary)}
    render([cases[i] for i in primary], args.out)
    if args.all:
        for i in range(0, len(cases), 4):
            out = args.out.with_name(f"{args.out.stem}_{i // 4 + 1:02d}{args.out.suffix}")
            render([cases[j] for j in range(i, min(i + 4, len(cases)))], out)


if __name__ == "__main__":
    main()
