"""Extend a strip or bridge two approved boundaries in one tifxyz grid."""

import argparse
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_dilation

from . import cli
from .channels import add_ink_option
from .chunks import add_chunk_option
from .repair import classify


def outward(grid, direction):
    """View lines of travel as rows, with the approved strip to the left."""
    if direction in ("up", "down"):
        grid = grid.T
    return grid[:, ::-1] if direction in ("left", "up") else grid


FAR_WIDTH = 8
DIRECTIONS = ("right", "left", "down", "up")


def _counts(grid, width, axis):
    """Rolling counts without a window-size expansion of the mesh."""
    lines = grid if axis == 1 else grid.T
    prefix = np.pad(lines.cumsum(axis=1, dtype=np.int32), ((0, 0), (1, 0)))
    result = prefix[:, width:] - prefix[:, :-width]
    return result if axis == 1 else result.T


def _windows(valid, blank, size, strip, follow, bridge=False):
    """Each line must have a fixed prefix, then uninterrupted unused grid."""
    h, w = valid.shape
    if w < strip + size + (FAR_WIDTH if bridge else 0) or h < size:
        return
    ready = _counts(valid, strip, 1)[:, :-size] == strip
    missing = _counts(blank[:, strip:], size, 1)
    if follow:
        # Reject ambiguous masks and any transition from blank back to occupied.
        wrong = ~(valid[:, strip:] | blank[:, strip:])
        wrong[:, 1:] |= blank[:, strip:-1] & valid[:, strip + 1 :]
        # A transition from the last strip cell is already impossible.
        ready &= _counts(wrong, size, 1) == 0
        ready &= blank[:, strip + size - 1 :]
    else:
        ready &= missing == size
    if bridge:
        # Only list complete opposing strips. select() still checks side contacts.
        far = _counts(valid[:, strip + size :], FAR_WIDTH, 1)
        ready = ready[:, : far.shape[1]] & (far == FAR_WIDTH)
    else:
        ready[:, :-1] &= blank[:, strip + size :]
    rr, cc = np.nonzero(_counts(ready, size, 0) == size)
    areas = _counts(missing, size, 0)[rr, cc]
    for r, c, area in zip(rr, cc, areas, strict=True):
        yield int(area), int(r), int(c) + strip


def suggestions(xyz, mask, size, strip, follow=False, limit=5, *, bridge=False):
    """Suggest disjoint squares by blank area, without inferring sheet quality."""
    valid, missing = classify(xyz, mask)
    options = []
    for index, side in enumerate(DIRECTIONS):
        v, m = outward(valid, side), outward(missing, side)
        for area, r, c in _windows(v, m, size, strip, follow, bridge):
            if side in ("left", "up"):
                c = v.shape[1] - c - size
            if side in ("down", "up"):
                r, c = c, r
            options.append((-area, r, c, index))
    chosen = []
    for neg, r, c, index in sorted(options):
        if any(abs(r - y) < size and abs(c - x) < size for y, x in chosen):
            continue
        # Validate just the local selection plus one neighbor all around.
        d = strip + 1
        a, b = max(0, r - d), max(0, c - d)
        region = np.s_[a : r + size + d, b : c + size + d]
        side = DIRECTIONS[index]
        try:
            select(
                xyz[region],
                None if mask is None else mask[region],
                (r - a, c - b),
                side,
                size,
                strip,
                follow=follow,
                quiet=True,
                bridge=bridge,
            )
        except ValueError:
            continue
        chosen.append((r, c))
        yield r, c, side, -neg
        if len(chosen) == limit:
            break


def select(
    xyz, mask, at, direction, size, strip, *, follow=False, quiet=False, bridge=False
):
    """Return the only approved and writable cells. Never infer approval from proximity."""
    if size not in (40, 80) or strip not in (40, 64):
        raise ValueError("Use a 40 or 80 cell square and a 40 or 64 cell strip")
    r, c = at

    def bounds(side, width):
        return {
            "right": (r, r + size, c - width, c),
            "left": (r, r + size, c + size, c + size + width),
            "down": (r - width, r, c, c + size),
            "up": (r + size, r + size + width, c, c + size),
        }[side]

    if direction not in DIRECTIONS:
        raise ValueError("Use a direction in the mesh grid")
    a, b, x, y = bounds(direction, strip)
    h, w = xyz.shape[:2]
    if min(a, x, r, c) < 0 or max(b, r + size) > h or max(y, c + size) > w:
        raise ValueError(
            "Approved strip and target must both fit within the input grid"
        )
    valid, missing = classify(xyz, mask)
    known = np.zeros_like(valid)
    known[a:b, x:y] = True
    if bridge:
        opposite = {"right": "left", "left": "right", "up": "down", "down": "up"}
        u, v, i, j = bounds(opposite[direction], FAR_WIDTH)
        if min(u, i) < 0 or v > h or j > w or not valid[u:v, i:j].all():
            raise ValueError(
                "Bridge requires eight complete approved cells beyond every line"
            )
        known[u:v, i:j] = True
    target = np.zeros_like(valid)
    target[r : r + size, c : c + size] = True
    if not valid[known].all():
        raise ValueError("The approved strip has missing or excluded vertices")
    if follow:
        if not (valid | missing)[target].all():
            raise ValueError("The square contains excluded or ambiguous vertices")
        blank = outward(missing[r : r + size, c : c + size], direction)
        if not blank[:, -1].all() or (blank[:, :-1] & ~blank[:, 1:]).any():
            raise ValueError(
                "Each line must end in blanks with no island beyond the edge"
            )
        known |= target & valid
        target &= missing
    if not missing[target].all():
        raise ValueError(
            "Every target must be blank (-1 in XYZ and zero in an optional mask)"
        )
    if not missing[binary_dilation(target) & ~target & ~known].all():
        raise ValueError(
            "An unapproved neighbor touches the extension. Check the boundary or use explicit masks"
        )
    if bridge:
        region = np.s_[min(a, u) : max(b, v), min(x, i) : max(y, j)]
    else:
        region = np.s_[min(r, a) : max(b, r + size), min(c, x) : max(y, c + size)]
    fixed = known[region]
    patch = np.where(fixed[..., None], xyz[region], 0).astype(float)
    steps = np.concatenate(
        [
            np.linalg.norm(np.diff(patch, axis=0)[fixed[1:] & fixed[:-1]], axis=-1),
            np.linalg.norm(
                np.diff(patch, axis=1)[fixed[:, 1:] & fixed[:, :-1]], axis=-1
            ),
        ]
    )
    if steps.min() <= 0 or steps.max() > 4 * np.median(steps):
        raise ValueError(
            "The strip has duplicate neighbors or an abrupt jump. Inspect it before extending"
        )
    if bridge:
        # Reject obviously incompatible coordinate frames before accessing CT.
        aligned = np.stack(
            [outward(patch[..., d], direction) for d in range(3)], axis=-1
        )
        span = np.linalg.norm(aligned[:, strip - 1] - aligned[:, strip + size], axis=-1)
        if np.any(span > 1.5 * (size + 1) * np.median(steps)):
            raise ValueError(
                "Opposite strip too far away. Check grid alignment and XYZ units"
            )
    if not quiet:
        if bridge:
            print(
                f"Opposite strip rows [{u}, {v}) cols [{i}, {j}). "
                "Verify both sides in CT. A smooth bridge can join different layers."
            )
        print(
            f"Approved rows [{a}, {b}) cols [{x}, {y}). "
            f"Extend {direction} into rows [{r}, {r + size}) cols [{c}, {c + size}). "
            f"Keep {size * size - int(target.sum())} approved vertices inside the square. Trace {int(target.sum())} blanks."
        )
    return known, target


def far_sites(at, direction, size):
    """Grid locations only. Each XYZ still has to be independently verified."""
    r, c = at
    for i in (size // 2, size // 8, size - 1 - size // 8):
        if direction in ("right", "left"):
            yield r + i, c + (size - 1 if direction == "right" else 0)
        else:
            yield r + (size - 1 if direction == "down" else 0), c + i


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lamina.extend", description=__doc__)
    ap.add_argument(
        "--sheet", type=Path, required=True, help="Original tifxyz directory"
    )
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--list",
        action="store_true",
        help="List up to five target squares without CT or writes",
    )
    mode.add_argument(
        "--at",
        type=int,
        nargs=2,
        metavar=("ROW", "COL"),
        help="Top left of the extension square, zero-based in every direction",
    )
    ap.add_argument(
        "--direction",
        choices=DIRECTIONS,
        help="Direction of travel from the approved strip, in mesh indices",
    )
    ap.add_argument(
        "--size",
        type=int,
        choices=(40, 80),
        required=True,
        help="Side of the extension square in grid cells",
    )
    ap.add_argument(
        "--strip",
        type=int,
        choices=(40, 64),
        required=True,
        help="Depth of the strip you approve",
    )
    ap.add_argument(
        "--bridge",
        action="store_true",
        help="Also approve the eight cells directly beyond each target line on the same registered sheet",
    )
    ap.add_argument(
        "--follow-edge",
        action="store_true",
        help="Also approve and retain the populated prefix of each line in the square",
    )
    ap.add_argument(
        "--preview",
        action="store_true",
        help="Check the selection without CT or writes",
    )
    ap.add_argument("--volume", type=Path, help="Local ZYX Zarr array")
    ap.add_argument("--level", type=int, choices=range(5), default=0)
    ap.add_argument(
        "--origin", type=int, nargs=3, default=(0, 0, 0), metavar=("X", "Y", "Z")
    )
    ap.add_argument("--out", type=Path, help="New tifxyz directory")
    ap.add_argument(
        "--pins",
        type=Path,
        help="CSV of verified target cells (row,col,x,y,z), XYZ in level-zero voxels",
    )
    ap.add_argument(
        "--sections",
        type=Path,
        metavar="NEW.png",
        help="Save three CT sections for an unpinned 80-cell bridge",
    )
    refine = ap.add_mutually_exclusive_group()
    refine.add_argument(
        "--cross-bridge",
        action="store_true",
        help="Balance and refine across rows on a full 80-cell bridge",
    )
    refine.add_argument(
        "--balance-bridge",
        action="store_true",
        help="Try a bounded two-sided CT correction on a full 80-cell bridge",
    )
    add_chunk_option(ap)
    add_ink_option(ap)
    args = ap.parse_args(argv)

    if (args.sections or args.balance_bridge or args.cross_bridge) and (
        not args.bridge
        or args.size != 80
        or args.follow_edge
        or args.pins
        or not args.out
        or not args.volume
        or args.list
        or args.preview
    ):
        ap.error(
            "--sections, --balance-bridge and --cross-bridge require an 80-cell --bridge fit without pins or --follow-edge"
        )
    if args.sections:
        path = args.sections.resolve()
        if (
            path.suffix.lower() != ".png"
            or args.sections.is_symlink()
            or path.exists()
            or not path.parent.is_dir()
            or any(
                path == root.resolve() or root.resolve() in path.parents
                for root in (args.sheet, args.volume, args.out)
            )
        ):
            ap.error(
                "Choose a new PNG in an existing directory outside inputs and output mesh"
            )

    def pick(xyz, mask):
        return select(
            xyz,
            mask,
            args.at,
            args.direction,
            args.size,
            args.strip,
            follow=args.follow_edge,
            bridge=args.bridge,
        )

    try:
        if args.list:
            if args.direction or args.out or args.keep_ink or args.preview or args.pins:
                ap.error("Use --list without a direction, pins, preview or output")
            xyz, _, mask = cli._sheet(args.sheet)
            found = 0
            for r, c, side, n in suggestions(
                xyz, mask, args.size, args.strip, args.follow_edge, bridge=args.bridge
            ):
                extra = " --follow-edge" if args.follow_edge else ""
                if args.bridge:
                    extra += " --bridge"
                print(
                    f"--at {r} {c} --direction {side} --size {args.size} --strip {args.strip}{extra}   ({n} blanks)"
                )
                found += 1
            if not found:
                print("No eligible edge in the existing grid")
            return
        if not args.direction:
            ap.error("Choose --direction for --at")
        if not args.bridge:
            print(
                "Experimental one-sided extension. This extrapolation is unverified. "
                "Errors may grow with distance. Inspect the first 20 cells from "
                "the approved edge in CT before checking the rest."
            )
        if args.preview:
            if args.out or args.keep_ink:
                ap.error("Omit --out and --keep-ink for a preview")
            xyz, _, mask = cli._sheet(args.sheet)
            known, target = pick(xyz, mask)
            if args.pins:
                solve = target.copy()
                cli._apply_pins(args.pins, xyz, known, solve)
                points = xyz[target & known]
                if not (
                    np.isfinite(points).all()
                    and (points[:, :2] >= 0).all()
                    and (points[:, 2] > 0).all()
                ):
                    raise ValueError("Invalid level-zero pin coordinates")
                print(
                    f"CSV pin count {len(points)}. Volume bounds are checked at fit time."
                )
            elif not args.bridge:
                sites = list(far_sites(args.at, args.direction, args.size))
                print(
                    f"Optional far-edge checks (row, col) {sites}. Supply only verified XYZ."
                )
            return
        if not args.volume or not args.out:
            ap.error("Supply --volume and --out or use --preview")
        args.review = None
        args.existing = args.polish = args.adaptive = False
        cli.run(args, select=pick, joint_pins=True)
    except (ValueError, OSError, KeyError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
