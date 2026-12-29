"""Rebuild the additional cross-scroll panel from two ATLAS-15k shards."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np
import scroll_cache as sc
from build_holdouts import thin_plate_fill

DIGESTS = {
    6: "cacf6215db185110d69934f36392402c7be37833e151ddb092f40b5e7241e8f3",
    4: "a51f7e395492f000e85274898f1c7143596d395f29a984cf39ff96f0a376daa2",
}
PATTERN = (
    r"PHerc[0-9]{4}[AB]?/volumes/[0-9]{14}-[0-9.]+um-[0-9.]+m-[0-9]+keV-masked.zarr/0"
)


def check(path, index):
    if not path.exists():
        url = f"https://huggingface.co/datasets/Qualzz20/ATLAS-15k/resolve/main/data/train-{index:05d}-of-00018.parquet"
        subprocess.run(
            ["curl", "-fsSL", "--retry", "3", "-o", str(path), url], check=True
        )
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
    if h.hexdigest() != DIGESTS[index]:
        raise ValueError(f"Unexpected data for {path}")


def choose(xyz):
    a = xyz[::2, ::2]
    h, w = a.shape[:2]
    if min(h, w) < 70:
        return
    valid = (np.isfinite(a) & (a > 0)).all(2)
    t = np.pad(valid.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    hits = t[70:, 70:] - t[:-70, 70:] - t[70:, :-70] + t[:-70, :-70]
    rc = np.argwhere(hits == 4900)
    if not len(rc):
        return
    d = np.sum((rc * 2 + 70 - np.array([h, w])) ** 2, axis=1)
    r, c = rc[d.argmin()]
    p = a[r : r + 70, c : c + 70].copy()
    return p, [int(2 * r), int(2 * c)]


def materialize(root, index):
    import pyarrow.parquet as pq

    f = root / f"s{index}.parquet"
    check(f, index)
    counts = defaultdict(list)
    for batch in pq.ParquetFile(f).iter_batches(32):
        for j in range(len(batch)):
            sid = batch["scroll"][j].as_py()
            if sid == "PHerc0211" or (sid == "PHerc0306B" and index == 4):
                continue
            if len(counts[sid]) >= 2 or not batch["3DINK_PRIZE_ALLOWED"][j].as_py():
                continue
            a = batch["x"][j].values
            if min(len(a), len(a[0])) < 139:
                continue
            shape = (len(a), len(a[0]))
            xyz = np.stack(
                [
                    batch[col][j].values.flatten().to_numpy().reshape(shape)
                    for col in "xyz"
                ],
                axis=-1,
            )
            patch = choose(xyz)
            if patch is None:
                continue
            p, rc = patch
            # Keep the physical bounding boxes separate.
            lo, hi = p.min((0, 1)), p.max((0, 1))
            if any(not ((lo > v) | (hi < u)).any() for u, v in counts[sid]):
                continue
            name = f"atlas_{sid}_" + str(len(counts[sid]))
            scan = batch["scan"][j].as_py().removeprefix(sc.SERVER + "/")
            if re.fullmatch(PATTERN, scan) is None:
                raise ValueError(scan)
            target = np.zeros((70, 70), bool)
            target[15:55, 15:55] = True
            known = ~target
            e = thin_plate_fill(np.where(known[..., None], p, 0), known, target).astype(
                "f4"
            )
            pitch = float(batch["voxel_um"][j].as_py())
            dy, dx = np.gradient(p, axis=(0, 1))
            n = np.cross(dx, dy)
            n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
            folder = root / "cases2" / name
            folder.mkdir(parents=True, exist_ok=True)
            meta = {
                "name": name,
                "ct": scan,
                "kind": "fill",
                "origin": rc,
                "shard": index,
                "surface": batch["id"][j].as_py(),
                "pitch_um": pitch,
                "spacing_vox": 122.2 / pitch,
            }
            (folder / "case.json").write_text(json.dumps(meta, indent=2) + "\n")
            np.savez_compressed(folder / "arrays.npz", P=p, N=n, E=e, K=known, S=target)
            counts[sid].append((lo, hi))
            print(name, meta["surface"], flush=True)
    print("Sites", {sid: len(v) for sid, v in counts.items()}, flush=True)


def bounds(f):
    key = json.loads((f.parent / "case.json").read_text())["ct"]
    if re.fullmatch(PATTERN, key) is None:
        raise ValueError("Unexpected CT key")
    with np.load(f) as d:
        e = d["E"]
    return (
        key,
        np.floor(e.min((0, 1))).astype(int) - 56,
        np.ceil(e.max((0, 1))).astype(int) + 57,
    )


def load_crop(f, cache):
    key, lo, hi = bounds(f)
    sc.ensure([key + "/.zarray"], cache)
    config = json.loads((cache / key / ".zarray").read_text())
    if (
        config["chunks"] != [128] * 3
        or config["dtype"] != "|u1"
        or config["compressor"]
        or config["filters"]
        or config["order"] != "C"
        or config["dimension_separator"] != "/"
    ):
        raise ValueError(f"Unsupported Zarr metadata for {key}")
    if np.any(lo < 0) or np.any(hi > config["shape"][::-1]):
        raise ValueError("Crop bounds")
    keys = list(sc.chunk_keys(lo, hi, 128))
    paths = [key + "/" + "/".join(map(str, c)) for c in keys]
    sc.ensure(paths, cache, workers=5)
    ct = np.empty((hi - lo)[::-1], dtype="u1")
    for c, path in zip(keys, paths):
        xyz = np.array(c[::-1]) * 128
        data = np.fromfile(cache / path, dtype="u1").reshape((128,) * 3)
        p, q = np.maximum(xyz, lo), np.minimum(xyz + 128, hi)
        ct[tuple(map(slice, (p - lo)[::-1], (q - lo)[::-1]))] = data[
            tuple(map(slice, (p - xyz)[::-1], (q - xyz)[::-1]))
        ]
    return ct, lo


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("root", type=Path)
    a.add_argument("--shards", nargs="+", type=int, choices=[4, 6], default=[6, 4])
    a.add_argument("--ct", action="store_true")
    args = a.parse_args()
    args.root.mkdir(parents=True, exist_ok=True)
    for idx in args.shards:
        materialize(args.root, idx)
    if args.ct:
        for f in sorted((args.root / "cases2").glob("*/arrays.npz")):
            v, _ = load_crop(f, args.root / "cache")
            print(f.parent.name, hashlib.sha256(v).hexdigest(), flush=True)
