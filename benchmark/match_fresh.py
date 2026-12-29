"""Replay twelve fixed PHerc0139 windows outside the matched comparison.

Use the same registered t2 meshes and chart conventions as match_cases. The
Vesuvius Challenge source data and derived geometry remain CC BY-NC 4.0.
These windows are on previously studied windings. Nearby CT context and
locations on different windings may overlap physically. No upstream scores
for these additional locations are implied.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .build_holdouts import thin_plate_fill
from .match_cases import CELL_UM, MESHES, masks, read_mesh, window
from .match_reference import load

MANIFEST = Path(__file__).with_suffix(".json")
SEED = 2026122909
SIDE = 144
MARGIN = 15
EXAMPLES = [("0139_w056", 645, 542, 144), ("0139_w059", 1030, 870, 104)]


def eligible(rect, previous):
    surf, r, c, n = rect
    return all(
        s != surf
        or r + n + 2 * MARGIN <= y
        or c + n + 2 * MARGIN <= x
        or y + m + 2 * MARGIN <= r
        or x + m + 2 * MARGIN <= c
        for s, y, x, m in previous
    )


def draw(cache):
    """Sample uniformly by rejection on the model grid, inspecting only mesh validity."""
    rng = np.random.default_rng(SEED)
    prior = [v["case"] for v in load().values()]
    excluded = EXAMPLES + [(d["surface"], *d["origin"], d["extent"]) for d in prior]
    rows = []
    for surface in sorted(MESHES):
        ref = next(d for d in prior if d["surface"] == surface)
        xyz = read_mesh(cache, surface)
        valid = np.isfinite(xyz).all(-1) & (xyz > 0).all(-1)
        pairs = [valid[1:] & valid[:-1], valid[:, 1:] & valid[:, :-1]]
        steps = [
            CELL_UM
            / ref["pitch_um"]
            / np.median(np.linalg.norm(np.diff(xyz, axis=i)[a], axis=-1))
            for i, a in enumerate(pairs)
        ]
        shape = np.floor((np.array(valid.shape) - 1) / steps).astype(int) + 1
        for j in range(3):
            for _ in range(10000):
                origin = rng.integers(0, shape - SIDE + 1).tolist()
                rect = (surface, *origin, SIDE)
                if not eligible(rect, excluded):
                    continue
                case = {
                    "surface": surface,
                    "origin": origin,
                    "extent": SIDE,
                    "pitch_um": ref["pitch_um"],
                }
                try:
                    p, _ = window(xyz, case)
                except ValueError:
                    continue
                excluded.append(rect)
                rows.append(
                    {
                        "name": f"{surface}__fresh_{j:02d}",
                        "surface": surface,
                        "origin": origin,
                        "spacing_vox": ref["spacing_vox"],
                        "location": j,
                        "sha256": hashlib.sha256(p.astype("<f4").tobytes()).hexdigest(),
                    }
                )
                break
            else:
                raise ValueError("Out of eligible windows")
    return {
        "seed": SEED,
        "extent": SIDE,
        "target": 80,
        "known": 20,
        "margin": MARGIN,
        "cells_um": CELL_UM,
        "pitch_um": 9.362,
        "windows": rows,
    }


def build(out, cache):
    plan = draw(cache)
    if plan != json.loads(MANIFEST.read_text()):
        raise ValueError("Window manifest differs from the frozen design")
    out.mkdir(parents=True, exist_ok=False)
    for row in plan["windows"]:
        case = {
            **row,
            "extent": SIDE,
            "pitch_um": plan["pitch_um"],
            "set": "fresh",
            "kind": "fill",
            "case": {"kind": "fill", "layout": "ring", "known": 20, "size": 80},
            "known_cells": 8000,
            "target_cells": 6400,
            "target_mm2": round(6400 * (CELL_UM / 1000) ** 2, 2),
        }
        p, n = window(read_mesh(cache, row["surface"]), case)
        k, s = masks(case)
        e = thin_plate_fill(np.where(k[..., None], p, 0), k, s)
        e[~(k | s)] = p[~(k | s)]
        folder = out / case["name"]
        folder.mkdir()
        (folder / "case.json").write_text(json.dumps(case, indent=2) + "\n")
        np.savez_compressed(
            folder / "arrays.npz",
            P=p.astype("f4"),
            N=n.astype("f4"),
            K=k,
            S=s,
            V=np.ones_like(k),
            E=e.astype("f4"),
        )
        print(case["name"], case["origin"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    build(args.output, args.cache or args.output.parent / "meshes")


if __name__ == "__main__":
    main()
