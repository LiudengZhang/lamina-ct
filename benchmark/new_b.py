"""Rebuild 15 blind PHerc0814 windows from the native 2.399 µm mesh.

P and N are references. Give a solver only P[K], mask S and the CT crop.
The registration and CT are from the Vesuvius Challenge, CC BY-NC 4.0.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

if __package__:
    from . import build_holdouts as b
    from . import scroll_cache as sc
else:
    import build_holdouts as b
    import scroll_cache as sc

SEED = 202612290814
COUNT = 15
WIDTH = 15
HOLE = 40
SIDE = 70
MARGIN = WIDTH
PITCH = 9.596
SURFACE = "pherc0814_46527"
CT = "PHerc0814/volumes/20260309142202-2.399um-0.2m-78keV-masked.zarr/2"
SOURCE = {
    "surface": SURFACE,
    "mesh": "PHerc0814/segments/20260226000000-46527_2um_try2/mesh/20260226000000-on-20260309142202-2.399um.tifxyz",
    "ct": CT,
    "pitch": PITCH,
    "sha256": [
        "10b1c892388e2f59feed95378a8f36677c34579bd9d955fa8c717d375b558ad8",
        "12459daf2c693f77640aca57ff8dd2cf10fc1cfabf82f37e25155976592a19a7",
        "87b02cdda3a7e407d7f1b564fded6c208cf4d1178b1385384ed4859b27ae9137",
        "da02ecc39cc2ea41a404e4442cdb656dcc03f97e739fee2db7857247b421f2f7",
    ],
}
ORIGINS = [
    (22, 354),
    (219, 45),
    (134, 88),
    (280, 232),
    (318, 77),
    (255, 162),
    (97, 390),
    (177, 193),
    (244, 317),
    (144, 305),
    (135, 488),
    (89, 216),
    (77, 569),
    (213, 431),
    (51, 478),
]


def generate(work):
    work = Path(work)
    xyz = b.get_mesh(work, SOURCE)
    origins = b.place_blocks(
        (xyz > 0).all(2), SIDE, 16, np.random.default_rng(SEED), tries=100000
    )
    if origins != ORIGINS or len(origins) != COUNT:
        raise RuntimeError("PHerc0814 draw changed")
    hidden = np.zeros((SIDE, SIDE), bool)
    hidden[MARGIN:-MARGIN, MARGIN:-MARGIN] = True
    k = ~hidden
    for i, (r, c) in enumerate(origins):
        name = f"{SURFACE}__hole40_{i:02d}"
        root = work / "cases2" / name
        root.mkdir(exist_ok=True, parents=True)
        p = (xyz[r : r + SIDE, c : c + SIDE] - 1.5) / 4.0
        dy, dx = np.gradient(p, axis=(0, 1))
        n = np.cross(dx, dy)
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
        e = b.thin_plate_fill(np.where(k[..., None], p, 0), k, hidden).astype("f4")
        np.savez_compressed(
            root / "arrays.npz", P=p, K=k, S=hidden, V=k | hidden, N=n, E=e
        )
        spec = {
            "name": name,
            "surface": SURFACE,
            "set": "new_scroll",
            "kind": "fill",
            "case": {"known": MARGIN, "layout": "ring", "kind": "fill", "size": 40},
            "location": i,
            "origin": [r, c],
            "extent": SIDE,
            "spacing_vox": 122.2 / PITCH,
            "spacing_from": "fixed nominal 122.2um",
            "pitch_um": PITCH,
            "known_cells": int(k.sum()),
            "target_cells": int(hidden.sum()),
            "target_mm2": round(float(hidden.sum()) * (PITCH * 5 / 1000) ** 2, 2),
            "mesh": SOURCE["mesh"],
            "ct": CT,
            "seed": SEED,
            "grid": "(native L0 XYZ - 1.5) / 4, no mesh interpolation",
        }
        (root / "case.json").write_text(json.dumps(spec, indent=2) + "\n")
        yield root / "arrays.npz"


def bounds(f):
    with np.load(f) as a:
        pts = a["E"][a["K"] | a["S"]]
    return np.floor(pts.min(0)).astype(int) - 56, np.ceil(pts.max(0)).astype(int) + 57


def check_meta(cache):
    sc.ensure([CT + "/.zarray"], cache)
    schema = json.loads((cache / CT / ".zarray").read_text())
    if schema != {
        "shape": [18642, 5973, 5973],
        "chunks": [128] * 3,
        "dtype": "|u1",
        "fill_value": 0,
        "order": "C",
        "filters": None,
        "dimension_separator": "/",
        "compressor": None,
        "zarr_format": 2,
    }:
        raise ValueError("Unexpected PHerc0814 Zarr schema")


def load_crop(f, cache):
    """Return uint8 ZYX CT and the crop's XYZ origin in level-2 coordinates."""
    f = Path(f)
    if f.is_dir():
        f /= "arrays.npz"
    if json.loads((f.parent / "case.json").read_text())["ct"] != CT:
        raise ValueError("Use this reader only with the PHerc0814 study")
    cache = Path(cache)
    check_meta(cache)
    lo, hi = bounds(f)
    if np.any(lo < 0) or np.any(hi > [5973, 5973, 18642]):
        raise ValueError("Out-of-bounds crop")
    blocks = list(sc.chunk_keys(lo, hi, 128))
    keys = [CT + "/" + "/".join(map(str, block)) for block in blocks]
    sc.ensure(keys, cache, workers=8)
    vol = np.empty(tuple((hi - lo)[::-1]), dtype="u1")
    for pos, key in zip(blocks, keys):
        block = np.fromfile(cache / key, dtype="u1").reshape(128, 128, 128)
        origin = np.array(pos) * 128
        start = np.maximum(origin, lo[::-1])
        end = np.minimum(origin + 128, hi[::-1])
        src = tuple(map(slice, start - origin, end - origin))
        dst = tuple(map(slice, start - lo[::-1], end - lo[::-1]))
        vol[dst] = block[src]
    return vol, lo


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("--fetch-ct", action="store_true")
    args = ap.parse_args()
    files = list(generate(args.work))
    print("Generated", len(files), "cases", flush=True)
    if args.fetch_ct:
        cache = args.work / "cache"
        check_meta(cache)
        checks = {}
        for f in files:
            ct, o = load_crop(f, cache)
            digest = hashlib.sha256(ct).hexdigest()
            checks[f.parent.name] = {
                "ct_uint8_sha256": digest,
                "xyz_origin": o.tolist(),
            }
            print(f.parent.name, digest, flush=True)
            del ct
        (args.work / "checks_b.json").write_text(json.dumps(checks, indent=2) + "\n")


if __name__ == "__main__":
    main()
