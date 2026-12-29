"""Rebuild local CPU predictions without passing hidden geometry to a solver."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import zarr
from scipy.ndimage import find_objects

from lamina import alternative, flow, polish, repair

from . import scroll_cache as sc
from .match_reference import load


def inputs(source):
    """Enforce the production rim check and the same eight cells of solver padding."""
    with np.load(source / "arrays.npz", allow_pickle=False) as z:
        k, s = z["K"].astype(bool), z["S"].astype(bool)
        if (k & s).any() or not s.any():
            raise ValueError("Invalid target")
        seed = np.full((*s.shape, 3), -1.0)
        seed[k] = z["P"][k]
    (region,) = find_objects(s.astype("u1"))
    keep = repair.window(seed, k, *region, s[region])
    local = np.zeros_like(k)
    local[keep] = k[keep]
    seed[~local] = -1
    pad = tuple(slice(q.start - 8, q.stop + 8) for q in keep)
    return seed[pad], local[pad], s[pad]


def bounds(p, k, s):
    q = flow.init(p, k, s)[k | s]
    return np.floor(q.min(0)).astype(int) - 56, np.ceil(q.max(0)).astype(int) + 57


def crop(p, k, s, cache, fetch=False):
    lo, hi = bounds(p, k, s)
    path = sc.volume_path("0139", "ct")
    if fetch:
        sc.ensure([path + "/.zarray"], cache)
    vol = zarr.open_array(str(cache / path), mode="r")
    if (
        vol.chunks != (128, 128, 128)
        or vol.dtype != np.uint8
        or (lo < 0).any()
        or (hi > vol.shape[::-1]).any()
    ):
        raise ValueError("Expected a valid PHerc0139 window")
    keys = [path + "/" + "/".join(map(str, key)) for key in sc.chunk_keys(lo, hi, 128)]
    if fetch:
        sc.ensure(keys, cache)
    for key in keys:
        if not (cache / key).is_file() or (cache / key).stat().st_size != 128**3:
            raise OSError("Missing or truncated CT chunk " + key)
    return np.ascontiguousarray(vol[tuple(map(slice, lo[::-1], hi[::-1]))]), lo


def predict(source, cache, out, fetch=False):
    p, k, s = inputs(source)
    ct, origin = crop(p, k, s, cache, fetch)
    meta = {
        "origin": origin.tolist(),
        "shape": list(ct.shape),
        "ct_sha256": hashlib.sha256(ct).hexdigest(),
    }
    results = {}
    for name, method in [
        ("Adaptive", alternative.trace),
        ("V1", flow.trace),
        ("Polish", polish.refine),
    ]:
        start = time.process_time()
        seed = p.copy()
        if name == "Polish":
            seed[s] = results["Adaptive"]
        pred = method(seed, k, s, ct, origin)
        meta[name] = time.process_time() - start
        if not np.array_equal(pred[~s], p[~s]) or not np.isfinite(pred[s]).all():
            raise ValueError("Invalid solver output")
        results[name] = pred[s].astype("<f4")
    with (out / (source.name + ".npz")).open("xb") as f:
        np.savez_compressed(f, **results)
    (out / (source.name + ".json")).write_text(json.dumps(meta, indent=2) + "\n")
    print(
        source.name, round(meta["Adaptive"], 3), "CPU seconds on Adaptive", flush=True
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mesh", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--fetch", action="store_true")
    args = ap.parse_args()
    args.out.mkdir(parents=True)
    for case in load():
        predict(args.mesh / case, args.cache, args.out, args.fetch)


if __name__ == "__main__":
    main()
