"""Trace small open edges from the approved strip and raw PHerc0139 CT only."""

import argparse
import hashlib
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import zarr

from lamina.flow import trace

from . import scroll_cache as sc
from .match_0211 import inputs


class EdgeVolume:
    """Fetch only slabs requested by the tracer, including any outward drift."""

    def __init__(self, cache, *, native_0814=False, key=None):
        self.cache = cache
        from .new_b import CT

        self.key = key or (CT if native_0814 else sc.volume_path("0139", "ct"))
        sc.ensure([self.key + "/.zarray"], cache)
        self.array = zarr.open_array(str(cache / self.key), mode="r")
        if self.array.dtype != np.uint8 or self.array.chunks != (128,) * 3:
            raise ValueError("Expected cubic uint8 blocks")
        self.shape = self.array.shape
        self.seen = set()
        self.digest = hashlib.sha256()
        self.read_cpu = 0.0

    def __getitem__(self, sl):
        start = time.process_time()
        lo, hi = [a.start for a in sl[::-1]], [a.stop for a in sl[::-1]]
        keys = {
            self.key + "/" + "/".join(map(str, ijk))
            for ijk in sc.chunk_keys(np.array(lo), np.array(hi), 128)
        }
        new = sorted(keys - self.seen)
        for i in range(0, len(new), 48):
            sc.ensure(new[i : i + 48], self.cache)
        if any((self.cache / key).stat().st_size != 128**3 for key in new):
            raise ValueError("Truncated CT block")
        self.seen.update(keys)
        slab = self.array[sl]
        self.digest.update(np.array([lo, hi], dtype="<i8").tobytes())
        self.digest.update(np.ascontiguousarray(slab))
        self.read_cpu += time.process_time() - start
        return slab


def predict(folder, cache, out):
    meta, seed, k, s = inputs(folder)
    if meta["kind"] != "extend" or s.sum() not in (1600, 6400):
        raise ValueError("Expected a small open edge")
    volume = EdgeVolume(cache)
    start = time.process_time()
    xyz = trace(seed, k, s, volume)
    cpu = time.process_time() - start - volume.read_cpu
    if not np.array_equal(xyz[~s], seed[~s]) or not np.isfinite(xyz[s]).all():
        raise ValueError("Invalid proposal")
    with (out / (folder.name + ".npz")).open("xb") as f:
        np.savez_compressed(
            f,
            V1=xyz[s].astype("<f4"),
            cpu_s=round(cpu, 5),
            blocks=len(volume.seen),
            ct_sha256=volume.digest.hexdigest(),
        )
    print(folder.name, len(volume.seen), round(cpu, 3), flush=True)


def main():
    from .edge_cases import load

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mesh", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cache", type=Path, help="Retain the Zarr cache across cases")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    for name in load():
        with TemporaryDirectory() as tmp:
            predict(args.mesh / name, args.cache or Path(tmp), args.out)


if __name__ == "__main__":
    main()
