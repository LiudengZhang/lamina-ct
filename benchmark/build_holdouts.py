"""Reconstruct two sets of five masked-surface tasks from the official S3 bucket.

Usage: python build_holdouts.py OUTPUT [--scroll 1667|0841] [--fetch-ct]
Needs numpy, scipy, tifffile. Fetching CT additionally uses scroll_cache.py.
All arrays use level-2 voxel coordinates, in x,y,z order. The CT is z,y,x.
Use the mesh P only at K to start prediction. Never pass N (scoring only) or
P outside K to a solver. No volume chunks are required to build the masks.

Source scans and traces: Vesuvius Challenge, CT Scans of Herculaneum Papyri,
CC BY-NC 4.0. These derived geometry windows remain under CC BY-NC 4.0.
The MIT notice below covers the upstream thin-plate and placement routines.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np
import tifffile
from scipy import ndimage

BASE = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"
SEED = 20261229
SOURCES = {
    "1667": {
        "surface": "pherc1667_w030",
        "mesh": "PHerc1667/segments/20251220020000-w030_2025122002_flatboi/mesh/"
        "20251220020000-on-20251217075048-2.399um.tifxyz",
        "ct": "PHerc1667/volumes/20251217075048-2.399um-0.2m-78keV-masked.zarr/2",
        "pitch": 9.596,
        "sides": [40, 40, 40, 40, 40],
        "sha256": [
            "76e0231c704cf066c2f3c8d99b1075fcfa74f7c3ca7226d5f1afc27b7a5d9e53",
            "b78485021a81845c2828688eaf60569d809c6553c233d34a7f7f1d8f751bb728",
            "fcd2e02b40daee5675629a2c6e3f372f73b01289bb15cf89669cd18dd1001e15",
            "ab8fce0edf7252c0554c91fe937e01a6a1f4dfece48afeb2d757ceeea5d77510",
        ],
    },
    "0841": {
        "surface": "pherc0841_w00",
        "mesh": "PHerc0841/segments/20260220213127-w00/mesh/"
        "20260220213127-on-20260319124803-2.403um.tifxyz",
        "ct": "PHerc0841/volumes/20260319124803-2.403um-0.2m-77keV-masked.zarr/2",
        "pitch": 9.612,
        "sides": [40, 40, 40, 60, 60],
        "sha256": [
            "540933f288906a39826dab0c54e17d95626b053f9da27d9daf40e7c6f50b9251",
            "cd37a078d093544b0e873a8d53e1dced5f6c9d822ab6cab1244aa219195bd25b",
            "8e878ba4479ee80fe131e1e200f87aeed56758b9301b35942e34d57387da0d50",
            "dad42bf7c1058de20ab872445af8a42d0e369d029f33daabe3ec1ee210747603",
        ],
    },
}


def get_mesh(out, source):
    folder = Path(out) / "meshes" / source["surface"]
    folder.mkdir(exist_ok=True, parents=True)
    for name, digest in zip(("meta.json", "x.tif", "y.tif", "z.tif"), source["sha256"]):
        f = folder / name
        url = BASE + source["mesh"] + "/" + name
        if f.is_file():
            data = f.read_bytes()
        else:
            with urllib.request.urlopen(url, timeout=90) as response:
                data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"{url} does not match the archived reference.")
        if not f.is_file():
            f.write_bytes(data)
    return np.stack([tifffile.imread(folder / (k + ".tif")) for k in "xyz"], axis=-1)


def generate(out, scroll):
    source = SOURCES[scroll]
    xyz = get_mesh(out, source)
    rng = np.random.default_rng(SEED)
    valid = (xyz > 0).all(axis=2)
    size = max(source["sides"]) + 2 * 40 + 24
    nodes = place_blocks(valid, size, 5, rng)
    if len(nodes) != 5:
        raise RuntimeError("Expected five non-overlapping windows")
    for i, (row, col) in enumerate(nodes):
        kind, layout, width = (
            ("extend", "side", 40) if i % 2 == 0 else ("fill", "ring", 20)
        )
        target = source["sides"][i]
        side = target + 2 * width + 24
        row += (size - side) // 2
        col += (size - side) // 2
        name = f"{source['surface']}__{i}_{kind}"
        # Average pooling aligns each integer index in L2 with the centre of
        # four L0 samples. L2 cell 0 is centred on L0 coordinate 1.5.
        p = (xyz[row : row + side, col : col + side] - 1.5) / 4.0
        dy, dx = np.gradient(p, axis=(0, 1))
        normal = np.cross(dx, dy)
        normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-12)
        known = np.zeros((side, side), dtype=bool)
        solve = np.zeros_like(known)
        a = (side - target) // 2
        b = a + target
        solve[a:b, a:b] = True
        if layout == "side":
            known[a:b, a - width : a] = True
        else:
            known[a - width : b + width, a - width : b + width] = True
            known &= ~solve
        draft = thin_plate_fill(np.where(known[..., None], p, 0), known, solve)
        folder = Path(out) / "cases" / name
        folder.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            folder / "arrays.npz",
            P=p,
            E=draft.astype(np.float32),
            V=np.ones_like(known),
            N=normal,
            K=known,
            S=solve,
        )
        pitch = source["pitch"]
        meta = {
            "name": name,
            "surface": source["surface"],
            "set": "heldout",
            "kind": kind,
            "case": {"known": width, "layout": layout, "size": target, "kind": kind},
            "location": i,
            "origin": [row, col],
            "extent": side,
            "spacing_vox": 13.0 * 9.4 / pitch,
            "spacing_from": "fixed benchmark nominal 122.2um",
            "pitch_um": pitch,
            "known_cells": int(known.sum()),
            "target_cells": int(solve.sum()),
            "target_mm2": round(float(solve.sum()) * (pitch * 5 / 1000) ** 2, 2),
            "mesh": source["mesh"],
            "ct": source["ct"],
            "seed": SEED,
            "grid": "(official L0 XYZ - 1.5) / 4 per 4x4x4 mean, no interpolation",
        }
        (folder / "case.json").write_text(json.dumps(meta, indent=2))
        yield folder / "arrays.npz"


def load_crop(case, cache, margin=56):
    """Reconstruct one uint8 CT in ZYX and return its XYZ origin."""
    import scroll_cache as sc

    case = Path(case)
    if case.is_dir():
        case /= "arrays.npz"
    key = json.loads((case.parent / "case.json").read_text())["ct"]
    if key not in [v["ct"] for v in SOURCES.values()]:
        raise ValueError("Unexpected CT key")
    cache = Path(cache)
    with np.load(case, allow_pickle=False) as a:
        points = a["E"][a["K"] | a["S"]]
    lo = np.floor(points.min(0)).astype(int) - margin
    hi = np.ceil(points.max(0)).astype(int) + margin + 1
    sc.ensure([key + "/.zarray"], cache=cache)
    meta = json.loads((cache / key / ".zarray").read_text())
    if (
        meta["chunks"] != [128, 128, 128]
        or meta["compressor"] is not None
        or meta["dtype"] != "|u1"
        or meta["order"] != "C"
        or meta["filters"]
        or meta["dimension_separator"] != "/"
        or meta["fill_value"] != 0
    ):
        raise ValueError("Expected the original uncompressed uint8 CT schema")
    if np.any(lo < 0) or np.any(hi > meta["shape"][::-1]):
        raise IndexError("Crop extends outside the published CT")
    chunks = list(sc.chunk_keys(lo, hi, 128))
    paths = [key + "/" + "/".join(map(str, chunk)) for chunk in chunks]
    sc.ensure(paths, cache=cache, workers=6)
    volume = np.empty(tuple((hi - lo)[::-1]), dtype=np.uint8)
    for chunk, path in zip(chunks, paths):
        block = np.fromfile(cache / path, "u1").reshape((128,) * 3)
        origin = np.array(chunk) * 128
        a = np.maximum(lo[::-1], origin)
        b = np.minimum(hi[::-1], origin + 128)

        def index(offset, a=a, b=b):
            return tuple(slice(i, j) for i, j in zip(a - offset, b - offset))

        volume[index(lo[::-1])] = block[index(origin)]
    return volume, lo


# The two functions below are reproduced from nestorvfx/RectoLocalScrollSolvers
# revision 54435f432b755469c4214105037507f667dd18f9.
# Upstream files: surfnet/eval/cases.py and surfnet/infer/surface.py.
# MIT License
#
# Copyright (c) 2026 nestorvfx
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.


def place_blocks(
    valid: np.ndarray, size: int, count: int, rng, tries: int = 4000
) -> list[tuple[int, int]]:
    """Up to `count` non-overlapping size x size blocks whose cells are all valid (eroded by 2). -> origins."""
    H, W = valid.shape
    if H < size or W < size:
        return []
    ok = ndimage.binary_erosion(valid, iterations=2)
    integ = np.pad(np.cumsum(np.cumsum(ok, 0), 1), ((1, 0), (1, 0)))
    taken = np.zeros_like(valid)
    out = []
    for _ in range(tries):
        if len(out) == count:
            break
        r, c = int(rng.integers(0, H - size + 1)), int(rng.integers(0, W - size + 1))
        s = (
            integ[r + size, c + size]
            - integ[r, c + size]
            - integ[r + size, c]
            + integ[r, c]
        )
        if s == size * size and not taken[r : r + size, c : c + size].any():
            out.append((r, c))
            taken[r : r + size, c : c + size] = True
    return out


def thin_plate_fill(
    P: np.ndarray, known: np.ndarray, solve: np.ndarray, pad: int = 12
) -> np.ndarray:
    """A start for `solve` cells bridged from the `known` cells only (their own positions are never used): the solve
    cells minimise the squared second differences along rows and columns and the cross differences over the known +
    solve cells, the known cells fixed. Where the known cells lie on one side only the grid is extrapolated linearly
    and keeps its cell spacing (a membrane fill would bunch the cells). -> P with the solve cells replaced."""
    import scipy.sparse as sp
    import scipy.sparse.linalg as spl

    rr, cc = np.nonzero(solve)
    a0, a1 = max(rr.min() - pad, 0), rr.max() + pad + 1
    b0, b1 = max(cc.min() - pad, 0), cc.max() + pad + 1
    S_ = (known | solve)[a0:a1, b0:b1]
    Z_ = solve[a0:a1, b0:b1]
    # solve for the residual from the affine fit of the known cells: an affine grid has zero second differences, and
    # the small regularisation then pulls weakly constrained cells toward that extrapolation, not toward the origin
    ki, kj = np.nonzero(S_ & ~Z_)
    I, J = np.mgrid[0 : S_.shape[0], 0 : S_.shape[1]]
    Pk = P[a0:a1, b0:b1][ki, kj].astype(np.float64)
    coef = np.linalg.lstsq(np.c_[np.ones(len(ki)), ki, kj], Pk, rcond=None)[
        0
    ]  # [3 (1, i, j), 3 (xyz)]
    base = coef[0] + I[..., None] * coef[1] + J[..., None] * coef[2]
    Pc = P[a0:a1, b0:b1] - base
    idx = -np.ones(S_.shape, int)
    zi, zj = np.nonzero(Z_)
    idx[zi, zj] = np.arange(len(zi))
    rows, cols, vals, rhs = [], [], [], []

    def add(cells, w):
        if not all(
            0 <= i < S_.shape[0] and 0 <= j < S_.shape[1] and S_[i, j] for i, j in cells
        ):
            return
        if not any(Z_[i, j] for i, j in cells):
            return
        r = len(rhs)
        b = np.zeros(3)
        for (i, j), c in zip(cells, w):
            if Z_[i, j]:
                rows.append(r)
                cols.append(idx[i, j])
                vals.append(c)
            else:
                b -= c * Pc[i, j]
        rhs.append(b)

    for i in range(S_.shape[0]):
        for j in range(S_.shape[1]):
            if not S_[i, j]:
                continue
            add([(i - 1, j), (i, j), (i + 1, j)], [1.0, -2.0, 1.0])
            add([(i, j - 1), (i, j), (i, j + 1)], [1.0, -2.0, 1.0])
            add(
                [(i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)], [1.0, -1.0, -1.0, 1.0]
            )
    A = sp.csr_matrix((vals, (rows, cols)), shape=(len(rhs), len(zi)))
    Rh = np.array(rhs)
    AtA = (A.T @ A).tocsc() + sp.identity(len(zi), format="csc") * 1e-9
    X = np.stack([spl.spsolve(AtA, A.T @ Rh[:, k]) for k in range(3)], 1) + base[zi, zj]
    F = P.astype(np.float64).copy()
    F[a0:a1, b0:b1][zi, zj] = X
    return F


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--scroll", choices=tuple(SOURCES))
    cli.add_argument("--fetch-ct", action="store_true")
    args = cli.parse_args()
    for number in [args.scroll] if args.scroll else SOURCES:
        for path in generate(args.output, number):
            print(path, flush=True)
            if args.fetch_ct:
                vol, origin = load_crop(path, args.output / "cache")
                print("  CT shape and origin", vol.shape, origin)
