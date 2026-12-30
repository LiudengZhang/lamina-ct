"""Post-score illustration only. CT is sampled along the held-out normals."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from lamina.tiles import profiles

from .context_replay import BUNDLES, CASES, EdgeVolume, unpack
from .harness import _signed_error


def panel(case, cache, *, stiff=False):
    if stiff:
        from .span_stiff import load

        data = load(case)
    else:
        with np.load(BUNDLES / (case["name"] + ".npz")) as archive:
            data = dict(archive)
    p, n, k, s, seed = unpack(case, data)
    errors = []
    for m in ("Span", "Stiff") if stiff else ("Plain", "Span"):
        q = seed.copy()
        q[s] = data[m]
        points = p[s].astype("f4").astype(float)
        errors.append(
            _signed_error(points, n[s].astype(float), q, k | s).reshape(160, 160)
        )
    bad = ~(np.abs(errors) < case["spacing_vox"] / 2)
    row = (bad[0] ^ bad[1] if stiff else bad[0]).sum(1).argmax()
    idx = s.copy()
    idx[:] = False
    idx[s] = np.repeat(np.arange(160) == row, 160)
    v = EdgeVolume(cache, key=case.get("ct"))
    ct = profiles(v, np.zeros(3), p[idx], n[idx], np.arange(-22, 23))
    return k, s, errors, bad, row, ct


def draw(cache, out, *, stiff=False):
    fig = plt.figure(figsize=(12, 7.4), facecolor="#f7f6f1")
    grid = fig.add_gridspec(
        3,
        3,
        width_ratios=[1, 1, 3.55],
        left=0.03,
        right=0.98,
        top=0.87,
        bottom=0.055,
        wspace=0.10,
        hspace=0.24,
    )
    fig.text(
        0.035,
        0.94,
        "When a stronger bending penalty helps or hurts"
        if stiff
        else "Repairing a square from scattered patches",
        weight="bold",
        size=19,
        color="#14263a",
    )
    fig.text(
        0.035,
        0.909 if stiff else 0.898,
        "Gold marks the input. Red marks large errors and misses. The blue line selects the CT section on the right.",
        size=11,
        color="#42556b",
    )
    examples = (
        [
            (8, "PHerc1447 · patches"),
            (9, "PHerc1447 · strips"),
            (11, "PHerc1667 · strips"),
        ]
        if stiff
        else [
            (5, "PHerc0139  ·  w058"),
            (0, "PHerc0139  ·  w056"),
            (8, "PHerc1447  ·  w062"),
        ]
    )
    labels = ("Default", "Stiff") if stiff else ("Before", "Span")
    for j, (i, title) in enumerate(examples):
        k, s, err, bad, row, ct = panel(CASES[i], cache, stiff=stiff)
        first = np.where(s)[0].min()
        for t, label in enumerate(labels):
            ax = fig.add_subplot(grid[j, t])
            a = np.zeros((*k.shape, 3), dtype="u1")
            a[:] = [22, 36, 51]
            a[k] = [245, 182, 60]
            a[s] = np.where(bad[t].reshape(-1, 1), [240, 77, 70], [210, 221, 224])
            ax.imshow(a, interpolation="nearest")
            ax.set_xlim(first - 20, first + 179)
            ax.set_ylim(first + 179, first - 20)
            ax.axhline(row + first, color="#2477da", lw=1)
            ax.axis("off")
            ax.set_title(
                f"{label}   {bad[t].mean():.2%}",
                size=10,
                weight="bold",
                color="#1a3345",
                pad=4,
            )
        ax = fig.add_subplot(grid[j, 2])
        ax.imshow(
            ct.T,
            cmap="gray",
            vmin=np.percentile(ct, 3),
            vmax=max(np.percentile(ct, 99.8), 1),
            extent=(-0.5, 159.5, -22.5, 22.5),
            origin="lower",
            aspect="auto",
        )
        ax.axhline(0, color="white", ls="--", lw=1.1)
        for e, col in zip(err, ["#ff8550", "#54efcc"], strict=True):
            ax.plot(e[row], color=col, lw=1.8)
        ax.set_ylim(-22, 22)
        ax.set_xlim(-0.5, 159.5)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(
            f"{title}    /    row {row + first}",
            loc="left",
            size=11,
            color="#182c40",
            weight="bold",
            pad=4,
        )
        ax.set_title(labels[0], loc="center", size=11, color="#b64410", pad=4)
        ax.set_title(
            labels[1] + "          – –  Reference",
            loc="right",
            size=11,
            color="#007062",
            pad=4,
        )
    fig.text(
        0.035,
        0.012,
        "Sections show the row with the most changed error flags. Breaks indicate misses. The reference enters only after fitting."
        if stiff
        else "Each row shows the section with the most errors before refinement. Gaps in the curves indicate misses. Only the evaluation uses the reference.",
        size=9,
        color="#42556b",
    )
    fig.savefig(out, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--stiff", action="store_true")
    args = ap.parse_args()
    draw(args.cache, args.out, stiff=args.stiff)
