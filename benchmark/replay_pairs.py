"""Rebuild all 22 geometric blends and measure the supplied and new surfaces offline."""

import argparse
import contextlib
import csv
import hashlib
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from lamina import cli, combine

# Import the same forward metric as the full CT experiment.
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from guided_test import measure

ROOT = HERE.parent
METHODS = ("PF_CT", "Adaptive", "Mean", "Blend")
PACK_SHA256 = "db34c16eaa12aef6dd665e4e9f63a1d1f26763e5771cf9f70b482627a91dc7cf"


def sha_xyz(q):
    return hashlib.sha256(q.astype("<f4").tobytes()).hexdigest()


def solve(folder, dest):
    """Only two tifxyz files and the masks go to the public solver."""
    with contextlib.redirect_stdout(io.StringIO()):
        combine.main(
            [
                "--adaptive",
                str(folder / "Adaptive.tifxyz"),
                "--papyrus",
                str(folder / "pf.tifxyz"),
                "--known",
                str(folder / "known.png"),
                "--solve",
                str(folder / "area.png"),
                "--out",
                str(dest),
            ]
        )


def compare(root, entry, dest):
    name = entry["name"]
    case = root / name
    meta = json.loads((case / "case.json").read_text())
    level = int(entry["ct"].split("/")[-1])
    if level != meta["level"] or entry["ct"] != meta["ct"]:
        raise ValueError(f"{name}: CT frame changed")
    a, b, result = [
        cli._sheet(d)[0] for d in (case / "Adaptive.tifxyz", case / "pf.tifxyz", dest)
    ]
    exact = sha_xyz(result) == meta["expected_xyz_sha256"]
    k, s = [
        cli._read_region(case / mask, a.shape[:2]) for mask in ("known.png", "area.png")
    ]
    if s.sum() != 1600 or k.sum() != 3300 or not np.array_equal(result[~s], a[~s]):
        raise ValueError(f"{name}: changed rim or wrong vertex count")
    factor = 2**level
    pf, ad, combined = [
        ((q.astype(float) - (factor - 1) / 2) / factor).astype("f4")
        for q in (b, a, result)
    ]
    simple = ((pf.astype(float) + ad) / 2).astype("f4")
    with np.load(root / "evaluation" / (name + ".npz"), allow_pickle=False) as ref:
        p, n = ref["P"], ref["N"]
        spacing = float(ref["spacing_vox"])
        if (
            int(ref["level"]) != level
            or sha_xyz(p) != entry["xyz_sha256"]
            or not np.array_equal(ref["S"], s)
            or not np.array_equal(ref["K"], k)
            or not np.array_equal(ad[k], p[k])
        ):
            raise ValueError(f"{name}: inconsistent reference geometry")
    return [
        measure(p, n, q, k, s, s, spacing)["score"] for q in (pf, ad, simple, combined)
    ], exact


def run(tmp, output):
    data = (ROOT / "examples" / "paired.zip").read_bytes()
    if hashlib.sha256(data).hexdigest() != PACK_SHA256:
        raise ValueError("Use the matching examples/paired.zip from this revision")
    with zipfile.ZipFile(io.BytesIO(data)) as pack:
        pack.extractall(tmp)
    root = tmp / "paired"
    manifest = json.loads((HERE / "region_manifest.json").read_text())
    if len({e["name"] for e in manifest}) != len(manifest) or len(manifest) != 22:
        raise ValueError("Expected 22 distinct regions")
    output.mkdir(parents=True, exist_ok=False)
    for entry in manifest:
        name = entry["name"]
        solve(root / name, output / (name + ".tifxyz"))
    # Open scoring arrays and published scores only after all outputs are fixed.
    with (ROOT / "results" / "auto.csv").open(newline="") as src:
        published = {
            (r["case"], r["method"]): float(r["score"]) for r in csv.DictReader(src)
        }
    print(f"{'Case':<29}" + "".join(f"{m:>10}" for m in METHODS))
    rows, exact, largest = [], 0, 0.0
    for entry in manifest:
        name = entry["name"]
        scores, match = compare(root, entry, output / (name + ".tifxyz"))
        largest = max(
            largest, *(abs(v - published[name, m]) for m, v in zip(METHODS, scores))
        )
        rows.append(scores)
        exact += int(match)
        print(f"{name:<29}" + "".join(f"{v:10.3f}" for v in scores))
    arr = np.asarray(rows)
    print(f"{'Mean over gaps':<29}" + "".join(f"{v:10.3f}" for v in arr.mean(axis=0)))
    for m, col in zip(METHODS[:-1], arr.T[:-1]):
        print(f"Blend beats {m} on {(arr[:, -1] > col).sum()}/{len(rows)}")
    print(
        f"{exact}/22 exact XYZ hashes. Maximum score difference from auto.csv {largest:.5f}"
    )
    if not np.isfinite(arr).all() or largest > 0.01:
        raise ValueError("Replayed scores differ by more than 0.01 points")
    if exact < 22:
        print(
            "Some coordinates differ at float32 precision. Check dependency versions."
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, help="Keep all 22 tifxyz outputs in a new directory"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        run(tmp, args.out or tmp / "blends")


if __name__ == "__main__":
    main()
