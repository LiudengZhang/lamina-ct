"""Build a separate, follow-up series of 40-cell holes with 15-cell collars.

Draw uniformly from every still-eligible 70x70 chart origin, excluding all
five original blocks and every previously drawn window on the same grid.
All placements are fixed before fetching CT or making predictions. Physical
CT crops may overlap because of padding and neighbouring turns.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import build_holdouts as original
import numpy as np
from scipy import ndimage

SEED = 2026122902
WIDTH = 15
HOLE = 40
SIZE = HOLE + 2 * WIDTH


def locations(xyz, spec):
    valid = (xyz > 0).all(2)
    first_size = max(spec["sides"]) + 2 * 40 + 24
    old = original.place_blocks(
        valid, first_size, 5, np.random.default_rng(original.SEED)
    )
    if len(old) != 5:
        raise RuntimeError("Could not reproduce the initial five sites")
    ok = ndimage.binary_erosion(valid, iterations=2)
    for r, c in old:
        ok[r : r + first_size, c : c + first_size] = False
    # Each eligible origin's entire 70 x 70 input is a valid trace.
    ii = np.pad(ok.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    s = SIZE
    count = ii[s:, s:] - ii[s:, :-s] - ii[:-s, s:] + ii[:-s, :-s]
    available = count == s * s
    rng = np.random.default_rng(SEED)
    selected = []
    for _ in range(12):
        candidates = np.flatnonzero(available)
        if not candidates.size:
            break
        idx = rng.choice(candidates)
        r, c = map(int, np.unravel_index(idx, available.shape))
        selected.append([r, c])
        available[max(0, r - s + 1) : r + s, max(0, c - s + 1) : c + s] = False
    return {"excluded_side": first_size, "excluded_origins": old, "origins": selected}


def pin(out):
    manifest = {
        "seed": SEED,
        "hole": HOLE,
        "ring": WIDTH,
        "extent": SIZE,
        "scrolls": {},
    }
    for scroll, source in original.SOURCES.items():
        xyz = original.get_mesh(out, source)
        manifest["scrolls"][scroll] = locations(xyz, source)
    data = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    pinned = Path(__file__).with_name("hole_sites.json")
    if data != pinned.read_bytes():
        raise ValueError("Unexpected draw, see benchmark/hole_sites.json")
    path = out / "hole_sites.json"
    if path.exists() and path.read_bytes() != data:
        raise ValueError("Existing hole_sites.json differs from the selection")
    path.write_bytes(data)
    print("hole_sites.json SHA-256", hashlib.sha256(data).hexdigest(), flush=True)
    return manifest


def generate(out, manifest):
    target = np.zeros((SIZE, SIZE), bool)
    target[WIDTH:-WIDTH, WIDTH:-WIDTH] = True
    known = ~target
    for scroll, source in original.SOURCES.items():
        xyz = original.get_mesh(out, source)
        pitch = source["pitch"]
        for i, (row, col) in enumerate(manifest["scrolls"][scroll]["origins"]):
            name = f"{source['surface']}__hole40_{i:02d}"
            folder = out / "cases2" / name
            folder.mkdir(parents=True, exist_ok=True)
            p = (xyz[row : row + SIZE, col : col + SIZE] - 1.5) / 4.0
            dy, dx = np.gradient(p, axis=(0, 1))
            n = np.cross(dx, dy)
            n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
            draft = original.thin_plate_fill(
                np.where(known[..., None], p, 0), known, target
            )
            np.savez_compressed(
                folder / "arrays.npz",
                P=p,
                E=draft.astype(np.float32),
                V=np.ones_like(target),
                N=n,
                K=known,
                S=target,
            )
            meta = {
                "name": name,
                "surface": source["surface"],
                "set": "followup_holes",
                "kind": "fill",
                "case": {
                    "known": WIDTH,
                    "layout": "ring",
                    "size": HOLE,
                    "kind": "fill",
                },
                "location": i,
                "origin": [row, col],
                "extent": SIZE,
                "spacing_vox": 13.0 * 9.4 / pitch,
                "spacing_from": "fixed nominal 122.2um",
                "pitch_um": pitch,
                "known_cells": int(known.sum()),
                "target_cells": int(target.sum()),
                "target_mm2": round(float(target.sum()) * (pitch * 5 / 1000) ** 2, 2),
                "mesh": source["mesh"],
                "ct": source["ct"],
                "seed": SEED,
                "grid": "(official L0 XYZ - 1.5) / 4 per 4x4x4 mean, no interpolation",
            }
            (folder / "case.json").write_text(json.dumps(meta, indent=2) + "\n")
            yield folder / "arrays.npz"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fetch-ct", action="store_true")
    args = parser.parse_args()
    manifest = pin(args.output)
    for f in generate(args.output, manifest):
        print(f, flush=True)
        if args.fetch_ct:
            original.load_crop(f, args.output / "cache")


if __name__ == "__main__":
    main()
