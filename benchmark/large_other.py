"""Transfer the unchanged 160-cell repair to two positions per additional chart."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_erosion

from lamina import repair

from . import visible_sites as v
from .build_holdouts import get_mesh
from .large_replay import inputs

SEED = 2026122914
MANIFEST = Path(__file__).with_suffix(".json")


def locations(mesh):
    old = json.loads(v.MANIFEST.read_text())
    rng = np.random.default_rng(SEED)
    for source in v.SOURCES:
        xyz = get_mesh(mesh, source)
        valid = binary_erosion((np.isfinite(xyz) & (xyz > 0)).all(-1), iterations=2)
        boxes = v.previous(source, xyz)
        boxes.extend(
            (*r["origin"], old["extent"], old["extent"])
            for r in old["cases"]
            if r["surface"] == source["surface"]
        )
        n, gap = 190, 15
        for r, c, h, w in boxes:
            valid[max(0, r - gap) : r + h + gap, max(0, c - gap) : c + w + gap] = False
        ii = np.pad(valid.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        allowed = ii[n:, n:] - ii[:-n, n:] - ii[n:, :-n] + ii[:-n, :-n] == n * n
        s = np.zeros((n, n), bool)
        s[15:-15, 15:-15] = True
        factor = 2 ** int(source["ct"].split("/")[-1])
        count = 0
        while count < 2:
            choices = np.flatnonzero(allowed)
            if not len(choices):
                raise ValueError("No further valid window")
            r, c = map(int, np.unravel_index(rng.choice(choices), allowed.shape))
            p = ((xyz[r : r + n, c : c + n] - (factor - 1) / 2) / factor).astype("<f4")
            try:
                seed, known, target = inputs(p, ~s, s)
            except repair.BrokenRim:
                allowed[r, c] = False
                continue
            stop = n + gap
            allowed[
                max(0, r - stop + 1) : r + stop, max(0, c - stop + 1) : c + stop
            ] = False
            info = {
                "name": f"{source['surface']}__large_{count}",
                "origin": [r, c],
                "ct": source["ct"],
                "mesh": source["mesh"],
                "pitch_um": source["pitch"],
                "spacing_vox": 122.2 / source["pitch"],
                "xyz_sha256": hashlib.sha256(p.tobytes()).hexdigest(),
            }
            yield info, p, s, seed, known, target
            count += 1


def design(mesh):
    return {
        "seed": SEED,
        "extent": 190,
        "target": 160,
        "rim": 15,
        "gap": 15,
        "cases": [row[0] for row in locations(mesh)],
    }


def panels(mesh, selected=None):
    expected = json.loads(MANIFEST.read_text())
    for (row, p, s, seed, known, target), ref in zip(
        locations(mesh), expected["cases"], strict=True
    ):
        if row != ref:
            raise ValueError("Different registered window")
        if selected and row["name"] != selected:
            continue
        dy, dx = np.gradient(p, axis=(0, 1))
        normal = np.cross(dx, dy)
        normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-12)
        surface = row["name"].split("__")[0]
        case = dict(row, surface=surface, extent=190)
        key = hashlib.sha256(seed.astype("<f8").tobytes()).hexdigest()
        yield (
            key,
            {"case": case, "panel": surface},
            p,
            normal,
            ~s,
            s,
            seed,
            known,
            target,
        )


def main():
    import csv

    from .large_replay import ROOT, replay

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mesh", type=Path, required=True, help="Cache parent of meshes/")
    ap.add_argument(
        "--fit", action="store_true", help="Also run new CPU fits on public CT"
    )
    ap.add_argument("--cache", type=Path, help="Keep fetched CT chunks from --fit")
    manifest = json.loads(MANIFEST.read_text())
    ap.add_argument("--case", choices=[r["name"] for r in manifest["cases"]])
    args = ap.parse_args()
    if design(args.mesh) != manifest:
        raise ValueError("Different large-hole draw")
    actual = list(
        replay(
            args.mesh,
            ROOT / "examples/large_other.npz",
            selected=args.case,
            fit=args.fit,
            cache=args.cache,
            records=panels,
        )
    )
    with (ROOT / "results/large_other.csv").open(newline="") as f:
        expected = [
            r for r in csv.DictReader(f) if not args.case or r["case"] == args.case
        ]
        if not actual or expected != [
            {k: str(v) for k, v in r.items()} for r in actual
        ]:
            raise ValueError("Different transfer scores")
    for row in actual:
        print(row["case"], row["method"], row["bad"], "large or missing", row["score"])


if __name__ == "__main__":
    main()
