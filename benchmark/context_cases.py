"""Rebuild the 160-cell two-strip and scattered-context panel at the pinned revision.

Registered t2 geometry and derivatives retain CC BY-NC 4.0. The optional mask
rebuild calls the original MIT-licensed generator in a local solver checkout.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from .edge_cases import add_timings
from .harness import KEYS, URL
from .match_cases import CELL_UM, read_mesh
from .match_reference import METHODS, _lines

FILE = Path(__file__).with_suffix(".json")


def extract(root):
    names = [
        s.split()[1]
        for s in _lines(root, "subset80.txt")
        if s and not s.startswith("#")
    ]
    if len(names) != 80 or len(set(names)) != 80:
        raise ValueError("Expected the published panel")
    rows = {}
    for filename, keys in METHODS.items():
        seen = set()
        for line, raw in enumerate(_lines(root, filename), 1):
            entry = json.loads(raw)
            c = entry["case"]
            name = c["name"]
            seen.add(name)
            if c["case"]["layout"] not in ("patches", "between"):
                continue
            del c["methods"]
            row = rows.setdefault(name, {"case": c})
            if c != row["case"] or c["target_cells"] != 25600 or c["extent"] != 224:
                raise ValueError(name)
            for method in keys:
                metrics = entry["methods"][method]
                row[method] = {k: metrics[k] for k in KEYS}
                row[method]["source"] = f"{URL}/docs/results/{filename}#L{line}"
                if metrics["cells"] != 25600:
                    raise ValueError(name)
        if seen != set(names):
            raise ValueError(filename)
    if len(rows) != 8:
        raise ValueError("Missing context task")
    add_timings(root, rows)
    return {name: rows[name] for name in names if name in rows}


def validity(xyz, pitch):
    """Reproduce upstream valid_at on the resampled chart without loading torch."""
    v = np.isfinite(xyz).all(-1) & (xyz > 0).all(-1)
    steps = [
        CELL_UM / pitch / np.median(np.linalg.norm(np.diff(xyz, axis=i)[pair], axis=-1))
        for i, pair in enumerate([v[:-1] & v[1:], v[:, :-1] & v[:, 1:]])
    ]
    indices = [
        np.minimum((np.arange(int((d - 1) / st) + 1) * st).astype(int), d - 2)
        for d, st in zip(v.shape, steps, strict=True)
    ]
    return (v[1:, 1:] & v[:-1, 1:] & v[1:, :-1] & v[:-1, :-1])[np.ix_(*indices)]


def draw(root, mesh, rows):
    import yaml

    sys.path.insert(0, str(root.resolve()))
    from surfnet.eval.cases import (
        draft_offsets,
        extent,
        layout,
        place_blocks,
        place_windows,
    )

    cfg = yaml.safe_load((root / "benchmark/cases.yaml").read_text())
    rng = np.random.default_rng(cfg["seed"])
    big = max(map(extent, cfg["cases"]))
    masks = {}
    for sf in cfg["surfaces"]:
        surface = sf["name"]
        valid = validity(read_mesh(mesh, surface), sf["pitch_um"])
        count = cfg["locations"][sf["set"]]
        centers = [
            (r + big // 2, c + big // 2)
            for r, c in place_blocks(valid, big, count, rng)
        ]
        for ci, spec in enumerate(cfg["cases"]):
            n = extent(spec)
            for li, origin in enumerate(place_windows(valid, n, count, centers, rng)):
                k, s = layout(n, spec, rng)
                if spec["kind"] == "correct":
                    # Only advance the original random stream. No draft enters a fit.
                    draft_offsets(k, s, spec, 13, rng)
                name = f"{surface}__{ci:02d}_context_{spec['layout']}_k20_s160__L{li}"
                if name in rows:
                    case = rows[name]["case"]
                    if (
                        spec != case["case"]
                        or list(origin) != case["origin"]
                        or k.sum() != case["known_cells"]
                    ):
                        raise ValueError(name)
                    masks[name] = k
    if masks.keys() != rows.keys():
        raise ValueError("Context draw changed")
    return masks


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("upstream", type=Path)
    ap.add_argument("--mesh", type=Path, required=True)
    args = ap.parse_args()
    rows = extract(args.upstream)
    if rows != json.loads(FILE.read_text()):
        raise ValueError("Changed published rows")
    with np.load(FILE.with_suffix(".npz")) as saved:
        for name, k in draw(args.upstream, args.mesh, rows).items():
            np.testing.assert_array_equal(saved[name], k)
            print(name, int(k.sum()), "verified")
