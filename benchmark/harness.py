"""CPU scoring and published comparisons for seven RectoLocalScrollSolvers cases.

Pass raw XYZ in the same voxel frame and array shape as the case. Use -1 for
invalid nodes. Only known and target nodes take part, with target nodes scored.
Error, lateral coverage and credit follow the definitions in surfnet/eval/
score_gpu.py and score.py at revision 54435f432b755469c4214105037507f667dd18f9.
This independent NumPy implementation uses a float64 cKDTree for the coarse
node search instead of float32 matrix products. Near ties may resolve differently.
Only the forward metrics used in score.summary are returned.

Run "python harness.py UPSTREAM" on a checkout of the repository to verify the
seven released extrapolations. Add "--references PATH" to write the comparisons.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

REVISION = "54435f432b755469c4214105037507f667dd18f9"
URL = "https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/" + REVISION
KEYS = ("cells", "coverage", "p50", "p90", "within_1vox", "score", "wrong_sheet")


def _dot(x, y):
    return np.einsum("...i,...i->...", x, y)


def _project(points, a, b, c):
    """Closest points to queries on closed triangles, including degenerate edges."""
    ab, ac = b - a, c - a
    n = np.cross(ab, ac)
    n2 = _dot(n, n)
    q = points - (_dot(points - a, n) / np.maximum(n2, 1e-36))[..., None] * n

    # Oriented areas are nonnegative precisely inside the projected triangle.
    inside = n2 > 1e-18
    best = np.full_like(n2, np.inf)
    boundary = np.zeros_like(a)
    for left, right in ((a, b), (b, c), (c, a)):
        edge = right - left
        inside &= _dot(np.cross(edge, q - left), n) >= 0
        s = _dot(points - left, edge) / np.maximum(_dot(edge, edge), 1e-18)
        foot = left + np.clip(s, 0, 1)[..., None] * edge
        d2 = _dot(foot - points, foot - points)
        wins = d2 < best
        boundary[wins] = foot[wins]
        best[wins] = d2[wins]
    return np.where(inside[..., None], q, boundary)


def _signed_error(points, normals, surface, valid):
    """Forward point-to-surface error, using 4 x 4 quads per query."""
    errors = np.full(len(points), np.nan)
    if not valid.any() or min(valid.shape) < 2:
        return errors
    full = valid[:-1, :-1] & valid[:-1, 1:] & valid[1:, :-1] & valid[1:, 1:]
    if not full.any():
        return errors
    index = cKDTree(surface[valid]).query(points)[1]
    rows, cols = np.where(valid)
    dr, dc = np.mgrid[-2:2, -2:2].reshape(2, -1)
    max_r, max_c = np.array(full.shape) - 1
    for i in range(0, len(index), 1024):
        ix = slice(i, i + 1024)
        r = rows[index[ix], None] + dr
        c = cols[index[ix], None] + dc
        usable = (r >= 0) & (r <= max_r) & (c >= 0) & (c <= max_c)
        r, c = np.clip(r, 0, max_r), np.clip(c, 0, max_c)
        usable &= full[r, c]
        a, b = surface[r, c], surface[r + 1, c]
        d, e = surface[r + 1, c + 1], surface[r, c + 1]
        p, normal = points[ix, None], normals[ix]
        v1, v2 = _project(p, a, b, d) - p, _project(p, a, d, e) - p
        candidates = np.stack((v1, v2), axis=2).reshape(len(p), 32, 3)
        d2 = _dot(candidates, candidates)
        d2[~np.repeat(usable, 2, axis=1)] = np.inf
        v = candidates[np.arange(len(p)), d2.argmin(axis=1)]
        signed = _dot(v, normal)
        lateral = v - signed[:, None] * normal
        covered = usable.any(axis=1) & (_dot(lateral, lateral) <= 9)
        errors[ix] = np.where(covered, signed, np.nan)
    return errors


def evaluate(case_dir, Q):
    """Score one XYZ prediction. Score, coverage and wrong_sheet are fractions."""
    case_dir = Path(case_dir)
    spacing = json.loads((case_dir / "case.json").read_text())["spacing_vox"]
    with np.load(case_dir / "arrays.npz", allow_pickle=False) as data:
        target = data["S"]
        domain = target | data["K"]
        truth = data["P"]
        normals = data["N"][target].astype(float)
    Q = np.asarray(Q, dtype=float)
    if Q.shape != truth.shape:
        raise ValueError(f"Expected XYZ shape {truth.shape}, got {Q.shape}")
    if not target.any() or spacing <= 4:
        raise ValueError("Invalid target mask or winding spacing")
    lo, hi = truth[domain].min(axis=0) - 100, truth[domain].max(axis=0) + 100
    valid = domain & np.all((Q >= 0) & (Q >= lo) & (Q <= hi), axis=2)
    surface = np.where(valid[:, :, None], Q, 0.0)
    err = _signed_error(truth[target].astype(float), normals, surface, valid)
    absolute = np.abs(err[np.isfinite(err)])
    count = len(err)
    out = {"cells": count, "coverage": round(len(absolute) / count, 4)}
    for label, quantile in (("p50", 0.5), ("p90", 0.9)):
        out[label] = (
            round(float(np.quantile(absolute, quantile)), 3) if len(absolute) else None
        )
    cutoff = spacing * 0.5
    credit = np.clip((cutoff - absolute) / (cutoff - 2.0), 0, 1)
    out["within_1vox"] = round(int((absolute < 1).sum()) / count, 4)
    out["score"] = round(float(credit.sum()) / count, 4)
    out["wrong_sheet"] = round(1 - int((absolute < cutoff).sum()) / count, 4)
    return out


def case_paths(root):
    """Map the original seven case identifiers to their on-disk folders."""
    root = Path(root)
    paths = sorted((root / "examples").glob("*/case.json"))
    paths += sorted((root / "benchmark/finetune_pherc0211/cases").glob("*/case.json"))
    out = {json.loads(p.read_text())["name"]: p.parent for p in paths}
    if len(out) != 7:
        raise ValueError(f"Expected seven unique cases under {root}, found {len(out)}")
    return out


def published_references(root):
    """Read source scores. Suffix _ft denotes the PHerc0211-adapted checkpoint."""
    root = Path(root)
    refs = {case: {} for case in case_paths(root)}
    for path in sorted((root / "docs/results").rglob("scores*.jsonl")):
        for number, line in enumerate(path.read_text().splitlines(), start=1):
            entry = json.loads(line)
            case = entry["case"]["name"]
            if case not in refs:
                continue
            for key, value in entry["methods"].items():
                if path.stem == "scores_ft":
                    if key in ("E", "G"):
                        continue
                    key += "_ft"
                row = {k: value[k] for k in KEYS}
                row["source"] = f"{URL}/{path.relative_to(root).as_posix()}#L{number}"
                refs[case][key] = row
    return refs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--references", type=Path)
    args = parser.parse_args()
    refs = published_references(args.upstream)
    if args.references:
        args.references.write_text(json.dumps(refs, indent=2) + "\n")
    for name, path in case_paths(args.upstream).items():
        with np.load(path / "arrays.npz", allow_pickle=False) as data:
            observed = evaluate(path, data["E"])
            empty = evaluate(path, np.full_like(data["P"], -1))
        expected = refs[name]["E"]
        if empty["wrong_sheet"] != 1.0 or empty["score"] != 0.0:
            raise ValueError("Empty output earned credit")
        diffs = {
            k: (observed[k], expected[k]) for k in KEYS if observed[k] != expected[k]
        }
        print(name, observed["score"], diffs or "match")
        if diffs:
            raise ValueError("Observed and published E scores differ")


if __name__ == "__main__":
    main()
