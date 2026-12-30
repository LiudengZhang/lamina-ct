"""Rebuild one registered strip extension from a public CT volume."""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from lamina.flow import trace

from .build_holdouts import get_mesh
from .edge_fit import EdgeVolume
from .visible_sites import SOURCES

CASES = json.loads(Path(__file__).with_suffix(".json").read_text())


def draw(mesh, seed, previous, *, width=120):
    """Reconstruct a batch without inspecting predictions or fitting on CT."""
    from scipy.ndimage import binary_erosion

    from . import large_other as l
    from . import visible_sites as v

    rng = np.random.default_rng(seed)
    cases = []
    for source in v.SOURCES:
        xyz = get_mesh(mesh, source)
        valid = binary_erosion((np.isfinite(xyz) & (xyz > 0)).all(-1), iterations=2)
        boxes = v.previous(source, xyz)
        for manifest in [v.MANIFEST, l.MANIFEST]:
            data = json.loads(manifest.read_text())
            boxes.extend(
                (*x["origin"], data["extent"], data["extent"])
                for x in data["cases"]
                if x["mesh"] == source["mesh"]
            )
        boxes.extend(
            (*x["origin"], 80, width) for x in previous if x["mesh"] == source["mesh"]
        )
        for r, c, h, w in boxes:
            valid[max(0, r - 15) : r + h + 15, max(0, c - 15) : c + w + 15] = False
        ii = np.pad(valid.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        good = (
            ii[80:, width:] - ii[:-80, width:] - ii[80:, :-width] + ii[:-80, :-width]
            == 80 * width
        )
        for j in range(2):
            r, c = map(
                int, np.unravel_index(rng.choice(np.flatnonzero(good)), good.shape)
            )
            good[max(0, r - 94) : r + 95, max(0, c - width - 14) : c + width + 15] = (
                False
            )
            cases.append(
                {
                    "name": source["surface"] + "__side_" + str(j + len(previous) // 2),
                    "origin": [r, c],
                    "ct": source["ct"],
                    "mesh": source["mesh"],
                    "spacing_vox": 122.2 / source["pitch"],
                }
            )
    return cases


def geometry(case, mesh):
    source = next(s for s in SOURCES if s["mesh"] == case["mesh"])
    xyz = get_mesh(mesh, source)
    r, c = case["origin"]
    factor = 2 ** int(case["ct"].split("/")[-1])
    patch = xyz[r : r + 80, c : c + 120]
    p = np.full((96, 136, 3), -1, dtype="f4")
    p[8:-8, 8:-8] = (patch - (factor - 1) / 2) / factor
    k = np.zeros(p.shape[:2], bool)
    s = k.copy()
    k[8:-8, 8:48] = True
    s[8:-8, 48:-8] = True
    return p, k, s


def fit(case, mesh, cache, out):
    p, k, s = geometry(case, mesh)
    seed = np.where(k[..., None], p, -1.0).astype(float)
    volume = EdgeVolume(cache, key=case["ct"])
    start = time.process_time()
    q = trace(seed, k, s, volume)
    cpu = time.process_time() - start - volume.read_cpu
    with out.open("xb") as f:
        np.savez_compressed(
            f,
            V1=q[s].astype("<f4"),
            cpu_s=round(cpu, 5),
            blocks=len(volume.seen),
            ct_sha256=volume.digest.hexdigest(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mesh", type=Path, required=True)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--out", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--case", type=int, choices=range(len(CASES)))
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        pilot = draw(args.mesh, 2026122916, [])
        if pilot + draw(args.mesh, 2026122917, pilot) != CASES:
            raise ValueError("Different side windows")
        print("All eight locations verified")
    elif not args.out or not args.cache:
        parser.error("Supply --out and --cache with --case")
    else:
        fit(CASES[args.case], args.mesh, args.cache, args.out)
