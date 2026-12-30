"""Replay the output warning on all large fits and the 87 earlier proposals."""

import argparse
from pathlib import Path

import numpy as np

from lamina.bends import cells
from lamina.halfstep import midpoint

from . import large_other, large_replay, review_inputs
from .review_budget import evaluate


def count(p, k, s):
    return len(cells(p, k)), len(cells(p, k | s, s))


def check_signal(cache, case, p, n, k, s, seed, known, target, a, b):
    from lamina import tiles
    from lamina.flow import axes

    from .edge_fit import EdgeVolume

    seed[target] = a
    mask = known | target
    volume = EdgeVolume(cache, key=case.get("ct"))
    rays = tiles.profiles(
        volume, np.zeros(3), seed[mask], axes(seed, mask), np.arange(-28, 29)
    )
    info = tiles.phase_support(rays, known, target)
    weak = np.zeros_like(target)
    weak.flat[info.pop("largest_component")] = True
    q = np.where(k[..., None], p, -1.0)
    q[s] = midpoint(a, b)
    bad, _, _ = evaluate(p, n, q, k, s, s, case["spacing_vox"])
    print(
        case["name"],
        info,
        "large or missing inside",
        int((bad[s] & weak[target]).sum()),
        "of",
        int(bad.sum()),
    )


def report(mesh, other, cache=None):
    for source, folder, archive in (
        (large_replay, mesh, large_replay.BUNDLE),
        (large_other, other, large_replay.ROOT / "examples/large_other.npz"),
    ):
        with np.load(archive) as z:
            for key, row, p, n, k, s, seed, known, target in source.panels(folder):
                a, b = z[key + "_V1"], z[key + "_Polish"]
                if cache and row["case"]["name"] in (
                    "pherc1667_w030__large_1",
                    "0139_w059__02_fill_ring_k20_s160__L2",
                ):
                    check_signal(
                        cache, row["case"], p, n, k, s, seed, known, target, a, b
                    )
                seed[target] = midpoint(a, b)
                print(row["case"]["name"], *count(seed, known, target))
    totals = np.zeros((2, 4), int)
    for _, _, q, p, n, k, s, spacing in review_inputs.cases():
        bad, _, _ = evaluate(p, n, q, k, s, s, spacing)
        rim, fit = count(q, k, s)
        totals[int(bad.sum() > 0.1 * s.sum())] += [
            1,
            rim > 0,
            fit > 0,
            rim > 0 or fit > 0,
        ]
    print("Earlier proposals      n rim fit either")
    for label, vals in zip(["pass", "fail"], totals, strict=True):
        print(label, *vals)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mesh", type=Path, required=True)
    ap.add_argument("--other", type=Path, required=True)
    ap.add_argument(
        "--cache",
        type=Path,
        help="Also fetch CT for the two reported low-signal checks",
    )
    args = ap.parse_args()
    report(args.mesh, args.other, args.cache)


if __name__ == "__main__":
    main()
