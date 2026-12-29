"""Rebuild one preselected intact chart under nine adjacent repairs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import build_holdouts as b
import numpy as np
import scroll_cache as sc
from replay import evaluate, load, trace
from run_pf import predict
from scipy.ndimage import map_coordinates

HERE = Path(__file__).resolve().parent
SOURCE = b.SOURCES["1667"]
SIDE, WIDTH, HOLE, STRIDE, FULL = 70, 15, 40, 55, 180


def select(xyz):
    """Closest valid 180 by 180 square to the grid centre. Break ties in row-major order."""
    mask = (np.isfinite(xyz) & (xyz > 0)).all(2)
    manifest = json.loads((HERE / "hole_sites.json").read_text())
    placements = manifest["scrolls"]["1667"]
    for origins, side in [
        (placements["excluded_origins"], placements["excluded_side"]),
        (placements["origins"], manifest["extent"]),
    ]:
        for r, c in origins:
            mask[r : r + side, c : c + side] = False
    t = np.pad(mask.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    counts = t[FULL:, FULL:] - t[:-FULL, FULL:] - t[FULL:, :-FULL] + t[:-FULL, :-FULL]
    ij = np.argwhere(counts == FULL**2)
    if not len(ij):
        raise ValueError("No fully valid site remains")
    d = ((2 * ij + FULL - np.array(mask.shape)) ** 2).sum(1)
    return ij[np.argmin(d)]


def build(work):
    xyz = b.get_mesh(work, SOURCE)
    origin = select(xyz)
    print("Grid", xyz.shape, "pilot origin", origin, flush=True)
    r, c = origin
    P = ((xyz[r : r + FULL, c : c + FULL] - 1.5) / 4).astype("f4")
    pitch = SOURCE["pitch"]
    S = np.zeros((FULL, FULL), bool)
    m = np.zeros((SIDE, SIDE), bool)
    m[WIDTH:-WIDTH, WIDTH:-WIDTH] = True
    files = []
    for i in range(9):
        name = f"pherc1667_w030__quilt_{i:02d}"
        f = work / "cases2" / name
        f.mkdir(exist_ok=True, parents=True)
        row, col = np.array(divmod(i, 3)) * STRIDE
        sl = np.s_[row : row + SIDE, col : col + SIDE]
        p = P[sl]
        S[sl] |= m
        dy, dx = np.gradient(p, axis=(0, 1))
        n = np.cross(dx, dy)
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
        draft = b.thin_plate_fill(np.where(m[..., None], 0, p), ~m, m)
        np.savez_compressed(
            f / "arrays.npz",
            P=p,
            K=~m,
            S=m,
            V=np.ones_like(m),
            N=n,
            E=draft.astype("f4"),
        )
        meta = {
            "name": name,
            "surface": SOURCE["surface"],
            "set": "quilt",
            "kind": "fill",
            "case": {"known": WIDTH, "layout": "ring", "size": HOLE, "kind": "fill"},
            "location": i,
            "origin": (origin + [row, col]).tolist(),
            "extent": SIDE,
            "spacing_vox": 13 * 9.4 / pitch,
            "pitch_um": pitch,
            "known_cells": int((~m).sum()),
            "target_cells": int(m.sum()),
            "mesh": SOURCE["mesh"],
            "ct": SOURCE["ct"],
        }
        (f / "case.json").write_text(json.dumps(meta, indent=2) + "\n")
        files.append((f / "arrays.npz", sl))
    assert S.sum() == 9 * HOLE**2
    for _, sl in files:
        assert np.array_equal(S[sl], m)
    np.savez_compressed(
        work / "input.npz", P=P, K=~S, S=S, origin_rc=origin, pitch_um=pitch
    )
    return files


def prefetch(work, files):
    """Download the union of required CT regions once, with a size limit."""
    from papyrus_fill.solver import prepare, sample
    from papyrus_fill.volume import Volume

    cache = work / "cache"
    key = SOURCE["ct"]
    sc.ensure([key + "/.zarray"], cache)
    blocks = set()

    class Plan(Volume):
        def stack(self, p, n, steps, *, offsets, mask, block=24, **kwargs):
            pad = max(np.abs(x).max() for x in offsets)
            for sl, lo, hi in self.plans(p, n, steps, block, pad):
                if mask[sl].any():
                    blocks.update(tuple(c[::-1]) for c in self.bounds(lo, hi))

    plan = Plan(cache / key, cache)
    if not np.all(plan.size == 128):
        raise ValueError("Expected 128³ chunks")
    for f, _ in files:
        with np.load(f) as z:
            k, t = z["K"], z["S"]
            points = z["E"][k | t]
            lo = np.floor(points.min(0)).astype(int) - 56
            hi = np.ceil(points.max(0)).astype(int) + 57
            blocks.update(sc.chunk_keys(lo, hi, 128))
            sample(prepare(np.where(k[..., None], z["P"], -1), k, t), plan)
    keys = [key + "/" + "/".join(map(str, c)) for c in sorted(blocks)]
    new = sum(not (cache / k).exists() for k in keys)
    print("Blocks", len(keys), "to fetch", new, "MiB", new * 2, flush=True)
    if new * 2**21 > 2_000_000_000:
        raise ValueError("Larger than the 2GB pilot download limit")
    sc.ensure(keys, cache, workers=10)


def run(work, report, *, force=False):
    if report.exists() and not force:
        raise FileExistsError(
            f"{report} exists. Pass --force to replace generated scores."
        )
    digest = (HERE.parent / "results" / "frozen.sha256").read_text().split()[0]
    if (
        hashlib.sha256((HERE.parent / "lamina" / "flow.py").read_bytes()).hexdigest()
        != digest
    ):
        raise ValueError("Lamina changed since the follow-up")
    files = build(work)
    with np.load(work / "input.npz") as a:
        full = dict(a)
    if tuple(full["origin_rc"]) != (855, 720):
        raise ValueError("Expected the pinned PHerc1667 site")
    prefetch(work, files)
    records = []
    for m in ["PF_ct", "Lamina"]:
        full[m] = np.where(full["K"][..., None], full["P"], -1).astype("f4")
    (work / "outputs").mkdir(exist_ok=True, parents=True)
    for f, sl in files:
        meta, ct, origin, seed, k, s = load(f, work)
        name = meta["name"]
        with np.load(f) as a:
            g = a["P"]
        # Only the approved collar and target mask are provided to each solver.
        proposal = trace(seed, k, s, ct, origin).astype("f4")
        np.save(work / "outputs" / (name + ".npy"), proposal)
        missing = {}
        for col, mask in (("zero_known", k), ("zero_target", s)):
            signal = map_coordinates(
                ct, (g[mask] - origin).T[::-1], order=1, output="f8"
            )
            missing[col] = int((signal == 0).sum())
        del ct
        predict(f, "ct", work / "baseline", work / "cache")
        pf = work / "baseline" / "ct" / (name + ".npy")
        flags = json.loads(pf.with_suffix(".json").read_text())["flags"]
        for method, q in [("Lamina", proposal), ("PF_ct", np.load(pf))]:
            if not np.array_equal(q[k], g[k]) or not np.isfinite(q[s]).all():
                raise ValueError(
                    f"{name} changed the approved surface or returned invalid nodes"
                )
            full[method][sl][s] = q[s]
            result = evaluate(f.parent, q)
            records.append(
                dict(
                    scroll="1667",
                    case=name,
                    split="quilt",
                    method=method,
                    flag=" | ".join(flags) if method == "PF_ct" else "",
                    **missing,
                    **result,
                )
            )
            print(
                name,
                method,
                result["score"],
                result["wrong_sheet"],
                missing,
                flush=True,
            )
    for m in ["PF_ct", "Lamina"]:
        if not np.all(full[m] > 0) or not np.array_equal(
            full[m][full["K"]], full["P"][full["K"]]
        ):
            raise ValueError("Unfilled vertices or altered guides")
    np.savez_compressed(work / "combined.npz", **full)
    report.parent.mkdir(exist_ok=True, parents=True)
    with report.open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(records[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="Local data and output directory")
    parser.add_argument("report", type=Path, help="Paired geometry metrics CSV")
    parser.add_argument(
        "--force", action="store_true", help="Allow replacement of the score file"
    )
    args = parser.parse_args()
    run(args.work, args.report, force=args.force)
