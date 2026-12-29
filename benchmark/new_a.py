"""Reconstruct 16 masked regions on the native dense PHerc1447 w062 mesh.

Use only P[K] and target mask S with CT for inference. P outside K and the
reference normals N are reserved for evaluation. Vesuvius Challenge open data,
CC BY-NC 4.0. See NEW_A.md for the coordinate system and sources.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

if __package__:
    from . import build_holdouts as original
    from . import scroll_cache as sc
else:
    import build_holdouts as original
    import scroll_cache as sc

SEED = 202612291447
SITE_DIGEST = "5288441d112dd6a1d13122f7bbc054f3b318fca0ff7feceaeac45e515b1e116b"
COUNT = 16
WIDTH = 15
HOLE = 40
SIDE = HOLE + 2 * WIDTH
SOURCE = {
    "surface": "pherc1447_w062",
    "mesh": "PHerc1447/segments/20260928183145-w062/mesh/intermediate/tifxyz_flattened",
    "ct": "PHerc1447/volumes/20250521151220-8.640um-1.2m-116keV-masked.zarr/0",
    "pitch": 8.64,
    "sha256": [
        "6007001d35ba84cc22f534188316dab161b89c546fe2baf43d348c0f198daa9a",
        "6b8438553351a5bd2f7f9ceff6cd3d895bf476d826e2bd043105e21badd8e6d8",
        "697560e97f3cd0104abda6a07bbaaa45c5717233dcdc5c76f7821544cb63cd82",
        "a77fa277f98b06e4e2c08f24a6002871e76d707f5c7635f4a3278484009d515a",
    ],
}


def locations(xyz):
    """Sample eligible disjoint squares without consulting CT or solver output."""
    valid = (np.isfinite(xyz) & (xyz > 0)).all(-1)
    ok = ndimage.binary_erosion(valid, iterations=2)
    ii = np.pad(ok.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    s = SIDE
    counts = ii[s:, s:] - ii[:-s, s:] - ii[s:, :-s] + ii[:-s, :-s]
    eligible = counts == s * s
    rng = np.random.default_rng(SEED)
    chosen = []
    for _ in range(COUNT):
        idx = rng.choice(np.flatnonzero(eligible))
        r, c = map(int, np.unravel_index(idx, eligible.shape))
        chosen.append([r, c])
        eligible[max(0, r - s + 1) : r + s, max(0, c - s + 1) : c + s] = False
    return chosen


def generate(work):
    work = Path(work)
    xyz = original.get_mesh(work, SOURCE)
    meta = json.loads((work / "meshes" / SOURCE["surface"] / "meta.json").read_text())
    if (
        meta["scale"] != [0.25, 0.25]
        or meta["voxel_size_um"] != SOURCE["pitch"]
        or meta["volume"] + "/0" != SOURCE["ct"]
    ):
        raise ValueError("Unrecognized mesh registration")
    origins = locations(xyz)
    manifest = {
        "seed": SEED,
        "origins": origins,
        "extent": SIDE,
        "ring": WIDTH,
        "hole": HOLE,
        "surface": SOURCE["surface"],
    }
    data = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    if hashlib.sha256(data).hexdigest() != SITE_DIGEST:
        raise ValueError("Unexpected selection of PHerc1447 sites")
    print("Site list SHA-256", SITE_DIGEST, flush=True)
    (work / "sites_a.json").write_bytes(data)
    s = np.zeros((SIDE, SIDE), bool)
    s[WIDTH:-WIDTH, WIDTH:-WIDTH] = True
    k = ~s
    for i, (row, col) in enumerate(origins):
        name = f"{SOURCE['surface']}__hole40_{i:02d}"
        out = work / "cases2" / name
        out.mkdir(parents=True, exist_ok=True)
        p = xyz[row : row + SIDE, col : col + SIDE]
        # The archived chart is already registered in XYZ voxels of this exact L0 scan.
        dy, dx = np.gradient(p, axis=(0, 1))
        n = np.cross(dx, dy)
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        e = original.thin_plate_fill(np.where(k[..., None], p, 0), k, s)
        np.savez_compressed(
            out / "arrays.npz", P=p, E=e.astype("f4"), V=k | s, N=n, K=k, S=s
        )
        pitch = SOURCE["pitch"]
        info = {
            "name": name,
            "surface": SOURCE["surface"],
            "set": "new_scroll",
            "kind": "fill",
            "case": {"known": WIDTH, "layout": "ring", "size": HOLE, "kind": "fill"},
            "location": i,
            "origin": [row, col],
            "extent": SIDE,
            "spacing_vox": 13 * 9.4 / pitch,
            "spacing_from": "fixed nominal 122.2um",
            "pitch_um": pitch,
            "known_cells": int(k.sum()),
            "target_cells": int(s.sum()),
            "target_mm2": round(float(s.sum()) * (pitch * 4 / 1000) ** 2, 3),
            "mesh": SOURCE["mesh"],
            "ct": SOURCE["ct"],
            "seed": SEED,
            "grid": "native dense mesh in L0 XYZ, nominally four voxels per step",
        }
        (out / "case.json").write_text(json.dumps(info, indent=2) + "\n")
        yield out / "arrays.npz"


def bounds(f):
    with np.load(f) as z:
        points = z["E"][z["K"] | z["S"]]
    return np.floor(points.min(0)).astype(int) - 56, np.ceil(points.max(0)).astype(
        int
    ) + 57


def load_crop(f, cache):
    """Read ZYX CT in the bounding box of the thin plate plus 56 voxels."""
    f = Path(f)
    if f.is_dir():
        f = f / "arrays.npz"
    key = SOURCE["ct"]
    if json.loads((f.parent / "case.json").read_text())["ct"] != key:
        raise ValueError("Expected the PHerc1447 native L0 scan")
    cache = Path(cache)
    root = cache / key
    sc.ensure([key + "/.zarray"], cache)
    meta = json.loads((root / ".zarray").read_text())
    if meta != {
        "shape": [24297, 8343, 8343],
        "chunks": [128] * 3,
        "fill_value": 0,
        "order": "C",
        "filters": None,
        "dimension_separator": "/",
        "compressor": None,
        "zarr_format": 2,
        "dtype": "|u1",
    }:
        raise ValueError("Unexpected CT array")
    lo, hi = bounds(f)
    if (lo < 0).any() or (hi > np.asarray(meta["shape"])[::-1]).any():
        raise ValueError("Invalid crop")
    chunks = list(sc.chunk_keys(lo, hi, 128))
    sc.ensure([key + "/" + "/".join(map(str, c)) for c in chunks], cache)
    vol = np.empty(tuple((hi - lo)[::-1]), dtype="u1")
    for c in chunks:
        p = root / "/".join(map(str, c))
        block = np.fromfile(p, dtype="u1").reshape((128,) * 3)
        xyz = np.array(c[::-1]) * 128
        a, b = np.maximum(xyz, lo), np.minimum(xyz + 128, hi)
        dst = tuple(map(slice, (a - lo)[::-1], (b - lo)[::-1]))
        src = tuple(map(slice, (a - xyz)[::-1], (b - xyz)[::-1]))
        vol[dst] = block[src]
    return vol, lo


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("--fetch-ct", action="store_true")
    args = ap.parse_args()
    cases = list(generate(args.work))
    if args.fetch_ct:
        for f in cases:
            v, o = load_crop(f, args.work / "cache")
            print(f.parent.name, hashlib.sha256(v).hexdigest(), flush=True)
            del v
