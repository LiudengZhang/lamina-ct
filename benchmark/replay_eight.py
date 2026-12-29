"""Rebuild local tifxyz repairs and replay eight irregular shapes without downloading CT."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from benchmark.replay_pairs import measure
from lamina import cli
from lamina.blend import blend
from lamina.gate import gate

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "benchmark/eight.json").read_text())
BUNDLE = ROOT / "examples/eight.npz"
INPUTS = ("ThinPlate", "Adaptive", "Polish", "PF_CT")
METHODS = (*INPUTS, "Blend", "Gate", "Gate_PF")
CREDIT = """G. Angelotti et al. Vesuvius Challenge – CT Scans of Herculaneum Papyri (2026).
https://scrollprize.org/data#how-to-cite
Cropped and masked PHerc1447 and PHerc1667 traces with derived predictions.
Data and geometry retain CC BY-NC 4.0 https://creativecommons.org/licenses/by-nc/4.0/
Papyrus Fill 0.5.0, upstream Thin Plate and Lamina. See ATTRIBUTION.md and results/eight.md
at https://github.com/LiudengZhang/lamina-ct for software credits and case construction.
"""


def build(work, destination):
    """Pack shared rims and four input repairs. Keep reference targets separate."""
    bundle = {"credits": CREDIT, "manifest": json.dumps(MANIFEST, sort_keys=True)}
    for info in MANIFEST["cases"]:
        name = info["name"]
        with np.load(work / name / "arrays.npz") as ref:
            s, p = ref["S"], ref["P"]
        if (
            hashlib.sha256(s.astype("u1").tobytes()).hexdigest()
            != MANIFEST["mask_sha256"]
        ):
            raise ValueError("Wrong outline")
        bundle["target"] = s
        bundle[name + "_rim"] = p[~s]
        bundle[name + "_reference"] = p[s]
        with np.load(work / name / "proposals.npz") as fits:
            for key in INPUTS:
                if not np.array_equal(fits[key][~s], p[~s]):
                    raise ValueError("Input repair modified its rim")
                bundle[name + "_" + key] = fits[key][s].astype("<f4")
        source = name.split("__")[0]
        meta = json.loads((work / "meshes" / source / "meta.json").read_text())
        bundle[name + "_scale"] = meta["scale"]
    with destination.open("xb") as f:
        np.savez_compressed(f, **bundle)


def write_patches(folder, info, scale, mask, surfaces):
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "case.json").write_text(json.dumps(info, indent=2) + "\n")
    Image.fromarray(mask.astype("u1") * 255).save(folder / "area.png")
    Image.fromarray((~mask).astype("u1") * 255).save(folder / "known.png")
    factor = 2 ** int(info["ct"].split("/")[-1])
    for key, arr in surfaces.items():
        q = (arr.astype(float) * factor + (factor - 1) / 2).astype("f4")
        if key == "input":
            q[mask] = -1
        path = folder / (key + ".tifxyz")
        cli._write(path, q, {"scale": scale.tolist()}, None)
        if not np.array_equal(cli._sheet(path)[0], q):
            raise ValueError("Nonidentical tifxyz export")


def replay(path=BUNDLE, out=None):
    with (ROOT / "results/eight.csv").open() as table:
        expected = {(r["case"], r["method"]): r for r in csv.DictReader(table)}
    if len(expected) != 56:
        raise ValueError("Expected 56 completed trials")
    output = []
    with np.load(path, allow_pickle=False) as pack:
        s = pack["target"]
        if (
            json.loads(str(pack["manifest"])) != MANIFEST
            or s.dtype != bool
            or list(s.shape) != MANIFEST["shape"]
            or hashlib.sha256(s.astype("u1").tobytes()).hexdigest()
            != MANIFEST["mask_sha256"]
        ):
            raise ValueError("Unexpected manifest or target mask")
        if out:
            out.mkdir(parents=True, exist_ok=False)
            (out / "CREDITS.txt").write_text(CREDIT, encoding="utf8")
        k = ~s
        for info in MANIFEST["cases"]:
            name = info["name"]
            seed = np.full(s.shape + (3,), -1, dtype="f4")
            seed[k] = pack[name + "_rim"]

            def fill(key, seed=seed, name=name):
                q = seed.copy()
                q[s] = pack[name + "_" + key]
                return q

            fits = {key: fill(key) for key in INPUTS}
            a, b, p = fits["Adaptive"], fits["PF_CT"], fits["Polish"]
            fits["Blend"] = blend(a, b, k, s).astype("f4")
            fits["Gate"] = gate(a, p, k, s)[0].astype("f4")
            fits["Gate_PF"] = gate(a, p, k, s, b)[0].astype("f4")
            # Only now read the withheld coordinates and compute the normal field.
            ref = fill("reference")
            if (
                hashlib.sha256(ref.astype("<f4").tobytes()).hexdigest()
                != info["xyz_sha256"]
            ):
                raise ValueError("Reference hash differs")
            dy, dx = np.gradient(ref, axis=(0, 1))
            n = np.cross(dx, dy)
            n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
            scores = []
            for key in METHODS:
                q = fits[key]
                metrics = measure(ref, n, q, k, s, s, 122.2 / info["pitch_um"])
                row = expected[(name, key)]
                if (
                    not np.array_equal(q[k], seed[k])
                    or not np.isfinite(q[s]).all()
                    or any(
                        abs(float(row[m]) - value) > 0.001
                        for m, value in metrics.items()
                    )
                ):
                    raise ValueError(f"{name} {key} differs from the archived run")
                scores.append(metrics["score"])
            if out:
                write_patches(
                    out / name,
                    info,
                    pack[name + "_scale"],
                    s,
                    {"input": seed, **fits, "reference": ref},
                )
            output.append(scores)
    return np.array(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="New directory for all local patches")
    parser.add_argument(
        "--build", type=Path, help="Build a new bundle from eight.py --save"
    )
    parser.add_argument("--bundle", type=Path, default=BUNDLE)
    args = parser.parse_args()
    if args.build:
        build(args.build, args.bundle)
    scores = replay(args.bundle, args.out)
    print("Matched all 56 scores, bad-vertex rates and coverage values within 0.001.")
    for key, value in zip(METHODS, scores.mean(axis=0), strict=True):
        print(f"{key:12s} {value:.4f}")
