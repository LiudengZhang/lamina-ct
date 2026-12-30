"""Fill one enclosed gap or retrace an explicit square without drawing PNG masks."""

import argparse
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from . import cli
from .channels import add_ink_option
from .chunks import add_chunk_option

RIM = 15
MAX_SIDE = 80
LARGE_SIDE = 160


class BrokenRim(ValueError):
    """An apparently populated collar contains a large coordinate jump."""


def classify(xyz, mask):
    """Unknown conventions, excluded points and conflicting flags stay off limits."""
    missing = np.all(xyz == -1, axis=2)
    valid = np.isfinite(xyz).all(axis=2)
    valid &= (xyz[..., 0] >= 0) & (xyz[..., 1] >= 0) & (xyz[..., 2] > 0)
    if mask is not None:
        valid &= mask == 255
        missing &= mask == 0
    return valid, missing


def nearest(xyz, valid, point):
    """Match global level-zero XYZ to a unique local chart neighborhood."""
    point = np.asarray(point, dtype=float)
    if not np.isfinite(point).all() or (point < 0).any() or not valid.any():
        raise ValueError("Use finite nonnegative XYZ on a populated mesh")
    dist = np.full(valid.shape, np.inf)
    for start in range(0, len(valid), 128):
        sl = slice(start, start + 128)
        m = valid[sl]
        dist[sl][m] = np.linalg.norm(xyz[sl][m] - point, axis=1)
    r, c = np.unravel_index(dist.argmin(), dist.shape)
    best = dist[r, c]
    if not np.isfinite(best) or np.count_nonzero(dist <= best + 1e-6) != 1:
        raise ValueError("Ambiguous XYZ match. Specify a verified --at ROW COL")
    if not (0 < r < len(valid) - 1 and 0 < c < valid.shape[1] - 1):
        raise ValueError("Nearest vertex is on the grid edge")
    local = np.s_[r - 1 : r + 2, c - 1 : c + 2]
    if not valid[local].all():
        raise ValueError("Nearest vertex lacks a complete neighborhood")
    patch = xyz[local].astype(float)
    neighbors = patch[[0, 2, 1, 1], [1, 1, 0, 2]]
    pitch = np.median(np.linalg.norm(neighbors - patch[1, 1], axis=1))
    if pitch <= 0 or best > 2 * pitch:
        raise ValueError("XYZ exceeds two local mesh steps. Check the level-zero frame")
    dist[local] = np.inf
    if dist.min() <= best + pitch / 2:
        raise ValueError("Ambiguous nearby sheet. Specify a verified --at ROW COL")
    print(f"Nearest vertex --at {r} {c}, distance {best:.3f} level-zero voxels")
    return r, c


def window(xyz, valid, rows, cols, target, *, redo=False, max_side=MAX_SIDE):
    """Require a complete rectangle, including the collar and any internal islands."""
    if max(rows.stop - rows.start, cols.stop - cols.start) > max_side:
        raise ValueError(f"Target exceeds {max_side} vertices along one dimension")
    if any(
        a.start < RIM or a.stop + RIM > n for a, n in zip((rows, cols), valid.shape)
    ):
        raise ValueError(f"Too close to grid edge for a complete {RIM}-cell rim")
    region = np.s_[
        rows.start - RIM : rows.stop + RIM, cols.start - RIM : cols.stop + RIM
    ]
    if np.count_nonzero(~valid[region]) != (0 if redo else target.sum()):
        raise ValueError("Incomplete rim or another invalid vertex in the rectangle")

    # A complete grid can still have a seam between two distant physical layers.
    # Inspect only fixed edges. Old values inside a redo are excluded.
    fixed = np.ones(valid[region].shape, dtype=bool)
    fixed[RIM:-RIM, RIM:-RIM] = ~target
    q = np.where(fixed[..., None], xyz[region], 0).astype(float)
    steps = np.concatenate(
        [
            np.linalg.norm(np.diff(q, axis=0)[fixed[1:] & fixed[:-1]], axis=1),
            np.linalg.norm(np.diff(q, axis=1)[fixed[:, 1:] & fixed[:, :-1]], axis=1),
        ]
    )
    typical, largest = np.median(steps), steps.max()
    if typical <= 0 or largest > 4 * typical:
        raise BrokenRim(
            f"Discontinuous rim (longest {largest:.2f}, median {typical:.2f} "
            "level-zero voxels). Inspect the original surface"
        )
    return region


def describe(center, rows, cols, size, extra=""):
    print(
        f"--at {center[0]} {center[1]}   {size} vertices   "
        f"rows [{rows.start}, {rows.stop})   cols [{cols.start}, {cols.stop}){extra}"
    )


def list_gaps(xyz, valid, missing, *, max_side=MAX_SIDE):
    labels, _ = ndimage.label(missing)
    count = 0
    for index, (rows, cols) in enumerate(ndimage.find_objects(labels), start=1):
        if max(rows.stop - rows.start, cols.stop - cols.start) > max_side:
            continue
        target = labels[rows, cols] == index
        r, c = np.unravel_index(target.argmax(), target.shape)
        row, col = rows.start + r, cols.start + c
        try:
            window(xyz, valid, rows, cols, target, max_side=max_side)
        except BrokenRim as exc:
            print(f"Skipped ({row}, {col}), {target.sum()} vertices. {exc}")
            continue
        except ValueError:
            continue
        x, y, z = xyz[row - 1, col]
        hint = f"   upper rim XYZ {x:.2f} {y:.2f} {z:.2f}"
        describe((row, col), rows, cols, target.sum(), hint)
        count += 1
    unit = "gap" if count == 1 else "gaps"
    print(f"{count} eligible {unit} with a complete {RIM}-cell rim")


def select(xyz, valid, missing, center, redo=None, *, max_side=MAX_SIDE):
    """Return Boolean known and target grids for one conservative selection."""
    r, c = center
    h, w = valid.shape
    if not (0 <= r < h and 0 <= c < w):
        raise ValueError("Use zero-based row and column inside the mesh")
    if redo is not None:
        if not 3 <= redo <= max_side:
            raise ValueError(f"Choose --redo between 3 and {max_side}")
        top, left = r - redo // 2, c - redo // 2
        rows, cols = slice(top, top + redo), slice(left, left + redo)
        if (
            top < 0
            or left < 0
            or rows.stop > h
            or cols.stop > w
            or not valid[rows, cols].all()
        ):
            raise ValueError("--redo requires a fully valid square inside the mesh")
        target = np.ones((redo, redo), dtype=bool)
        region = window(xyz, valid, rows, cols, target, redo=True, max_side=max_side)
    else:
        if not missing[r, c]:
            raise ValueError(
                "Select a missing vertex from --list or explicitly use --redo N"
            )
        # An eligible gap fits strictly inside this box, even at its extreme seed.
        top, left = max(0, r - max_side), max(0, c - max_side)
        labels, _ = ndimage.label(
            missing[top : r + max_side + 1, left : c + max_side + 1]
        )
        seed = labels[r - top, c - left]
        a, b = ndimage.find_objects(labels)[seed - 1]
        rows = slice(top + a.start, top + a.stop)
        cols = slice(left + b.start, left + b.stop)
        target = labels[a, b] == seed
        region = window(xyz, valid, rows, cols, target, max_side=max_side)
    describe(center, rows, cols, int(target.sum()))
    known, solve = np.zeros_like(valid), np.zeros_like(valid)
    solve[rows, cols] = target
    known[region] = ~solve[region]
    return known, solve


def prepare(args):
    xyz, _, mask = cli._sheet(args.sheet)
    valid, missing = classify(xyz, mask)
    limit = LARGE_SIDE if getattr(args, "large", False) else MAX_SIDE
    if args.list:
        list_gaps(xyz, valid, missing, max_side=limit)
        return
    center = args.at if args.at is not None else nearest(xyz, valid, args.xyz)
    known, solve = select(xyz, valid, missing, center, args.redo, max_side=limit)
    if getattr(args, "large", False):
        from .bends import warn

        region = ndimage.find_objects((known | solve).astype("u1"))[0]
        warn(xyz[region], known[region], [a.start for a in region])
    if args.redo is not None:
        x, y, z = xyz[tuple(center)]
        print(f"Replacing a valid square on a copy. Center XYZ {x:.2f} {y:.2f} {z:.2f}")
    else:
        print("An untraced area could be a real tear. Inspect the CT before accepting.")
    if args.review and solve.sum() < 5:
        raise ValueError("Review needs at least five editable vertices. Omit --review")
    print(
        f"Fixed {known.sum()} input vertices. Confirm this rim follows the intended sheet."
    )
    return known, solve


def run(args):
    if getattr(args, "large", False) and any(
        getattr(args, key, False)
        for key in ("fast", "half_step", "polish", "review", "signal_sites")
    ):
        raise ValueError(
            "--large has a fixed automatic fit. Omit --fast, --half-step, --polish and review options"
        )
    if getattr(args, "signal_sites", False) and not args.review:
        raise ValueError("--signal-sites requires --review")
    if args.list and (args.redo is not None or args.preview):
        raise ValueError("Use --list by itself with --sheet")
    if args.xyz is not None and args.redo is None:
        raise ValueError("Use --xyz with --redo N. Select a missing vertex with --at")
    if args.list or args.preview:
        if getattr(args, "keep_ink", False):
            raise ValueError("--keep-ink requires a repair with --out")
        if args.out or args.review:
            raise ValueError("Omit --out and --review in inspection mode")
        prepare(args)
        return
    args.review_only = bool(args.review and not args.out and args.redo is None)
    if not args.volume or not (args.out or args.review_only):
        raise ValueError(
            "Supply --volume and --out for a repair. A missing gap also accepts --review alone with --volume."
        )
    known, solve = prepare(args)
    # The public CLI reads the original full sheet for output. The solver sees
    # only approved coordinates. A redo may show the old trace after the fit.
    with tempfile.TemporaryDirectory() as tmp:
        args.known, args.solve = Path(tmp) / "known.png", Path(tmp) / "area.png"
        for path, grid in ((args.known, known), (args.solve, solve)):
            Image.fromarray(grid.astype("u1") * 255).save(path)
        del known, solve
        args.compare_input = bool(args.redo and args.review)
        args.adaptive, args.existing, args.pins = True, False, None
        cli.run(args)


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m lamina.repair", description=__doc__)
    p.add_argument("--sheet", type=Path, required=True, help="Input tifxyz directory")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--list", action="store_true", help="Show eligible gaps without reading CT"
    )
    group.add_argument(
        "--at", type=int, nargs=2, metavar=("ROW", "COL"), help="Zero-based mesh vertex"
    )
    group.add_argument(
        "--xyz",
        type=float,
        nargs=3,
        metavar=("X", "Y", "Z"),
        help="Level-zero CT center for --redo",
    )
    p.add_argument(
        "--redo",
        type=int,
        metavar="N",
        help="Retrace an existing N by N square on a copy",
    )
    p.add_argument(
        "--preview", action="store_true", help="Show selection without CT or writes"
    )
    p.add_argument("--volume", type=Path, help="Local ZYX Zarr array")
    p.add_argument(
        "--level", type=int, choices=range(5), default=0, help="2x pyramid level"
    )
    p.add_argument(
        "--origin",
        type=int,
        nargs=3,
        default=(0, 0, 0),
        metavar=("X", "Y", "Z"),
        help="Crop origin at selected level",
    )
    p.add_argument("--out", type=Path, help="New tifxyz directory")
    add_chunk_option(p)
    add_ink_option(p)
    p.add_argument(
        "--large",
        action="store_true",
        help="Allow up to 160 cells per side with tiled V1 and half a registration step (no HTML review)",
    )
    p.add_argument(
        "--half-step",
        action="store_true",
        help="Apply half the residual CT update to Adaptive (experimental)",
    )
    p.add_argument(
        "--fast",
        action="store_true",
        help="Reuse phase samples and the tangent solve for enclosed gaps",
    )
    p.add_argument(
        "--signal-sites",
        action="store_true",
        help="Try to move weak-signal review sites to nearby CT evidence (requires --review)",
    )
    p.add_argument(
        "--review",
        type=Path,
        help="New offline HTML editor. For empty gaps you may omit --out and merge later with --source",
    )
    p.add_argument("--title", help="Display label in the editor")
    p.add_argument(
        "--polish",
        action="store_true",
        help="Add one experimental CT registration step",
    )
    try:
        run(p.parse_args(argv))
    except (ValueError, OSError, KeyError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
