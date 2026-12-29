"""Replay local browser marks onto a matching full tifxyz proposal."""

import argparse
import base64
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import numpy as np

from .channels import add_ink_option
from .cli import _sheet, _write
from .guidance import Plan
from .panel import fingerprint


def load_marks(page, edits):
    """Keep the four-item interface for callers that replay complete fields."""
    data, sites, omitted, use_opposed, isolated, local = _load_marks(page, edits)
    if local:
        raise ValueError("Use merge() to preserve a local single-mark edit")
    if isolated:
        raise ValueError("Use merge() for isolated edits to preserve piece boundaries")
    return data, sites, omitted, use_opposed


def _load_marks(page, edits):
    """Read data only. No scripts are executed and no archive files extracted."""
    if page.stat().st_size > 64_000_000:
        raise ValueError("Unexpected panel size")
    text = page.read_text(encoding="utf8")
    data = json.JSONDecoder().raw_decode(text.split("const data=", 1)[1])[0]
    if fingerprint(data) != data["id"]:
        raise ValueError("The panel geometry or parameters have changed")
    with ZipFile(edits) as pack:
        if pack.getinfo("review.json").file_size > 64_000:
            raise ValueError("Unexpected review size")
        review = json.loads(pack.read("review.json"))
    # Deliberately change the ID for partial exports. Earlier versions must
    # reject them instead of silently filling a region the reviewer omitted.
    partial = "open_indices" in review
    prefix = "partial-v1/" if partial else ""
    isolated = "isolated" in review
    if isolated:
        if review["isolated"] is not True or not partial:
            raise ValueError("Isolation requires a partial export and a true flag")
        prefix += "isolated-v1/"
    # Also fail closed for experimental exports, including partial ones.
    strategy = review.get("strategy", "standard")
    if strategy not in ("standard", "opposed-v1", "local20-v1"):
        raise ValueError("Unknown correction strategy")
    local = strategy == "local20-v1"
    if local:
        prefix += "local20-v1/"
    use_opposed = strategy == "opposed-v1"
    if use_opposed:
        if "rimOffsets" not in data:
            raise ValueError("This panel lacks rim offsets for opposed marks")
        prefix += "opposed-v1/"
    if review["panel_id"] != prefix + data["id"]:
        raise ValueError("This ZIP belongs to another panel")
    if partial and (
        type(review["open_indices"]) is not list or not review["open_indices"]
    ):
        raise ValueError("Invalid empty omission record")
    return (
        data,
        review["sites"],
        review.get("open_indices", []),
        use_opposed,
        isolated,
        local,
    )


def replay(
    xyz,
    meta,
    mask,
    data,
    marks,
    *,
    omitted=(),
    source=False,
    use_opposed=False,
    isolated=False,
    local=False,
):
    """Apply only the original marked displacements to the original targets."""
    r, c = data["offset"]
    h, w = data["h"], data["w"]
    n = len(data["sites"])
    if not (
        0 <= r
        and 0 <= c
        and 0 < h <= 260
        and 0 < w <= 260
        and h * w <= 30000
        and r + h <= xyz.shape[0]
        and c + w <= xyz.shape[1]
        and data["scale"] == meta["scale"]
        and len(marks) == n == 5
    ):
        raise ValueError("Panel and input grid are incompatible")
    win = np.s_[r : r + h, c : c + w]

    def array(key, dtype, *extra):
        b = base64.b64decode(data[key], validate=True)
        return np.frombuffer(b, dtype).reshape(h, w, *extra)

    grid = array("grid", "u1")
    domain = grid != 0
    target = grid == 2
    base = array("xyz", "<f8", 3)
    if not target.any() or (grid > 2).any():
        raise ValueError("Invalid target area")
    if (source or omitted) and not (
        data.get("observedGap") is True and data.get("partialVersion") == 1
    ):
        raise ValueError("Use a current panel for a missing gap, not a retrace")
    fixed = grid == 1 if source else domain
    if not np.array_equal(xyz[win][fixed], base[fixed].astype(xyz.dtype)) or (
        mask is not None and (mask[win][fixed] != 255).any()
    ):
        raise ValueError(
            "Base geometry differs from the panel. Supply the matching input"
        )
    if source and (
        not np.all(xyz[win][target] == -1)
        or (mask is not None and (mask[win][target] != 0).any())
    ):
        raise ValueError(
            "The original gap now contains data. Refusing to replace existing work"
        )
    if isolated and not omitted:
        raise ValueError("Isolation requires a partial export")
    left = np.zeros_like(target)
    for i in omitted:
        if (
            type(i) is not int
            or not 0 <= i < h * w
            or not target.flat[i]
            or left.flat[i]
        ):
            raise ValueError("Invalid or duplicate omitted vertex")
        left.flat[i] = True
    keep = target & ~left
    if left.any() and keep.any():
        from scipy.ndimage import label

        valid = (grid == 1) | keep
        corners = [
            np.s_[dr : h - 1 + dr, dc : w - 1 + dc]
            for dr in range(2)
            for dc in range(2)
        ]
        quads = np.logical_and.reduce([valid[sl] for sl in corners])
        # Two native faces can be connected by a shared corner.
        components, _ = label(quads, structure=np.ones((3, 3)))
        grounded = np.logical_or.reduce([grid[sl] == 1 for sl in corners])
        reachable = quads & np.isin(components, components[grounded])
        attached = np.zeros_like(valid)
        for sl in corners:
            attached[sl] |= reachable
        if (keep & ~attached).any():
            raise ValueError("Isolated fragment without a fixed boundary")
    model = Plan(
        np.array(data["sites"]),
        array("normal", "<f8", 3),
        array("kernel", "<f8", n),
        np.array(data["gram"]),
        np.empty(n),
    )
    ids, moves = [], []
    for i, ((y, x), item) in enumerate(zip(model.sites, marks, strict=True)):
        if (item["row"], item["col"]) != (r + y, c + x) or not target[y, x]:
            raise ValueError("Mismatched review site")
        v = item["shift"]
        if v is not None:
            if left[y, x]:
                raise ValueError("Cannot pin an omitted vertex")
            if (
                type(v) not in (float, int)
                or not -16 <= v <= 16
                or 2 * v != round(2 * v)
            ):
                raise ValueError("Invalid depth step")
            ids.append(i)
            moves.append(v)
    offsets = None
    if use_opposed:
        offsets = array("rimOffsets", "<f8")
        if np.any(offsets[~target] != 0):
            raise ValueError("Rim offsets outside editable region")
    if isolated:
        from .isolated import response as isolated_response

        visible = np.where(left, 0, grid)
        field = isolated_response(model, ids, moves, visible, offsets)
    elif use_opposed:
        from .opposed import response

        field = response(model, ids, moves, offsets)
    else:
        field = model.response(ids, moves)
    if local:
        from .local import taper

        if use_opposed or len(ids) != 1:
            raise ValueError("Local correction requires exactly one depth mark")
        field = taper(field, model.sites[ids[0]])
    if not np.isfinite(field).all() or np.max(np.abs(field)) > 18:
        raise ValueError("Correction exceeds the preview interval")
    update = base[keep] + model.normal[keep] * field[keep, None]
    update = update.astype(xyz.dtype)
    if not (
        np.isfinite(update).all()
        and (update >= data["low"]).all()
        and (update <= data["high"]).all()
        and (update[:, 2] > (data["zoom"] - 1) / 2).all()
    ):
        raise ValueError("Corrected surface outside the CT crop")
    xyz[win][keep] = update
    xyz[win][left] = -1
    if mask is not None:
        mask[win][keep] = 255
        mask[win][left] = 0
    return len(ids), int(keep.sum())


def merge(base, page, edits, out, *, source=False, keep_ink=False):
    if out.exists() or base.resolve() in out.resolve().parents:
        raise ValueError("Use a new folder outside the input sheet")
    data, marks, omitted, use_opposed, isolated, local = _load_marks(page, edits)
    xyz, meta, mask = _sheet(base)
    pins, count = replay(
        xyz,
        meta,
        mask,
        data,
        marks,
        omitted=omitted,
        source=source,
        use_opposed=use_opposed,
        isolated=isolated,
        local=local,
    )
    _write(out, xyz, meta, mask, source=base, keep_ink=keep_ink)
    print(
        f"Wrote {out} with {pins} marked sites, {count} proposed vertices and {len(omitted)} left open"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    start = parser.add_mutually_exclusive_group(required=True)
    start.add_argument(
        "--base", type=Path, help="Complete proposal shown in the editor"
    )
    start.add_argument(
        "--source", type=Path, help="Original tifxyz with the selected gap still empty"
    )
    for option in ("panel", "edits", "out"):
        parser.add_argument("--" + option, type=Path, required=True)
    add_ink_option(parser, "--source or --base")
    args = parser.parse_args(argv)
    try:
        merge(
            args.source or args.base,
            args.panel,
            args.edits,
            args.out,
            source=args.source is not None,
            keep_ink=args.keep_ink,
        )
    except (OSError, KeyError, BadZipFile, ValueError, TypeError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
