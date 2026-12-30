"""All 160-cell PHerc0139 ring tasks plus four mesh-only draws.

Source CT and derived data are CC BY-NC 4.0. Mesh identifiers, resampling
and credits follow benchmark.match_cases. No hidden points are solver inputs.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .edge_cases import add_timings
from .match_cases import CELL_UM, MESHES, read_mesh, window
from .match_fresh import MANIFEST, eligible
from .match_reference import _lines, extract

REFERENCE = Path(__file__).with_suffix(".json")
SEED = 2026122913


def design(root, cache):
    refs = extract(root, sizes=(160,), expected=9)
    add_timings(root, refs)
    excluded = []
    for line in _lines(root, "scores.jsonl"):
        item = json.loads(line)["case"]
        excluded.append((item["surface"], *item["origin"], item["extent"]))
    fresh = json.loads(MANIFEST.read_text())
    excluded.extend(
        (item["surface"], *item["origin"], fresh["extent"]) for item in fresh["windows"]
    )
    rng = np.random.default_rng(SEED)
    for surface in sorted(MESHES):
        ref = next(
            row["case"] for row in refs.values() if row["case"]["surface"] == surface
        )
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
        side = 224
        for _ in range(10000):
            origin = rng.integers(0, shape - side + 1).tolist()
            if not eligible((surface, *origin, side), excluded):
                continue
            name = surface + "__large_draw"
            case = dict(
                ref,
                name=name,
                origin=origin,
                extent=side,
                location=None,
                set="draw",
                known_cells=14400,
                case={"kind": "fill", "layout": "ring", "size": 160, "known": 20},
            )
            try:
                p, _ = window(xyz, case)
            except ValueError:
                continue
            refs[name] = {
                "case": case,
                "mesh_sha256": hashlib.sha256(p.astype("<f4").tobytes()).hexdigest(),
            }
            break
        else:
            raise ValueError("No valid location")
    return refs


def load():
    return json.loads(REFERENCE.read_text())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("upstream", type=Path)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    refs = design(args.upstream, args.cache)
    if args.out:
        with args.out.open("x") as f:
            f.write(json.dumps(refs, indent=2) + "\n")
    elif refs != load():
        raise ValueError("Different upstream data or locations")
    print("Verified", len(refs), "windows")


if __name__ == "__main__":
    main()
