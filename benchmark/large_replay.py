"""Replay 160-cell CT proposals on registered PHerc0139 t2 geometry.

Use the four registered charts for the approved rim and scoring. Optional --fit
fetches public Zarr chunks on demand and checks a fresh CPU solve.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from lamina import repair, tiles
from lamina.halfstep import midpoint

from .edge_fit import EdgeVolume
from .edge_score import center
from .large_cases import load
from .match_cases import masks, read_mesh, window
from .match_score import export
from .review_budget import evaluate, largest

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "examples/large.npz"
TABLE = ROOT / "results/large.csv"
RIVALS = ("G", "S5", "GF4CmedK")


def inputs(p, k, s):
    """Crop the approved inner collar exactly as the repair command does."""
    if k.shape != s.shape or (k & s).any() or s.sum() != 160**2:
        raise ValueError("Expected a 160-square target")
    rows, cols = np.where(s)
    r, c = rows.min(), cols.min()
    region = repair.window(
        p,
        k,
        slice(r, r + 160),
        slice(c, c + 160),
        s[r : r + 160, c : c + 160],
        max_side=160,
    )
    if not s[r : r + 160, c : c + 160].all():
        raise ValueError("Inconsistent square")
    known = np.pad(k[region], 8)
    target = np.pad(s[region], 8)
    seed = np.full((*target.shape, 3), -1.0)
    seed[known] = p[region][k[region]]
    return seed, known, target


def digest(cache, keys):
    hashes = {
        key: hashlib.sha256((cache / key).read_bytes()).hexdigest()
        for key in sorted(keys)
    }
    return hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()


def refit(seed, k, s, folder, expected, ct_key=None):
    """Check raw CT dependencies before comparing with cached predictions."""
    vol = EdgeVolume(folder, key=ct_key)
    a, b = tiles.fit(seed, k, s, vol)
    if digest(folder, vol.seen | {vol.key + "/.zarray"}) != expected:
        raise ValueError("Different CT block set or data")
    return a[s].astype("f4"), b[s].astype("f4")


def panels(mesh, selected=None):
    current = None
    for name, row in load().items():
        if selected and name != selected:
            continue
        case = row["case"]
        if case["surface"] != current:
            current = case["surface"]
            xyz = read_mesh(mesh, current)
        p, n = window(xyz, case)
        p, n = p.astype("f4"), n.astype("f4")
        if (
            "mesh_sha256" in row
            and hashlib.sha256(p.astype("<f4").tobytes()).hexdigest()
            != row["mesh_sha256"]
        ):
            raise ValueError("Different chart draw")
        k, s = masks(case)
        seed, known, target = inputs(p, k, s)
        key = hashlib.sha256(seed.astype("<f8").tobytes()).hexdigest()
        yield key, row, p, n, k, s, seed, known, target


def build(mesh, predictions, dest, *, records=panels):
    """Pack results by exact solver input. Narrow and wide rim duplicates share one fit."""
    pack = {}
    for key, row, *_ in records(mesh):
        if key + "_V1" in pack:
            continue
        path = predictions / (row["case"]["name"] + ".npz")
        files = json.loads(path.with_suffix(".json").read_text())
        pack[key + "_blocks"] = len(files) - 1
        pack[key + "_digest"] = hashlib.sha256(
            json.dumps(files, sort_keys=True).encode()
        ).hexdigest()
        with np.load(path) as a:
            for field in ("V1", "Polish", "v1_sec", "polish_sec"):
                pack[key + "_" + field] = a[field]
    with dest.open("xb") as f:
        np.savez_compressed(f, **pack)


def replay(
    mesh,
    bundle=BUNDLE,
    selected=None,
    out=None,
    fit=False,
    cache=None,
    *,
    records=panels,
):
    if out and records is not panels:
        raise ValueError("Mesh export requires the PHerc0139 chart scale")
    if out:
        out.mkdir(parents=True, exist_ok=False)
        (out / "CREDITS.txt").write_text(
            "PHerc0139 t2 L0. G. Angelotti et al., Vesuvius Challenge, 2026. CC BY-NC 4.0. Published masks by nestorvfx. Local crops only.\nhttps://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\n"
        )
    seen = set()
    with np.load(bundle) as buf:
        for key, row, p, n, k, s, seed, known, target in records(mesh, selected):
            case = row["case"]
            name = case["name"]

            def read(field, key=key):
                return buf[key + "_" + field]

            sha = str(read("digest"))
            a, b = read("V1"), read("Polish")
            if fit and key not in seen:
                with TemporaryDirectory() as tmp:
                    actual = refit(
                        seed, known, target, cache or Path(tmp), sha, case.get("ct")
                    )
                for got, ref in zip(actual, (a, b), strict=True):
                    np.testing.assert_allclose(got, ref, rtol=0, atol=0.002)
            seen.add(key)
            base = {
                "case": name,
                "panel": row.get("panel", "draw" if "G" not in row else "matched"),
                "location": "_".join(map(str, center(case))),
                "cells": int(s.sum()),
            }
            if "G" in row:
                for m in (*RIVALS, "RF", "E"):
                    r = row[m]
                    yield dict(
                        **base,
                        method=m,
                        score=round(100 * r["score"], 5),
                        coverage=r["coverage"],
                        wrong=r["wrong_sheet"],
                        bad="",
                        missing="",
                        largest="",
                        fixed_vs_v1="",
                        added_vs_v1="",
                        seconds=row["published_seconds"].get(m, ""),
                        blocks="",
                        ct_sha256="",
                        source=r["source"],
                    )
            fits = {}
            for m, xyz in [("V1", a), ("Full", b), ("Large", midpoint(a, b))]:
                if xyz.shape != (s.sum(), 3) or not np.isfinite(xyz).all():
                    raise ValueError("Invalid output")
                q = np.full_like(p, -1)
                q[k] = p[k]
                q[s] = xyz
                fits[m] = q
                bad, score, miss = evaluate(p, n, q, k, s, s, case["spacing_vox"])
                if m == "V1":
                    initial = bad
                yield dict(
                    **base,
                    method=m,
                    score=score,
                    coverage=round(1 - miss / s.sum(), 6),
                    wrong=round(bad.sum() / s.sum(), 7),
                    bad=int(bad.sum()),
                    missing=miss,
                    largest=largest(bad),
                    fixed_vs_v1=int((initial & ~bad).sum()),
                    added_vs_v1=int((bad & ~initial).sum()),
                    seconds=round(
                        float(read("v1_sec" if m == "V1" else "polish_sec")), 3
                    ),
                    blocks=int(read("blocks")),
                    ct_sha256=sha,
                    source="local",
                )
            if out:
                export(out, case, p, k, s, fits)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--mesh",
        type=Path,
        required=True,
        help="Cache for the four public mesh directories",
    )
    ap.add_argument("--case", choices=list(load()))
    ap.add_argument("--out", type=Path, help="New directory for local tifxyz crops")
    ap.add_argument(
        "--fit", action="store_true", help="Recompute the proposals from CT"
    )
    ap.add_argument("--cache", type=Path, help="Keep fetched CT blocks for reuse")
    args = ap.parse_args()
    rows = list(
        replay(
            args.mesh, selected=args.case, out=args.out, fit=args.fit, cache=args.cache
        )
    )
    with TABLE.open(newline="") as f:
        expected = [
            r for r in csv.DictReader(f) if not args.case or r["case"] == args.case
        ]
    if not rows or expected != [{k: str(v) for k, v in r.items()} for r in rows]:
        raise ValueError("Replay differs from the published ledger")
    for panel in ("matched", "draw"):
        for m in (*RIVALS, "V1", "Full", "Large"):
            sub = [r for r in rows if r["panel"] == panel and r["method"] == m]
            if sub:
                print(
                    panel,
                    m,
                    "score",
                    round(np.mean([r["score"] for r in sub]), 2),
                    "failures",
                    sum(r["wrong"] > 0.10 for r in sub),
                    "of",
                    len(sub),
                )
    print(len(rows), "verified rows")


if __name__ == "__main__":
    main()
