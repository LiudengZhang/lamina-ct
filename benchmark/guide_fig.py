"""Show the highest and lowest Guide5 minus V1 score differences per scroll.

Run after guided_test.py. Example from the repository root:
python benchmark/guide_fig.py freshA freshB --out results/guide.jpg
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from io import BytesIO
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from fig import DARK, KNOWN, MUTED, PRED, TRUTH, section, stroke
from guided_test import load_case, measure
from matplotlib.patches import Rectangle
from surface import texture

METHODS = ("PF_CT", "V1", "Adaptive", "Guide5")
TITLES = ("Published trace", "Papyrus Fill CT", "Lamina v1", "Adaptive", "Guide5")
SIDE, PAD, GAP = 2.6, 0.14, 0.065
WIDTH = 2 * PAD + 5 * SIDE + 4 * GAP
FIRST, HEADER, BOTTOM = 1.0, 0.78, 0.82


def read(work, f, methods):
    """Score the same 1,595 unqueried vertices for every proposal."""
    name = f.parent.name
    guided = work / "guided"
    meta = json.loads(f.with_name("case.json").read_text())
    info = json.loads((guided / f"{name}.json").read_text())
    sites = np.asarray(info["sites"])
    with np.load(f) as z:
        p, normal, rim, hole = z["P"], z["N"], z["K"], z["S"]
    if not (
        hole.shape == (70, 70)
        and hole[15:55, 15:55].all()
        and hole.sum() == 1600
        and np.array_equal(rim, ~hole)
        and sites.shape == (5, 2)
    ):
        raise ValueError(f"Unexpected mesh or site layout in {name}")
    grid = hole.copy()
    grid[tuple(sites.T)] = False
    if grid.sum() != 1595:
        raise ValueError(f"Expected five distinct probes inside {name}")
    surfaces, scores = [p], {}
    for method in methods:
        q = np.load(guided / f"{name}_{method}.npy")
        if not np.array_equal(q[rim], p[rim]) or not np.isfinite(q[hole]).all():
            raise ValueError(f"Invalid proposal for {name} / {method}")
        scores[method] = measure(p, normal, q, rim, hole, grid, meta["spacing_vox"])[
            "score"
        ]
        surfaces.append(q)
    return meta, info, rim, hole, surfaces, scores


def select(roots):
    """Rank all sites without conditioning on CT coverage or which method won."""
    groups = defaultdict(list)
    for work in roots:
        cases = sorted((work / "cases2").glob("*/arrays.npz"))
        if not cases:
            raise ValueError(f"No case arrays under {work}")
        for f in cases:
            meta, *_, scores = read(work, f, ("V1", "Guide5"))
            key = meta["name"].split("_")[0]
            groups[key].append((scores["Guide5"] - scores["V1"], f, work))
    for cases in groups.values():
        if len(cases) < 2:
            raise ValueError("Need at least two sites per scroll")
        for _, f, work in (max(cases), min(cases)):
            yield prep(work, f)


def prep(work, f):
    meta, info, rim, hole, surfaces, scores = read(work, f, METHODS)
    ct, origin = load_case(f, work)
    if hashlib.sha256(ct).hexdigest() != info["ct_hash"]:
        raise ValueError("The evaluation and rendering CT crops differ")
    ref = surfaces[0]
    z = int(np.rint(np.median(ref[hole, 2])))
    image = ct[z - origin[2]].copy()
    # The plotted XY area depends only on the reference mesh. Preserve the
    # original XY orientation and square pixel aspect even for steep profiles.
    line = section(ref, hole, z)
    if not len(line):
        raise ValueError("Median-depth section misses the target")
    lo, hi = line.min((0, 1)), line.max((0, 1))
    dims = np.array(image.shape[::-1]) - 1
    span = np.minimum(dims, hi - lo + 48)
    span[0] = min(dims[0], max(span[0], span[1] * 1.55, 165))
    span[1] = min(dims[1], max(span[1], span[0] * 0.53))
    corner = np.clip((lo + hi - span) / 2, origin[:2], origin[:2] + dims - span)
    traces = [section(q, rim | hole, z) for q in surfaces]
    slabs = [texture(q, ct, origin) for q in surfaces]
    d = scores["Guide5"] - scores["V1"]
    print(meta["name"], scores, "Guide5 minus V1", round(d, 5), flush=True)
    return {
        "meta": meta,
        "info": info,
        "scores": scores,
        "delta": d,
        "depth": z,
        "slabs": slabs,
        "traces": traces,
        "fixed": section(ref, rim, z),
        "origin": origin[:2],
        "corner": corner,
        "span": span,
        "axial": image,
        "height": SIDE * span[1] / span[0],
    }


def contrast(a):
    a = np.asarray(a)
    nz = a[a > 0]
    if not len(nz):
        return 0, 255
    lo, hi = np.percentile(nz, [1, 99.5])
    return lo, max(lo + 1, hi)


def scale_position(line, corner, span, scale):
    """Prefer the lower left, moving the bar if it would obscure the trace."""
    width, height = span
    xy = line.reshape(-1, 2) - corner
    candidates = []
    for y in (0.91 * height, 0.24 * height):
        for x in (0.06 * width, 0.94 * width - scale):
            nearby = (abs(xy[:, 0] - x - scale / 2) < scale / 2 + 0.06 * width) & (
                abs(xy[:, 1] - y + 0.08 * height) < 0.16 * height
            )
            candidates.append((int(nearby.sum()), x, y))
    _, x, y = min(candidates, key=lambda a: a[0])
    return corner + (x, y)


def draw(rows, out):
    height = (
        FIRST + sum(HEADER + SIDE + 0.055 + r["height"] + 0.15 for r in rows) + BOTTOM
    )
    fig = plt.figure(figsize=(WIDTH, height), facecolor="white")

    def box(x, y, w, h):
        return (x / WIDTH, 1 - (y + h) / height, w / WIDTH, h / height)

    def text(x, y, msg, size=11, color=DARK, bold=False, align="left"):
        fig.text(
            x / WIDTH,
            1 - y / height,
            msg,
            va="center",
            ha=align,
            color=color,
            weight="bold" if bold else "normal",
            fontsize=size,
        )

    def panel(x, y, w, h):
        ax = fig.add_axes(box(x, y, w, h))
        ax.set_axis_off()
        return ax

    text(
        PAD,
        0.25,
        "Local papyrus repair with five simulated depth checks",
        16,
        bold=True,
    )
    text(
        PAD,
        0.61,
        "CT textures above, matched XY sections below. Scores cover the unqueried part of each gap.",
        10.6,
        MUTED,
    )
    for x, msg, color in [
        (8.08, "Fixed rim", KNOWN),
        (9.67, "Reference", TRUTH),
        (11.42, "Prediction", PRED),
    ]:
        a = panel(x, 0.47, 0.35, 0.23)
        a.plot([0, 1], [0.5, 0.5], color=DARK, lw=6.5)
        a.plot([0, 1], [0.5, 0.5], color=color, lw=3.7)
        text(x + 0.43, 0.59, msg, 10.4)
    y = FIRST
    for r in rows:
        meta = r["meta"]
        scroll = meta["name"][5:9]
        response = sum(d is not None for d in r["info"]["depths"])
        gain = r["delta"]
        c = "#006551" if gain >= 0 else "#a43f19"
        # Each row has a shared contrast range for the five renders and
        # another shared range for all views of the identical XY section.
        fig.add_artist(
            Rectangle(
                box(PAD, y - 0.07, WIDTH - 2 * PAD, 0.40)[:2],
                (WIDTH - 2 * PAD) / WIDTH,
                0.4 / height,
                transform=fig.transFigure,
                fc="#eef3f7",
                ec="none",
            )
        )
        text(
            PAD + 0.09,
            y + 0.13,
            f"PHerc{scroll}    /    Site {meta['location']:02d}",
            12,
            bold=True,
        )
        level = meta["ct"].split("/")[-1]
        text(3.1, y + 0.13, f"XY at L{level}   z = {r['depth']}", 10.6, MUTED)
        text(
            5.61,
            y + 0.13,
            f"{response} of 5 simulated checks returned a depth",
            10.6,
            MUTED,
        )
        text(
            WIDTH - PAD - 0.09,
            y + 0.13,
            f"Guide5 vs v1     {gain:+.2f} pts".replace("-", "−"),
            11.7,
            c,
            bold=True,
            align="right",
        )
        low, high = contrast(r["slabs"])
        gray0, gray1 = contrast(r["axial"])
        ox, oy = r["origin"]
        ny, nx = r["axial"].shape
        x0, y0 = r["corner"]
        w, h = r["span"]
        for j, (slab, line, title) in enumerate(zip(r["slabs"], r["traces"], TITLES)):
            x = PAD + j * (SIDE + GAP)
            if j:
                title += f"    {r['scores'][METHODS[j - 1]]:.2f}"
            text(x + SIDE / 2, y + 0.555, title, 11.05, bold=True, align="center")
            ax = panel(x, y + HEADER, SIDE, SIDE)
            ax.imshow(
                slab,
                extent=(-0.1, 69.1, 69.1, -0.1),
                cmap="gray",
                vmin=low,
                vmax=high,
                interpolation="lanczos",
            )
            ax.set_xlim(5, 64)
            ax.set_ylim(64, 5)
            if j == 0:
                ax.add_patch(
                    Rectangle(
                        (14.5, 14.5),
                        40,
                        40,
                        fill=False,
                        ec=KNOWN,
                        lw=1.15,
                        path_effects=[pe.withStroke(linewidth=1.85, foreground=DARK)],
                    )
                )
            if j == 4:
                for (a, b), depth in zip(r["info"]["sites"], r["info"]["depths"]):
                    ax.plot(
                        b,
                        a,
                        "o" if depth is not None else "x",
                        ms=5.5,
                        mew=1.4,
                        mfc="none",
                        mec=KNOWN,
                        path_effects=[pe.withStroke(linewidth=2.65, foreground=DARK)],
                    )
            ax = panel(x, y + HEADER + SIDE + 0.055, SIDE, r["height"])
            ax.imshow(
                r["axial"],
                extent=(ox - 0.5, ox + nx - 0.5, oy + ny - 0.5, oy - 0.5),
                cmap="gray",
                vmin=gray0,
                vmax=gray1,
                interpolation="bilinear",
            )
            ax.set_xlim(x0, x0 + w)
            ax.set_ylim(y0 + h, y0)
            stroke(ax, r["traces"][0], TRUTH, 2, 0.9)
            if j:
                stroke(ax, line, PRED, 1.04)
            stroke(ax, r["fixed"], KNOWN, 1.9, 0.85)
            if j == 0:
                scale = 500 / meta["pitch_um"]
                sx, sy = scale_position(line, r["corner"], r["span"], scale)
                halo = [pe.withStroke(linewidth=2.7, foreground=DARK)]
                ax.plot(
                    [sx, sx + scale],
                    [sy] * 2,
                    color="white",
                    lw=1.7,
                    solid_capstyle="butt",
                    path_effects=halo,
                )
                ax.text(
                    sx + scale / 2,
                    sy - 0.07 * h,
                    "0.5 mm",
                    color="white",
                    size=8.5,
                    ha="center",
                    va="bottom",
                    path_effects=halo,
                )
        y += HEADER + SIDE + 0.055 + r["height"] + 0.15
    text(
        PAD,
        y + 0.09,
        "Rows give the highest and lowest Guide5 minus v1 difference on each scroll. Gold boxes show the hidden squares.",
        10.6,
        MUTED,
    )
    text(
        PAD,
        y + 0.37,
        "Only Guide5 receives simulated depth responses. Circles mark returned depths and crosses mark skipped checks.",
        10.6,
        MUTED,
    )
    text(
        PAD,
        y + 0.65,
        "All scores use the same 1,595 unqueried vertices per site. The XY view cuts each target at its median reference depth.",
        10.6,
        MUTED,
    )
    out.parent.mkdir(exist_ok=True, parents=True)
    for dpi in (80, 74, 68, 62):
        stream = BytesIO()
        fig.savefig(
            stream,
            format="jpg",
            dpi=dpi,
            pil_kwargs={"quality": 83, "optimize": True, "subsampling": 0},
        )
        if stream.tell() < 695000:
            out.write_bytes(stream.getvalue())
            break
    else:
        raise RuntimeError("Too many sites per figure. Split by scroll.")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, default=Path("results/guide.jpg"))
    args = parser.parse_args()
    draw(list(select(args.work)), args.out)
