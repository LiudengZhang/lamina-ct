"""Replay local browser marks onto a matching full tifxyz proposal."""

import argparse
import base64
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import numpy as np

from .cli import _sheet, _write
from .guidance import Plan
from .panel import fingerprint


def load_marks(page, edits):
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
    if review["panel_id"] != data["id"]:
        raise ValueError("This ZIP belongs to another panel")
    return data, review["sites"]


def replay(xyz, meta, mask, data, marks):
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
    if (
        not target.any()
        or (grid > 2).any()
        or not np.array_equal(xyz[win][domain], base[domain].astype(xyz.dtype))
        or (mask is not None and (mask[win][domain] != 255).any())
    ):
        raise ValueError(
            "Base geometry differs from the panel. Supply the same complete proposal"
        )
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
            if (
                type(v) not in (float, int)
                or not -16 <= v <= 16
                or 2 * v != round(2 * v)
            ):
                raise ValueError("Invalid depth step")
            ids.append(i)
            moves.append(v)
    field = model.response(ids, moves)
    if not np.isfinite(field).all() or np.max(np.abs(field)) > 18:
        raise ValueError("Correction exceeds the preview interval")
    update = base[target] + model.normal[target] * field[target, None]
    update = update.astype(xyz.dtype)
    if not (
        np.isfinite(update).all()
        and (update >= data["low"]).all()
        and (update <= data["high"]).all()
        and (update[:, 2] > (data["zoom"] - 1) / 2).all()
    ):
        raise ValueError("Corrected surface outside the CT crop")
    xyz[win][target] = update
    return len(ids), int(target.sum())


def merge(base, page, edits, out):
    if out.exists() or base.resolve() in out.resolve().parents:
        raise ValueError("Use a new folder outside the input sheet")
    data, marks = load_marks(page, edits)
    xyz, meta, mask = _sheet(base)
    pins, count = replay(xyz, meta, mask, data, marks)
    _write(out, xyz, meta, mask)
    print(f"Wrote {out} with {pins} marked sites and {count} editable vertices")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("base", "panel", "edits", "out"):
        parser.add_argument("--" + option, type=Path, required=True)
    args = parser.parse_args()
    try:
        merge(args.base, args.panel, args.edits, args.out)
    except (OSError, KeyError, BadZipFile, ValueError, TypeError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
