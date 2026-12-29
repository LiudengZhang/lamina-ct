"""Show the fourth draw or the lowest Adaptive score per chart after eight.py --save."""

import argparse
import csv
import hashlib
import json
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from eight import b, new_a, support
from fig import section
from matplotlib.collections import LineCollection
from surface import texture

METHODS = ("Reference", "PF_CT", "Blend", "Polish", "Gate_PF")
TITLES = ("Published trace", "Papyrus Fill CT", "Blend", "Polish", "Gate + PF")
INK = "#132b37"
GOLD = "#ffe483"
AQUA = "#61f5ef"
ROSE = "#ff6191"


def cut(q, mask, z):
    """Use the native 01–10 quad diagonal for cuts."""
    return section(q[:, ::-1], mask[:, ::-1], z)


def load(work, info, rows, hard):
    f = work / info["name"] / "arrays.npz"
    loader = new_a.load_crop if info["ct"] == new_a.SOURCE["ct"] else b.load_crop
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        ct, o = loader(f, Path(tmp))
    return render_data(f, ct, o, info, rows, hard)


def render_data(f, ct, o, info, rows, hard):
    with np.load(f) as z:
        p, s, k = z["P"], z["S"], z["K"]
    if (
        hashlib.sha256(ct).hexdigest() != rows["Adaptive"]["ct_sha256"]
        or hashlib.sha256(p.astype("<f4").tobytes()).hexdigest() != info["xyz_sha256"]
    ):
        raise ValueError("Unexpected CT or reference")
    with np.load(f.with_name("proposals.npz")) as pack:
        methods = (
            ("Reference", "PF_CT", "Blend", "Adaptive", "Gate_PF") if hard else METHODS
        )
        proposals = [p] + [pack[name] for name in methods[1:]]
        audit = support.support(pack["Adaptive"], k, s, ct, o)
        weak = np.zeros_like(s)
        if audit["flagged"]:
            weak.flat[audit["largest_component"]] = True
    slabs = [texture(q, ct, o) for q in proposals]
    z = int(np.rint(np.median(p[s, 2])))
    ref = cut(p, s, z)
    if not len(ref):
        raise ValueError("Reference misses the selected section")
    xy = ct[z - o[2]]
    lo, hi = ref.min((0, 1)), ref.max((0, 1))
    span = np.maximum(hi - lo + 40, [135, 92])
    span = np.maximum(span, [span[1] * 1.4, span[0] * 0.6])
    span = np.minimum(span, np.array(xy.shape[::-1]) - 1)
    origin = np.clip(
        (lo + hi - span) / 2 - o[:2], 0, np.array(xy.shape[::-1]) - 1 - span
    )
    lines = [cut(q, s | k, z) - o[:2] for q in proposals]
    return {
        "slabs": slabs,
        "weak": weak,
        "methods": methods,
        "xy": xy,
        "lines": lines,
        "anchor": cut(p, k, z) - o[:2],
        "frame": origin,
        "span": span,
        "depth": z,
        "s": s,
        "meta": info,
        "scores": {m: float(v["score"]) for m, v in rows.items()},
    }


def draw(data, path, hard):
    width = 14.7
    step = 2.85
    size = 2.75
    heights = [size * r["span"][1] / r["span"][0] for r in data]
    height = 1.06 + sum(h + size + 0.98 for h in heights)
    fig = plt.figure(figsize=(width, height), facecolor="#fbfaf7")

    def text(x, y, t, size=11, bold=False, align="left"):
        fig.text(
            x / width,
            1 - y / height,
            t,
            va="center",
            ha=align,
            fontsize=size,
            weight="bold" if bold else "normal",
            color=INK,
        )

    def box(x, y, w, h):
        a = fig.add_axes((x / width, 1 - (y + h) / height, w / width, h / height))
        a.axis("off")
        return a

    text(
        0.255,
        0.3,
        "Lowest Adaptive score on each chart"
        if hard
        else "A 1,158-vertex outline on two intact surfaces",
        17,
        True,
    )
    text(
        0.255,
        0.66,
        "White outlines the flagged region in Adaptive. Gold marks the fixed rim, cyan the reference and pink the predictions."
        if hard
        else "Fourth draw from each chart. Surface textures above the matching XY plane. Gold marks the fixed rim, cyan the reference and pink the predictions.",
        10.4,
    )
    top = 0.92
    for row, h in zip(data, heights, strict=True):
        scan = row["meta"]["ct"].split("/")[0]
        level = row["meta"]["ct"].split("/")[-1]
        text(
            0.255,
            top + 0.115,
            f"{scan}    /    site {row['meta']['name'][-2:]}    /    L{level} z = {row['depth']}",
            12,
            True,
        )
        text(
            width - 0.255,
            top + 0.115,
            f"Geometry score out of 100      ·      Single Gate   {row['scores']['Gate']:.2f}",
            10.4,
            False,
            "right",
        )
        lo, hi = np.percentile(row["slabs"], [0.6, 99.6])
        xy = row["xy"]
        lo1, hi1 = (
            np.percentile(xy[xy > 0], [0.3, 99.8]) if (xy > 0).any() else (0, 255)
        )
        for j, (name, title) in enumerate(zip(row["methods"], TITLES, strict=True)):
            x = 0.255 + step * j
            if name == "Adaptive":
                title = "Adaptive"
            label = title if j == 0 else f"{title}   {row['scores'][name]:.2f}"
            text(x + size / 2, top + 0.48, label, 11, True, "center")
            a = box(x, top + 0.71, size, size)
            im = row["slabs"][j]
            a.imshow(im, cmap="gray", vmin=lo, vmax=hi, interpolation="lanczos")
            s = row["s"]
            a.contour(
                np.arange(s.shape[1]) * 5,
                np.arange(s.shape[0]) * 5,
                s.astype(float),
                levels=[0.5],
                colors=[GOLD],
                linewidths=0.7,
            )
            if name == "Adaptive" and row["weak"].any():
                a.contour(
                    np.arange(s.shape[1]) * 5,
                    np.arange(s.shape[0]) * 5,
                    row["weak"].astype(float),
                    levels=[0.5],
                    colors=["#ffffff"],
                    linewidths=1.25,
                )
            a.set_xlim(2, 298)
            a.set_ylim(325, 29)
            a = box(x, top + 0.76 + size, size, h)
            a.imshow(xy, cmap="gray", vmin=lo1, vmax=hi1, interpolation="bilinear")
            for line, color in (
                (row["lines"][j], ROSE if j else AQUA),
                (row["anchor"], GOLD),
            ):
                c = LineCollection(line, colors=color, linewidths=1.1, capstyle="round")
                c.set_path_effects(
                    [pe.Stroke(linewidth=2.1, foreground=INK), pe.Normal()]
                )
                a.add_collection(c)
            ox, oy = row["frame"]
            dx, dy = row["span"]
            a.set_xlim(ox, ox + dx)
            a.set_ylim(oy + dy, oy)
        top += 0.98 + size + h
    fig.savefig(path, dpi=145, pil_kwargs={"quality": 93})
    plt.close(fig)


def build(work, scores, out, reader=load, hard=False):
    cases = json.loads(Path(__file__).with_name("eight.json").read_text())["cases"]
    with scores.open() as stream:
        table = list(csv.DictReader(stream))
    data = []
    for info in cases:
        scan = info["ct"].split("/")[0]
        low = min(
            (v for v in table if v["scan"] == scan and v["method"] == "Adaptive"),
            key=lambda x: float(x["score"]),
        )
        if info["name"] == low["case"] if hard else info["name"].endswith("_03"):
            rows = {r["method"]: r for r in table if r["case"] == info["name"]}
            data.append(reader(work, info, rows, hard))
    draw(data, out, hard)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("--scores", type=Path, default=Path("results/eight.csv"))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--hard", action="store_true")
    args = ap.parse_args()
    build(
        args.work,
        args.scores,
        args.out
        or Path("results/eight_hard.jpg" if args.hard else "results/eight.jpg"),
        hard=args.hard,
    )
