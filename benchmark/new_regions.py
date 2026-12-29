"""Rebuild previously unused 40x40 targets on 14 previously sampled scans.

Run after new_a.py, new_b.py, atlas_panel.py from the benchmark directory.
The old input cases and original meshes and shards are needed. Prior CT
caches, solver proposals and scores are unnecessary. Source data retain
their original licenses, including CC BY-NC 4.0 for the Vesuvius scans.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

import atlas_panel as ap
import build_holdouts as b
import new_a
import new_b
import numpy as np
import pyarrow.parquet as pq
import scroll_cache as sc
from scipy import ndimage

SEED = 2026122901
DIGEST = "838188a43872e16836cbecf792871440b40fe62965432a38857b0cb65e4374ab"
SIDE = 70
TARGET = np.zeros((SIDE, SIDE), bool)
TARGET[15:55, 15:55] = True


def sequence(source, previous, limit_overlap):
    """Require 70x70 fully valid windows. Only an approved rim can overlap."""
    xyz = b.get_mesh(previous, source)
    ok = ndimage.binary_erosion((np.isfinite(xyz) & (xyz > 0)).all(-1), iterations=2)
    files = sorted((previous / "cases2").glob("*/case.json"))
    expected = new_a.locations(xyz) if source is new_a.SOURCE else new_b.ORIGINS
    origins = [tuple(json.loads(f.read_text())["origin"]) for f in files]
    if origins != list(map(tuple, expected)):
        raise ValueError("Previous chart windows missing or unexpected")
    m = limit_overlap
    for r, c in origins:
        ok[r + m : r + SIDE - m, c + m : c + SIDE - m] = False
    t = np.pad(ok.astype("int64").cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    pool = np.argwhere(
        t[SIDE:, SIDE:] + t[:-SIDE, :-SIDE] - t[SIDE:, :-SIDE] - t[:-SIDE, SIDE:]
        == SIDE**2
    )
    rng = np.random.default_rng(SEED)
    chosen = []
    for i in range(5):
        rc = pool[rng.integers(len(pool))]
        pool = pool[(abs(pool - rc) >= SIDE).any(1)]
        assert np.max(abs(np.asarray(origins) - rc), axis=1).min() >= SIDE - m
        if chosen:
            assert np.max(abs(np.asarray(chosen) - rc), axis=1).min() >= SIDE
        chosen.append(rc.tolist())
        r, c = rc
        p = xyz[r : r + SIDE, c : c + SIDE]
        if source is new_b.SOURCE:
            p = (p - 1.5) / 4.0
        yield (
            {
                "name": f"{source['surface']}__next_{i:02d}",
                "surface": source["surface"],
                "mesh": source["mesh"],
                "ct": source["ct"],
                "origin": rc.tolist(),
                "seed": SEED,
                "pitch_um": source["pitch"],
                "prior_rim_overlap_limit": m,
            },
            p,
        )


def atlas(previous, index):
    """First allowed patch whose 3D box is disjoint from both earlier boxes."""
    prior = defaultdict(list)
    for path in sorted((previous / "cases2").glob("*/case.json")):
        m = json.loads(path.read_text())
        if m["shard"] != index:
            continue
        with np.load(path.with_name("arrays.npz")) as z:
            p = z["P"]
        prior[m["ct"]].append((p.min((0, 1)), p.max((0, 1)), m["surface"]))
    if len(prior) != {6: 8, 4: 5}[index] or not all(
        len(x) == 2 for x in prior.values()
    ):
        raise ValueError("Expected two prior cases per ATLAS scan")
    f = previous / f"s{index}.parquet"
    if not f.is_file():
        raise FileNotFoundError(f)
    ap.check(f, index)
    for batch in pq.ParquetFile(f).iter_batches(32):
        for j in range(len(batch)):
            if not prior:
                return
            scan = batch["scan"][j].as_py().removeprefix(sc.SERVER + "/")
            if scan not in prior or not batch["3DINK_PRIZE_ALLOWED"][j].as_py():
                continue
            sid = batch["scroll"][j].as_py()
            if not re.fullmatch(ap.PATTERN, scan) or scan.split("/")[0] != sid:
                raise ValueError(scan)
            patch = batch["id"][j].as_py()
            if patch in [x[2] for x in prior[scan]]:
                continue
            a = batch["x"][j].values
            shape = (len(a), len(a[0]))
            if min(shape) < 139:
                continue
            xyz = np.stack(
                [
                    batch[col][j].values.flatten().to_numpy().reshape(shape)
                    for col in "xyz"
                ],
                -1,
            )
            win = ap.choose(xyz)
            if win is None:
                continue
            p, origin = win
            lo, hi = p.min((0, 1)), p.max((0, 1))
            if any(not ((lo > v) | (hi < u)).any() for u, v, _ in prior[scan]):
                continue
            yield (
                {
                    "name": f"atlas_{sid}_2",
                    "surface": patch,
                    "shard": index,
                    "ct": scan,
                    "origin": origin,
                    "pitch_um": float(batch["voxel_um"][j].as_py()),
                },
                p,
            )
            del prior[scan]
    if prior:
        print("No eligible third patch", sorted(prior))


def build(work, parent):
    work.mkdir(parents=True, exist_ok=True)
    tasks = [
        *sequence(new_a.SOURCE, parent / "freshA", 0),
        *sequence(new_b.SOURCE, parent / "freshB", 8),
        *atlas(parent / "atlas", 4),
        *atlas(parent / "atlas", 6),
    ]
    if not 20 <= len(tasks) <= 23:
        raise ValueError("Unexpected task count")
    manifest = [
        dict(
            meta,
            xyz_sha256=hashlib.sha256(np.asarray(p, dtype="<f4").tobytes()).hexdigest(),
        )
        for meta, p in tasks
    ]
    text = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    h = hashlib.sha256(text.encode()).hexdigest()
    print("Locked manifest", len(tasks), "areas", h, flush=True)
    if DIGEST and h != DIGEST:
        raise ValueError("Unexpected manifest")
    (work / "region_manifest.json").write_text(text)
    for meta, p in tasks:
        folder = work / "cases2" / meta["name"]
        folder.mkdir(exist_ok=True, parents=True)
        dy, dx = np.gradient(p, axis=(0, 1))
        n = np.cross(dx, dy)
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
        k = ~TARGET
        e = b.thin_plate_fill(np.where(k[..., None], p, 0), k, TARGET).astype("f4")
        meta.update(kind="fill", spacing_vox=122.2 / meta["pitch_um"], extent=SIDE)
        (folder / "case.json").write_text(json.dumps(meta, indent=2) + "\n")
        np.savez_compressed(
            folder / "arrays.npz", K=k, S=TARGET, P=p, N=n, E=e, V=k | TARGET
        )
    if {p.parent.name for p in (work / "cases2").glob("*/arrays.npz")} != {
        meta["name"] for meta, p in tasks
    }:
        raise ValueError("Extra cases in work directory")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--parent", type=Path, default=Path(".."))
    parser.add_argument("--fetch-ct", action="store_true")
    args = parser.parse_args()
    build(args.work, args.parent)
    if args.fetch_ct:
        from guided_test import load_case

        for src in sorted((args.work / "cases2").glob("*/arrays.npz")):
            ct, _ = load_case(src, args.work)
            print(src.parent.name, hashlib.sha256(ct).hexdigest(), flush=True)
