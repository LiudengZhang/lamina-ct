"""Replay one depth edit across artificial omission strokes on 89 starting meshes."""

import argparse
import base64
import csv
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.ndimage import label

from benchmark import review_inputs
from lamina import isolated
from lamina.guidance import Plan, plan
from lamina.panel import fingerprint

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results" / "isolation.csv"


def field_case(size):
    """Read the actual kit's plan without running any browser code."""
    with ZipFile(ROOT / "examples" / f"gap_{size}.zip") as z:
        text = z.read(f"gap_{size}.html").decode("utf8")
    data = json.JSONDecoder().raw_decode(text.split("const data=", 1)[1])[0]
    if data["id"] != fingerprint(data) or not data["observedGap"]:
        raise ValueError("Unexpected field panel")

    def array(key, dtype, *extra):
        raw = base64.b64decode(data[key], validate=True)
        return np.frombuffer(raw, dtype).reshape(data["h"], data["w"], *extra)

    grid = array("grid", "u1")
    if np.count_nonzero(grid == 2) != size:
        raise ValueError("Unexpected field target")
    model = Plan(
        np.array(data["sites"]),
        array("normal", "<f8", 3),
        array("kernel", "<f8", 5),
        np.array(data["gram"]),
        np.empty(5),
    )
    return "field", f"pherc0814_gap_{size}", grid, model, data["offset"]


def inputs():
    for size in (893, 1158):
        yield field_case(size)
    for panel, name, q, _, _, known, target, _ in review_inputs.cases():
        # Keep the initial Adaptive proposal. Never score or consult the hidden trace.
        grid = known.astype("u1") + 2 * target.astype("u1")
        yield panel, name, grid, plan(q, known, target), None


def retain(grid, stroke):
    """Keep only editable vertices attached to a fixed vertex by complete quads."""
    h, w = grid.shape
    valid = (grid == 1) | ((grid == 2) & ~stroke)
    corners = [
        np.s_[dr : h - 1 + dr, dc : w - 1 + dc] for dr in (0, 1) for dc in (0, 1)
    ]
    faces = np.logical_and.reduce([valid[c] for c in corners])
    labels, _ = label(faces, structure=np.ones((3, 3)))
    grounded = np.logical_or.reduce([grid[c] == 1 for c in corners])
    attached = faces & np.isin(labels, labels[grounded])
    kept = np.zeros_like(valid)
    for sl in corners:
        kept[sl] |= attached
    return np.where((grid == 1) | kept, grid, 0).astype("u1")


def trial(panel, name, grid, model, origin, axis):
    coord = np.indices(grid.shape)[axis]
    target = grid == 2
    cut = int(np.median(coord[target]))
    stroke = target & (coord == cut)
    visible = retain(grid, stroke)
    kept = visible == 2
    eligible = np.flatnonzero(kept[tuple(model.sites.T)])
    if not eligible.size:
        raise ValueError(f"No supported site on {name}")
    site = int(eligible[0])
    pin = tuple(model.sites[site])
    far = kept & ((coord - cut) * (pin[axis] - cut) < 0)
    if not far.any() or (kept & stroke).any():
        raise ValueError(f"Missing separation on {name}")
    pieces = isolated.components(visible)
    same = pieces == pieces[pin]
    if pieces[pin] == 0 or (same & far).any():
        raise ValueError(f"Expected a separate editable piece on {name}")
    original = model.response([site], [8.0])
    separated = isolated.response(model, [site], [8.0], visible)
    result = {
        "panel": panel,
        "case": name,
        "direction": ("row", "column")[axis],
        "cut_local": cut,
        "cut_full": cut + origin[axis] if origin is not None else "",
        "site": site + 1,
        "pin_r": int(pin[0]),
        "pin_c": int(pin[1]),
        "target": int(target.sum()),
        "stroke": int(stroke.sum()),
        "detached": int((target & ~stroke & ~kept).sum()),
        "kept": int(kept.sum()),
        "far": int(far.sum()),
        "pieces": int(pieces.max()),
        "edited_piece": int(same.sum()),
        "edited_piece_max_delta": float(
            np.max(np.abs(original[same] - separated[same]))
        ),
    }
    for method, field in (("standard", original), ("isolated", separated)):
        if not np.isfinite(field).all() or field.shape != grid.shape:
            raise ValueError(f"Invalid field on {name}")
        rim = float(np.abs(field[grid == 1]).max())
        if rim != 0 or abs(field[pin] - 8.0) > 1e-8:
            raise ValueError(f"Rim or marked site moved unexpectedly on {name}")
        delta = np.abs(field[far])
        result.update(
            {
                f"{method}_over2": int((delta > 2).sum()),
                f"{method}_max": round(float(delta.max()), 6),
                f"{method}_rim_max": rim,
                f"{method}_pin": round(float(field[pin]), 8),
            }
        )
    if not np.array_equal(original[same], separated[same]):
        raise ValueError(f"Changed influence within the marked piece on {name}")
    if np.any(separated[~same] != 0):
        raise ValueError(f"Movement across a complete cut on {name}")
    return result


def summarize(rows):
    groups = {
        "Field": ("field",),
        "Earlier": ("freshA", "freshB", "atlas"),
        "Later squares": ("prospective",),
        "Later irregular": ("eight",),
        "All": ("field", "freshA", "freshB", "atlas", "prospective", "eight"),
    }
    for group, panels in groups.items():
        batch = [r for r in rows if r["panel"] in panels]
        print(
            group,
            len(batch),
            "trials",
            sum(r["kept"] for r in batch),
            "kept",
            sum(r["far"] for r in batch),
            "across cut",
        )
        for method in ("standard", "isolated"):
            values = [r[f"{method}_over2"] for r in batch]
            print(
                method,
                sum(v > 0 for v in values),
                "trials with >2",
                sum(values),
                "vertices >2",
                max(r[f"{method}_max"] for r in batch),
                "max",
            )


def verify(rows):
    with ARCHIVE.open(newline="") as f:
        saved = list(csv.DictReader(f))
    for old, new in zip(saved, rows, strict=True):
        if old.keys() != new.keys():
            raise ValueError("Unexpected ledger fields")
        for key, v in new.items():
            if old[key] == str(v):
                continue
            if key == "standard_max" and abs(float(old[key]) - float(v)) <= 1e-5:
                continue
            raise ValueError(f"Unexpected {key} on {new['case']} {new['direction']}")
    print("All archived rows verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--csv",
        type=Path,
        help="Write to a new path instead of comparing with the archive",
    )
    args = parser.parse_args()
    if args.csv and args.csv.exists():
        parser.error("Use a new output path")
    rows = [trial(*case, d) for case in inputs() for d in (0, 1)]
    keys = {(r["case"], r["direction"]) for r in rows}
    if len(keys) != 178 or len(rows) != 178:
        raise ValueError("Expected two distinct trials on each of 89 gaps")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        verify(rows)
    summarize(rows)


if __name__ == "__main__":
    main()
