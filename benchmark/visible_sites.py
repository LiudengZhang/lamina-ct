"""Build twelve 80 × 80 masked holes using only published mesh geometry.

The Vesuvius Challenge meshes, masks and derived geometry are CC BY-NC 4.0.
A new position on a familiar scan is a chart holdout. CT crops may overlap.
Only P[K] and K/S may enter the fit. E uses the fixed rim only, for loading CT.
The full P and N are reserved for scoring and simulated responses.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

from benchmark import build_holdouts as b
from benchmark import new_a
from lamina.repair import BrokenRim, window

BASE = Path(b.__file__).resolve().parent
MANIFEST = Path(__file__).with_suffix(".json")
SEED, COUNT = 2026122911, 6
SIDE, RIM, GAP = 110, 15, 15
SOURCES = (new_a.SOURCE, b.SOURCES["1667"])


def previous(source, xyz):
    """All earlier rectangular windows including their rims, in chart cells."""
    surface = source["surface"]
    if surface == new_a.SOURCE["surface"]:
        followup = json.loads((BASE / "region_manifest.json").read_text())
        origins = new_a.locations(xyz) + [
            case["origin"] for case in followup if case["surface"] == surface
        ]
        if len(origins) != 21:
            raise ValueError("Unexpected PHerc1447 chart history")
        boxes = [(r, c, 70, 70) for r, c in origins]
    elif surface == b.SOURCES["1667"]["surface"]:
        earlier = json.loads((BASE / "hole_sites.json").read_text())
        holes = earlier["scrolls"]["1667"]
        size = holes["excluded_side"]
        boxes = [(r, c, size, size) for r, c in holes["excluded_origins"]]
        boxes.extend((r, c, 70, 70) for r, c in holes["origins"])
        # Entire nine-patch field, see QUILT.md. No Papyrus Fill dependency.
        boxes.append((855, 720, 180, 180))
        if len(boxes) != 18:
            raise ValueError("Unexpected PHerc1667 chart history")
    else:
        raise ValueError("Unknown chart")
    eight = json.loads((BASE / "eight.json").read_text())
    extra = [
        (*case["origin"], *eight["shape"])
        for case in eight["cases"]
        if case["mesh"] == source["mesh"]
    ]
    if len(extra) != 4:
        raise ValueError("Unexpected irregular window history")
    return boxes + extra


def draw(source, xyz):
    valid = ndimage.binary_erosion((np.isfinite(xyz) & (xyz > 0)).all(-1), iterations=2)
    for r, c, h, w in previous(source, xyz):
        valid[max(0, r - GAP) : r + h + GAP, max(0, c - GAP) : c + w + GAP] = False
    ii = np.pad(valid.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    n = SIDE
    available = ii[n:, n:] - ii[:-n, n:] - ii[n:, :-n] + ii[:-n, :-n] == n * n
    rng = np.random.default_rng(SEED)
    target = np.zeros((n, n), bool)
    core = slice(RIM, n - RIM)
    target[core, core] = True
    accepted = 0
    while accepted < COUNT:
        choices = np.flatnonzero(available)
        if not len(choices):
            raise ValueError("Not enough disjoint regions")
        r, c = map(int, np.unravel_index(rng.choice(choices), available.shape))
        patch = xyz[r : r + n, c : c + n]
        try:
            window(patch, ~target, core, core, target[core, core])
        except BrokenRim:
            available[r, c] = False
            continue
        stride = n + GAP
        available[
            max(0, r - stride + 1) : r + stride, max(0, c - stride + 1) : c + stride
        ] = False
        # PHerc1447 at L0 and PHerc1667 at L2, using voxel centres.
        factor = 2 ** int(source["ct"].split("/")[-1])
        p = ((patch - (factor - 1) / 2) / factor).astype("<f4")
        yield [r, c], p, target
        accepted += 1


def prepare(cache):
    rows = []
    patches = []
    for source in SOURCES:
        xyz = b.get_mesh(cache, source)
        for i, (origin, p, s) in enumerate(draw(source, xyz)):
            rows.append(
                {
                    "name": f"{source['surface']}__visible_{i:02d}",
                    "origin": origin,
                    "surface": source["surface"],
                    "mesh": source["mesh"],
                    "ct": source["ct"],
                    "pitch_um": source["pitch"],
                    "spacing_vox": 122.2 / source["pitch"],
                    "xyz_sha256": hashlib.sha256(p.tobytes()).hexdigest(),
                }
            )
            patches.append((p, s))
    return {
        "seed": SEED,
        "extent": SIDE,
        "target": SIDE - 2 * RIM,
        "rim": RIM,
        "gap": GAP,
        "cases": rows,
    }, patches


def build(output, cache):
    manifest, patches = prepare(cache)
    if manifest != json.loads(MANIFEST.read_text()):
        raise ValueError("Selection differs from the frozen manifest")
    output.mkdir(parents=True, exist_ok=False)
    for info, (p, s) in zip(manifest["cases"], patches, strict=True):
        folder = output / info["name"]
        folder.mkdir()
        known = np.where(s[..., None], 0, p)
        plate = b.thin_plate_fill(known, ~s, s).astype("f4")
        dy, dx = np.gradient(p, axis=(0, 1))
        normals = np.cross(dx, dy)
        normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-12)
        np.savez_compressed(folder / "arrays.npz", P=p, K=~s, S=s, N=normals, E=plate)
        (folder / "case.json").write_text(json.dumps(info, indent=2) + "\n")
        print(info["name"], info["origin"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path, help="Parent of meshes/ (no CT required)")
    args = parser.parse_args()
    build(args.output, args.cache or args.output.parent)


if __name__ == "__main__":
    main()
