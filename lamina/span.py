"""Span a blank 160 x 160 square from two strips or scattered approved patches."""

import argparse
from pathlib import Path

import numpy as np
from scipy.ndimage import find_objects

from . import cli, fast, tiles
from .chunks import add_chunk_option
from .halfstep import midpoint
from .repair import BrokenRim, classify


def select(xyz, mask, at):
    r, c = at
    if r < 20 or c < 20 or r + 180 > xyz.shape[0] or c + 180 > xyz.shape[1]:
        raise ValueError("Need space for a 20-cell band on all four sides")
    box = np.s_[r - 20 : r + 180, c - 20 : c + 180]
    valid, blank = classify(xyz[box], None if mask is None else mask[box])
    if not blank[20:-20, 20:-20].all():
        raise ValueError("Target must be entirely blank (-1 XYZ and mask 0 if present)")
    if not (valid | blank).all():
        raise ValueError("Ambiguous XYZ or mask in the band")
    # Allow either pair of full opposing strips, or distributed fragments.
    sides = (valid, valid[::-1], valid.T, valid.T[::-1])
    full = [a[:20, 20:-20].all() for a in sides]
    distributed = all(
        a[:20, 20:-20].sum() >= 300 and a[19, 20:-20].any() for a in sides
    )
    if not (all(full[:2]) or all(full[2:]) or distributed):
        raise ValueError("Need opposing strips or patches touching all four sides")
    q = xyz[box].astype(float)
    edges = np.concatenate(
        [
            np.linalg.norm(np.diff(a, axis=0)[b[1:] & b[:-1]], axis=-1)
            for a, b in ((q, valid), (q.transpose(1, 0, 2), valid.T))
        ]
    )
    if not len(edges) or edges.min() <= 0 or edges.max() > 4 * np.median(edges):
        raise BrokenRim("Duplicate neighbors or a discontinuous approved patch")
    known = np.zeros(xyz.shape[:2], bool)
    target = np.zeros_like(known)
    known[box] = valid
    target[r : r + 160, c : c + 160] = True
    return known, target


def trace(
    seed,
    known,
    target,
    ct,
    origin=(0, 0, 0),
    *,
    checks=None,
    stiff=False,
    zero_aware=False,
):
    """Jointly fit temporary vertices inside the context box. Export only the square."""
    if stiff and zero_aware:
        raise ValueError("Choose a single span variant")
    box = find_objects((known | target).astype("u1"))[0]
    if (
        max(a.stop - a.start for a in box) > 200
        or target.sum() != 25600
        or (known & target).any()
    ):
        raise ValueError(
            "Expected a disjoint 160-square span with at most 20 cells per side"
        )
    unknown = np.zeros_like(known)
    unknown[box] = True
    unknown &= ~known
    options = {}
    if zero_aware:
        zeros = zero_anchors(ct, np.asarray(origin), seed[known])
        if zeros * 10 >= known.sum():
            options["masked"] = True
        if checks is not None:
            checks.update(zero_anchors=zeros, masked=bool(options))
    base = fast._phase(
        seed,
        known,
        unknown,
        ct,
        origin,
        False,
        tiles.profiles,
        reg=12 if stiff else 6,
        **options,
    )
    base, refined = tiles._refine(base, known, unknown, ct, origin, checks, target)
    result = seed.copy()
    result[target] = midpoint(base[target], refined[target])
    return result


def zero_anchors(volume, origin, approved):
    """Sample only supplied anchors, at their coordinates in the selected CT level."""
    values = tiles.profiles(
        volume, origin, approved, np.zeros_like(approved), np.zeros(1)
    )
    if not np.isfinite(values).all():
        raise ValueError("Non-finite CT at approved cells")
    return int(np.count_nonzero(values == 0))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sheet", type=Path, required=True)
    p.add_argument(
        "--at",
        type=int,
        nargs=2,
        required=True,
        metavar=("TOP", "LEFT"),
        help="Zero-based top left of the blank square",
    )
    p.add_argument(
        "--preview",
        action="store_true",
        help="Check geometry without fitting. Add --volume to sample approved cells.",
    )
    mode = p.add_mutually_exclusive_group()
    mode.add_argument(
        "--zero-aware",
        action="store_true",
        help="For zero-filled scans, suppress phase matching at zero centers when at least 10%% of approved cells read zero.",
    )
    mode.add_argument(
        "--stiff",
        action="store_true",
        help="Double the phase bending penalty. Compare this separate fit with the original in CT.",
    )
    add_chunk_option(p)
    p.add_argument("--volume", type=Path)
    p.add_argument("--level", type=int, choices=range(9), default=0)
    p.add_argument(
        "--origin", type=int, nargs=3, default=(0, 0, 0), metavar=("X", "Y", "Z")
    )
    p.add_argument("--out", type=Path)
    p.add_argument("--keep-ink", action="store_true")
    p.set_defaults(
        large=True,
        span=True,
        adaptive=False,
        existing=False,
        polish=False,
        pins=None,
        review=None,
    )
    args = p.parse_args(argv)

    def pick(xyz, mask):
        k, s = select(xyz, mask, args.at)
        print(
            f"Using all {k.sum()} populated band cells as approved. Check that they belong to one sheet."
        )
        return k, s

    try:
        if args.preview:
            if args.out or args.keep_ink or args.stiff or args.zero_aware:
                p.error(
                    "Preview only checks the input. Omit --out, --keep-ink, --stiff and --zero-aware"
                )
            xyz, _, mask = cli._sheet(args.sheet)
            k, _ = pick(xyz, mask)
            if args.volume:
                volume, origin, _, _, approved = cli._approved_ct(args, xyz[k])
                zeros = zero_anchors(volume, origin, approved)
                print(
                    f"Zero CT at approved cells: {zeros}/{len(approved)} ({zeros / len(approved):.1%})."
                )
                if zeros:
                    print(
                        "Check scan, level, crop and missing chunks before fitting. Masked regions can also read as zero."
                    )
        elif not args.volume or not args.out:
            p.error("Provide --volume and --out, or use --preview")
        else:
            print("Experimental span. Inspect the full proposal in CT before use.")
            cli.run(args, select=pick)
    except (ValueError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
