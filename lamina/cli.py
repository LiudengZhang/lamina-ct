"""Trace a target mask from approved vertices on a local ZYX CT volume."""

from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage

from .channels import add_ink_option, check_ink, export_channels
from .chunks import add_chunk_option, open_ct
from .flow import trace
from .support import support, warn_support
from .window import Window


def _read_region(path, shape):
    with Image.open(path) as im:
        mask = np.asarray(im)
    if mask.shape != shape or not np.isin(mask, (0, 1, 255)).all():
        raise ValueError(
            f"{path}: expected a single-channel binary image of shape {shape}"
        )
    return mask != 0


def _sheet(path):
    meta = json.loads((path / "meta.json").read_text())
    scale = np.asarray(meta.get("scale"), dtype=float)
    if (
        meta.get("format", "tifxyz") != "tifxyz"
        or scale.shape != (2,)
        or not (np.isfinite(scale) & (scale > 0)).all()
    ):
        raise ValueError("Expected a tifxyz mesh with two positive scale values")
    q = np.stack([tifffile.imread(path / f"{a}.tif") for a in "xyz"], axis=-1)
    if q.ndim != 3:
        raise ValueError("Expected three matching single-channel coordinate TIFFs")
    # Keep double precision if supplied. Integer channels need floating-point output.
    q = q.astype(np.result_type(q.dtype, np.float32), copy=False)
    optional = path / "mask.tif"
    mask = tifffile.imread(optional) if optional.exists() else None
    if mask is not None and (mask.shape != q.shape[:2] or mask.dtype != np.uint8):
        raise ValueError(
            "Optional mask.tif must be a mesh-sized, single-channel uint8 image"
        )
    return q, meta, mask


def _apply_pins(path, q, known, solve):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = csv.reader(handle)
        if next(rows, None) != ["row", "col", "x", "y", "z"]:
            raise ValueError("Expected CSV header row,col,x,y,z")
        for i, fields in enumerate(rows, 2):
            if len(fields) != 5:
                raise ValueError(f"{path}:{i}: expected five fields")
            r, c = map(int, fields[:2])
            if not (
                0 <= r < solve.shape[0] and 0 <= c < solve.shape[1] and solve[r, c]
            ):
                raise ValueError(
                    f"{path}:{i}: pin must be a unique target cell (zero-based)"
                )
            q[r, c] = tuple(map(float, fields[2:]))
            known[r, c], solve[r, c] = True, False


def _check_xyz(points, origin, shape, label):
    relative = points - origin
    if not (
        np.isfinite(relative).all()
        and (points[:, 2] > 0).all()
        and (relative >= 0).all()
        and (relative <= np.asarray(shape[::-1]) - 1).all()
    ):
        raise ValueError(
            f"{label}: invalid XYZ or outside CT. Check --origin X Y Z and crop bounds"
        )


def _write(path, xyz, meta, mask, *, source=None, keep_ink=False):
    # Match native tifxyz readers when computing the bounds of the saved mesh.
    # Selection of trusted solver inputs remains a separate, stricter check.
    valid = (
        np.isfinite(xyz).all(axis=-1)
        & (xyz[..., :2] >= 0).all(axis=-1)
        & (xyz[..., 2] > 0)
    )
    if mask is not None:
        valid &= mask != 0
    points = xyz[valid]
    meta = dict(
        meta, format="tifxyz", bbox=[points.min(0).tolist(), points.max(0).tolist()]
    )
    meta.setdefault("type", "seg")
    meta.pop("uuid", None)  # This is a new surface.
    for key in ("area", "area_vx2", "area_cm2"):
        meta.pop(key, None)
    path.mkdir(parents=True, exist_ok=False)
    try:
        for i, axis in enumerate("xyz"):
            tifffile.imwrite(path / f"{axis}.tif", xyz[..., i], metadata=None)
        if mask is not None:
            tifffile.imwrite(path / "mask.tif", mask, metadata=None)
        export_channels(source, path, xyz.shape[:2], meta, keep_ink)
        (path / "meta.json").write_text(
            json.dumps(meta, indent=2, allow_nan=False) + "\n"
        )
    except Exception:
        shutil.rmtree(path)
        raise


def _approved_ct(args, anchors):
    origin = np.asarray(args.origin, dtype=np.int64)
    if (origin < 0).any():
        raise ValueError("--origin must be nonnegative")
    volume = open_ct(args)
    if volume.ndim != 3 or volume.dtype.kind not in "uif":
        raise ValueError(
            "Expected a numeric 3D Zarr array in Z,Y,X order, e.g. scan.zarr/0"
        )
    volume = Window(volume)
    # Keep input pins and exported mesh in level-zero voxels. The CT pyramid
    # uses 2x block means at each level, so samples sit at block centres.
    factor = 2**args.level
    offset = (factor - 1) / 2
    approved = (anchors.astype(float) - offset) / factor
    _check_xyz(approved, origin, volume.shape, "Approved cells")
    return volume, origin, factor, offset, approved


def run(args, *, select=None, joint_pins=False):
    keep_ink = getattr(args, "keep_ink", False)
    signal_sites = getattr(args, "signal_sites", False)
    if signal_sites and not args.review:
        raise ValueError("--signal-sites requires --review")
    half_step = getattr(args, "half_step", False)
    if half_step and (args.polish or args.existing):
        raise ValueError(
            "Choose --half-step only for an automatic fit without --polish"
        )
    refine_fit = args.polish or half_step
    if keep_ink and not args.out:
        raise ValueError(
            "--keep-ink requires --out. For review only, use it at merge time."
        )
    if args.existing:
        if getattr(args, "fast", False):
            raise ValueError("--fast requires an automatic fit")
        if not args.review or args.out or args.adaptive or args.polish or args.pins:
            raise ValueError(
                "Use --existing with --review and without --out, --adaptive, --polish or --pins"
            )
    elif not args.out and not getattr(args, "review_only", False):
        raise ValueError("A new --out directory is required")
    out = args.out.resolve() if args.out else None
    if args.review and (
        args.review.exists()
        or args.review.resolve() == out
        or (out and out in args.review.resolve().parents)
    ):
        raise ValueError("--review must be a new file outside the output directory")
    if args.review and any(
        x.resolve() in args.review.resolve().parents for x in (args.volume, args.sheet)
    ):
        raise ValueError("Keep the review outside the inputs")
    if out and (
        out.exists()
        or any(p.resolve() in out.parents for p in (args.sheet, args.volume))
    ):
        raise ValueError(
            "--out must be a new directory outside the input mesh and volume"
        )
    xyz, meta, mask = _sheet(args.sheet)
    if keep_ink:
        # Fail before tracing and before saving a review panel.
        check_ink(args.sheet / "ink.tif", xyz.shape[:2])
    if select is None:
        known = _read_region(args.known, xyz.shape[:2])
        target = _read_region(args.solve, xyz.shape[:2])
    else:
        known, target = select(xyz, mask)
    if not known.any() or not target.any() or (known & target).any():
        raise ValueError("Known and solve masks must be nonempty and disjoint")
    if mask is not None and np.any(mask[known] < 255):
        raise ValueError("A known cell is invalid in mask.tif")
    solve = target.copy()
    if args.pins:
        _apply_pins(args.pins, xyz, known, solve)
    components, count = ndimage.label(known | solve)
    if len(np.unique(components[known])) != count:
        raise ValueError("Each 4-connected target region needs an approved anchor")
    volume, origin, factor, offset, approved = _approved_ct(args, xyz[known])
    if args.review and not solve.any():
        raise ValueError("No remaining cells to review")
    if not solve.any():
        # Every target is a supplied pin. Check it against the original rim.
        window = ndimage.find_objects(known.astype("u1"))[0]
        local = known[window]
        pinned = target[window]
        points = np.full((*local.shape, 3), -1.0)
        points[local] = approved
        warn_support(
            support(points, local & ~pinned, pinned, volume, origin),
            [a.start for a in window],
            "supplied pins",
        )
    else:
        # Never expose the target or any unapproved geometry to the solver.
        # Bound the working mesh even when the input is an entire winding.
        window = ndimage.find_objects((known | solve).astype("u1"))[0]
        window = tuple(slice(max(0, x.start - 8), x.stop + 8) for x in window)
        k, s = known[window], solve[window]
        joint = joint_pins and args.pins is not None and ndimage.label(k)[1] > 1
        seed = np.full((*k.shape, 3), -1.0)
        seed[k] = approved
        if args.existing:
            from .panel import package, save

            if mask is not None and np.any(mask[solve] != 255):
                raise ValueError("Expected a complete input proposal on the target")
            seed[s] = (xyz[solve].astype(float) - offset) / factor
            _check_xyz(seed[s], origin, volume.shape, "Existing proposal")
            data = package(
                seed,
                k,
                s,
                volume,
                origin,
                meta["scale"],
                level=args.level,
                grid_origin=tuple(a.start for a in window),
                title=args.title or args.sheet.name,
                signal_sites=signal_sites,
            )
            warn_support(data["support"], data["offset"], "existing surface")
            save(args.review, data)
            print(f"Wrote {args.review} from the supplied surface")
            return
        solver = trace
        if args.adaptive or args.review or refine_fit:
            from .alternative import trace as solver
        if getattr(args, "large", False):
            if getattr(args, "span", False):
                from .span import trace as tiled_trace
            else:
                from .tiles import trace as tiled_trace

            checks = {}
            options = {}
            if getattr(args, "span", False):
                if args.stiff:
                    options["stiff"] = True
                elif getattr(args, "zero_aware", False):
                    options["zero_aware"] = True
            prediction = tiled_trace(
                seed, k, s, volume, origin, checks=checks, **options
            )
            if options.get("zero_aware"):
                print(f"Zero CT at {checks['zero_anchors']}/{k.sum()} approved cells.")
                if checks["masked"]:
                    print(
                        "Zero-aware phase fit. Unlit areas rely on geometry and can cross layers. Check scan coverage before using this copy."
                    )
                else:
                    print("Below the 10% zero threshold. Used the default fit.")
            warn_support(checks, [a.start for a in window], "initial fit")
        elif getattr(args, "fast", False):
            from .fast import trace as fast_trace

            prediction = fast_trace(
                seed,
                k,
                s,
                volume,
                origin,
                adaptive=bool(args.adaptive or args.review or refine_fit),
            )
        elif joint:
            # A detached XYZ point has no local orientation for a moving front.
            # Fit it with the approved strip from the very first iteration.
            prediction = trace(seed, k, s, volume, origin, march=False)
        else:
            prediction = solver(seed, k, s, volume, origin)
        if refine_fit:
            from .polish import refine

            # Match the float32 handoff used for scoring, without rounding the approved input.
            start = prediction.copy()
            start[s] = start[s].astype("f4")
            prediction = refine(start, k, s, volume, origin)
            if half_step:
                from .halfstep import midpoint

                prediction[s] = midpoint(start[s], prediction[s])
        _check_xyz(prediction[s], origin, volume.shape, "Predicted cells")
        if getattr(args, "bridge", False):
            from .support import warn_bridge

            complete = args.size == 80 and not args.pins and not args.follow_edge
            if args.balance_bridge or args.cross_bridge:
                from .sections import balance, lines
                from .support import _sample

                prediction[s] = prediction[s].astype("f4")
                before = _sample(prediction, k, s, volume, origin)
                print("Before balancing")
                shifts = warn_bridge(
                    prediction,
                    k,
                    s,
                    volume,
                    origin,
                    [a.start for a in window],
                    direction=args.direction,
                    sampled=before,
                )
                extra = None
                if args.cross_bridge:
                    from .transverse import correction

                    extra = correction(lines(before[1], k, s, args.direction))
                    print(
                        "Transverse refinement enabled. A misplaced strip can increase errors."
                    )
                prediction = balance(
                    prediction, k, s, shifts, args.direction, extra=extra
                )
                _check_xyz(prediction[s], origin, volume.shape, "Balanced bridge")
                print("Balanced bridge. Verify both strips before use.")
            warn_bridge(
                prediction,
                k,
                s,
                volume,
                origin,
                [a.start for a in window],
                direction=args.direction if complete else None,
                sections=args.sections,
            )
        # For an explicit redo only, keep the old proposal for display AFTER fitting.
        previous = None
        if args.review and getattr(args, "compare_input", False):
            previous = seed.copy()
            previous[s] = (xyz[solve].astype(float) - offset) / factor
            _check_xyz(previous[s], origin, volume.shape, "Old trace")
        native_gap = args.review and getattr(args, "compare_input", None) is False
        if native_gap:
            from .flow import init

            previous = init(seed, k, s)
        xyz[solve] = prediction[s] * factor + offset
        _check_xyz(
            (xyz[solve] - offset) / factor, origin, volume.shape, "Exported cells"
        )
        if joint or getattr(args, "bridge", False) or getattr(args, "large", False):
            from .bends import warn

            warn(xyz[window], k | s, [a.start for a in window], touching=s)
        if args.review:
            from .panel import package, save

            view = package(
                prediction,
                k,
                s,
                volume,
                origin,
                meta["scale"],
                level=args.level,
                grid_origin=tuple(a.start for a in window),
                title=args.title or args.sheet.name,
                signal_sites=signal_sites,
                previous=previous,
            )
            if native_gap:
                view["observedGap"] = True
                view["partialVersion"] = 1
            warn_support(view["support"], view["offset"])
            save(args.review, view)
            if out is None:
                print(
                    f"Wrote {args.review} only. Use lamina.merge --source with the original gap."
                )
                return
        elif not getattr(args, "bridge", False) and not getattr(args, "large", False):
            warn_support(
                support(prediction, k, s, volume, origin), [a.start for a in window]
            )
    if mask is not None:
        mask[target] = 255
    if getattr(args, "span", False):
        import hashlib

        from .stretch import warning

        message = warning(xyz[solve], args.at)
        if message:
            print(message)
            if not args.stiff and not checks.get("masked"):
                print(
                    "For a second fit, use --stiff with the original input and a new --out. Compare both in CT."
                )
        digest = hashlib.sha256(np.packbits(known).tobytes())
        digest.update(xyz[known].astype("<f8").tobytes())
        meta["lamina_last_span"] = {
            "method": "span-half-stiff-v1" if args.stiff else "span-half-v1",
            "phase_bend": 12 if args.stiff else 6,
            "top_left_rc": list(args.at),
            "side": 160,
            "band": 20,
            "known": int(known.sum()),
            "anchors_sha256": digest.hexdigest(),
            "level": args.level,
            "origin_xyz": list(args.origin),
        }
        if getattr(args, "zero_aware", False):
            info = meta["lamina_last_span"]
            info.update(zero_aware_requested=True, zero_anchors=checks["zero_anchors"])
            if checks["masked"]:
                info["method"] = "span-half-zero-aware-v1"
    _write(out, xyz, meta, mask, source=args.sheet, keep_ink=keep_ink)
    print(
        f"Wrote {out} ({int(solve.sum())} traced, {int((target & known).sum())} pinned)"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m lamina", description=__doc__)
    parser.add_argument(
        "--sheet", type=Path, required=True, help="Input tifxyz directory"
    )
    parser.add_argument(
        "--known", type=Path, required=True, help="Binary image of approved cells"
    )
    parser.add_argument(
        "--solve", type=Path, required=True, help="Binary image of target cells"
    )
    parser.add_argument(
        "--volume", type=Path, required=True, help="Path to a local ZYX Zarr array"
    )
    parser.add_argument(
        "--level",
        type=int,
        default=0,
        choices=range(5),
        help="Level of a 2x mean-pooled CT pyramid. Mesh and pins use level-zero XYZ.",
    )
    parser.add_argument(
        "--origin",
        type=int,
        nargs=3,
        default=(0, 0, 0),
        metavar=("X", "Y", "Z"),
        help="XYZ of the first crop voxel in the selected CT level (default 0 0 0)",
    )
    parser.add_argument(
        "--pins",
        type=Path,
        help="Optional target anchors, CSV row,col,x,y,z (zero-based)",
    )
    parser.add_argument(
        "--existing",
        action="store_true",
        help="Edit a complete third-party proposal directly, without automatic repair",
    )
    parser.add_argument("--title", help="Display label for the standalone editor")
    parser.add_argument("--out", type=Path, help="New output tifxyz directory")
    add_chunk_option(parser)
    add_ink_option(parser)
    parser.add_argument(
        "--half-step",
        action="store_true",
        help="Apply half the residual CT update to Adaptive (experimental)",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Reuse phase samples and the tangent solve for enclosed gaps",
    )
    parser.add_argument(
        "--polish",
        action="store_true",
        help="Apply one residual CT registration step after Adaptive for an enclosed gap",
    )
    parser.add_argument(
        "--adaptive",
        action="store_true",
        help="Estimate smoothing strength from the approved rim of a closed gap",
    )
    parser.add_argument(
        "--signal-sites",
        action="store_true",
        help="Try to move weak-signal review sites to nearby CT evidence (requires --review)",
    )
    parser.add_argument(
        "--review",
        type=Path,
        help="Generate a standalone HTML editor for one local patch (implies --adaptive)",
    )
    try:
        run(parser.parse_args(argv))
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        parser.error(str(exc))
