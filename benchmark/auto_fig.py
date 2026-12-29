"""Show both extremes of each automated comparison across 22 held-out regions.

Run after auto_compare.py from the repository root.
python benchmark/auto_fig.py ../prospective --scores results/auto.csv --out results/auto.jpg
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from fig import DARK, KNOWN, MUTED, PRED, TRUTH, section, stroke
from guide_fig import contrast, scale_position
from guided_test import load_case, measure
from matplotlib.patches import Rectangle
from surface import texture

METHODS = ("Adaptive", "Polish", "PF_CT", "Blend")
TITLES = ("Published trace", "Adaptive", "Polish", "Papyrus Fill CT", "Blend")
SIDE, PAD, GAP = 2.6, 0.14, 0.065
WIDTH = 2 * PAD + 5 * SIDE + 4 * GAP
FIRST, HEADER, BOTTOM = 1.0, 0.78, 0.99


def select(work, scores):
    """Rank by paired differences, retain negative outcomes and flagged cases."""
    records = defaultdict(dict)
    with scores.open(newline="") as f:
        for rec in csv.DictReader(f):
            case, method = rec["case"], rec["method"]
            if method in records[case] or int(rec["vertices"]) != 1600:
                raise ValueError("Expected a single score on all 1,600 target vertices")
            records[case][method] = rec
    manifest = json.loads(Path(__file__).with_name("region_manifest.json").read_text())
    inputs = {x["name"]: x for x in manifest}
    if set(inputs) != set(records) or len(records) != 22:
        raise ValueError("Expected the 22 reserved regions exactly once")
    ranked = []
    for first, second, label in [
        ("Polish", "Adaptive", "Polish − Adaptive"),
        ("Blend", "PF_CT", "Blend − Papyrus Fill CT"),
    ]:
        delta = {
            name: float(rows[first]["score"]) - float(rows[second]["score"])
            for name, rows in records.items()
        }
        for fn in (max, min):
            name = fn(sorted(delta), key=delta.get)
            ranked.append((name, label, delta[name]))
    for name, label, gain in ranked:
        print(name, label, f"{gain:+.5f}", flush=True)
        yield prep(work, inputs[name], records[name], label, gain)


def prep(work, expected, rows, label, gain):
    name = expected["name"]
    f = work / "cases2" / name / "arrays.npz"
    meta = json.loads(f.with_name("case.json").read_text())
    with np.load(f) as z:
        ref, normal, rim, hole = z["P"], z["N"], z["K"], z["S"]
    if not (
        hole.shape == (70, 70)
        and hole[15:55, 15:55].all()
        and hole.sum() == 1600
        and np.array_equal(rim, ~hole)
        and meta["ct"] == expected["ct"]
        and hashlib.sha256(ref.astype("<f4").tobytes()).hexdigest()
        == expected["xyz_sha256"]
    ):
        raise ValueError(f"Unrecognized geometry for {name}")
    ct, origin = load_case(f, work)
    digest = hashlib.sha256(ct).hexdigest()
    surfaces = [ref]
    scores = {}
    for method in (*METHODS, "ThinPlate"):
        q = np.load(work / "auto" / f"{name}_{method}.npy")
        if not np.array_equal(q[rim], ref[rim]) or not np.isfinite(q[hole]).all():
            raise ValueError(f"Invalid surface for {name} {method}")
        metrics = measure(ref, normal, q, rim, hole, hole, meta["spacing_vox"])
        if digest != rows[method]["ct_sha256"] or any(
            metrics[k] != float(rows[method][k]) for k in metrics
        ):
            raise ValueError(f"CT or score mismatch for {name} {method}")
        scores[method] = metrics["score"]
        if method in METHODS:
            surfaces.append(q)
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
    return {
        "meta": meta,
        "label": label,
        "scores": scores,
        "delta": gain,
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
        "Automatic repair of papyrus surfaces   /   22 reserved regions",
        16,
        bold=True,
    )
    text(
        PAD,
        0.61,
        "CT textures above, matched XY sections below. No manual or simulated marks.",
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
        scroll = meta["ct"].split("/")[0]
        site = meta["name"].rsplit("_", 1)[-1]
        tag = f"ATLAS {site}" if meta["name"].startswith("atlas_") else f"Next {site}"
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
            f"{scroll}  /  {tag}",
            12,
            bold=True,
        )
        level = meta["ct"].split("/")[-1]
        text(3.1, y + 0.13, f"XY at L{level}   z = {r['depth']}", 10.6, MUTED)
        text(
            5.61,
            y + 0.13,
            f"Thin plate   {r['scores']['ThinPlate']:.2f}",
            10.6,
            MUTED,
        )
        text(
            WIDTH - PAD - 0.09,
            y + 0.13,
            f"{r['label']}    {gain:+.2f} pts".replace("-", "−"),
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
        "Each comparison shows the largest gain and loss among the 22 regions. Differences use scores before display rounding.",
        10.6,
        MUTED,
    )
    text(
        PAD,
        y + 0.37,
        "All scores measure agreement with the published trace at 1,600 hidden vertices. Gold boxes outline the 40 × 40 targets.",
        10.6,
        MUTED,
    )
    text(
        PAD,
        y + 0.65,
        "Each XY view cuts the target at its median reference depth. Thin plate uses the approved rim alone. Higher scores are better.",
        10.6,
        MUTED,
    )
    out.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(
        out,
        format="jpg",
        dpi=101,
        pil_kwargs={"quality": 87, "optimize": True, "subsampling": 0},
    )
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--scores", type=Path, default=Path("results/auto.csv"))
    parser.add_argument("--out", type=Path, default=Path("results/auto.jpg"))
    args = parser.parse_args()
    draw(list(select(args.work, args.scores)), args.out)
