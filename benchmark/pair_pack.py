"""Build examples/paired.zip from the 22 completed runs in NEW_REGIONS.md.

From the repository root, run
    python -m benchmark.pair_pack ../prospective --out /tmp/paired.zip
Only the Lamina dependencies are needed once auto_compare.py has finished.
"""

import argparse
import csv
import hashlib
import json
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np
from PIL import Image

from lamina import cli, combine

ROOT = Path(__file__).resolve().parents[1]
BUCKET = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"
ATLAS = "https://huggingface.co/datasets/Qualzz20/ATLAS-15k"
README = r"""# Two proposals for each of 22 gaps

Install [Lamina](https://github.com/LiudengZhang/lamina-ct) with Python 3.11+
and run these commands from the repository root. The first replay reads the
ZIP directly. The single-case example writes a new mesh for inspection.

```sh
python -m pip install -r requirements.txt
python -m benchmark.replay_pairs
python -m zipfile -e examples/paired.zip .
p=paired/pherc0814_46527__next_03
python -m lamina.combine --adaptive "$p/Adaptive.tifxyz" --papyrus "$p/pf.tifxyz" \
  --known "$p/known.png" --solve "$p/area.png" --out combined.tifxyz
```

Choose any of the 22 case directories and a fresh output path. The two input
surfaces are completed Lamina Adaptive and Papyrus Fill CT 0.5.0 proposals.
This replays the blend and scoring without downloading CT or installing
Papyrus Fill. [Full tracing protocol](https://github.com/LiudengZhang/lamina-ct/blob/main/benchmark/NEW_REGIONS.md)

## Coordinates and checks

Each 70 × 70 grid holds global level-zero XYZ. White pixels in known.png
mark 3,300 fixed vertices. White pixels in area.png mark 1,600 editable
vertices. Each case.json gives the CT path, scoring level, source surface,
zero-based chart origin [row, column], scores and any Papyrus Fill warnings.
ATLAS windows sample every second source vertex with nominal scale 0.25.
The chart origin locates vertices in the source grid. It is independent of
the CT crop. For PHerc0814 convert XYZ to scoring level 2 by subtracting
1.5 and dividing by 4. Other scans use level 0 directly.

Keep evaluation/ separate from the solver. Its NPZ files contain the published
geometry P in scoring voxels, unit normals N, fixed and target masks K and S,
level and nominal layer spacing in scoring voxels. Scores measure geometry
on a 0–100 scale. The expected_xyz_sha256 digest covers the complete output
XYZ array in level-zero coordinates, little-endian float32, C order, shape
(70, 70, 3). Numerical libraries can affect the last bits. The weak-support
warning for pherc1447_w062__next_04 is retained. Check each proposal against
the original CT before adopting it.

## Sources and terms

Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà,
Johannes Rudolph, Paul Tafforeau, Alessandro Mirone and colleagues.
[Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://scrollprize.org/data#how-to-cite)
(2026). Vesuvius Challenge [open data](https://github.com/ScrollPrize/open-data).
Liudeng Zhang cropped and masked traces, transformed coordinates, computed
normals and generated alternative repairs from public CT using Lamina and
[Papyrus Fill](https://github.com/bullardji/papyrus-fill/tree/4c1baa3a8063ba91cecbcdbe501c4a8a2be9ed86).
These derived data are released under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
Retain attribution and the license, indicate changes and respect the
noncommercial restriction. [Detailed credits](https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md)

Twelve cases use geometry from [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k)
by Qualzz20. The collection is MIT licensed. See ATLAS-LICENSE.txt.
The Vesuvius Challenge data retain their own terms.
"""


def digest(xyz):
    return hashlib.sha256(np.asarray(xyz, dtype="<f4").tobytes()).hexdigest()


def write_case(root, work, row, records):
    name = row["name"]
    folder = root / name
    folder.mkdir()
    level = int(row["ct"].split("/")[-1])
    scale = [0.05 if level == 2 else 0.25] * 2
    factor = 2**level

    def prediction(method):
        xyz = np.load(work / "auto" / f"{name}_{method}.npy")
        return (xyz * factor + (factor - 1) / 2).astype("f4")

    for method, path in (("Adaptive", "Adaptive.tifxyz"), ("PF_CT", "pf.tifxyz")):
        cli._write(folder / path, prediction(method), {"scale": scale}, None)
    with np.load(work / "cases2" / name / "arrays.npz") as z:
        k, s, p, n = (z[a] for a in ("K", "S", "P", "N"))
    if digest(p) != row["xyz_sha256"] or k.sum() != 3300 or s.sum() != 1600:
        raise ValueError(f"Unexpected geometry for {name}")
    for mask, path in ((k, "known.png"), (s, "area.png")):
        Image.fromarray(mask.astype("u1") * 255).save(folder / path)
    expected = prediction("Blend")
    out = root.parent / f"{name}.tifxyz"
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
            str(out),
        ]
    )
    actual = cli._sheet(out)[0]
    if digest(actual) != digest(expected):
        raise ValueError(f"Output differs from published run for {name}")

    flags = json.loads((work / "baseline" / "ct" / f"{name}.json").read_text())["flags"]
    if len(flags) != int(records["PF_CT"]["pf_warning_count"]):
        raise ValueError(f"Papyrus Fill warnings differ for {name}")
    spacing = 122.2 / row["pitch_um"]
    meta = dict(
        row,
        level=level,
        scale=scale,
        spacing_vox=spacing,
        ct_metadata=BUCKET + row["ct"] + "/.zarray",
        surface_source=ATLAS if "shard" in row else BUCKET + row["mesh"] + "/meta.json",
        pf_warnings=flags,
        expected_xyz_sha256=digest(expected),
        scores={m: float(records[m]["score"]) for m in ("Adaptive", "PF_CT", "Blend")},
    )
    (folder / "case.json").write_text(json.dumps(meta, indent=2) + "\n")
    np.savez(
        root / "evaluation" / f"{name}.npz",
        P=p,
        N=n,
        K=k,
        S=s,
        spacing_vox=spacing,
        level=level,
    )


def build(work, out):
    manifest = json.loads((ROOT / "benchmark/region_manifest.json").read_text())
    scores = {}
    with (ROOT / "results/auto.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            scores.setdefault(row["case"], {})[row["method"]] = row
    if len(scores) != 22 or set(scores) != {row["name"] for row in manifest}:
        raise ValueError("Case list mismatch")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp) / "paired"
        (root / "evaluation").mkdir(parents=True)
        (root / "README.md").write_text(README, encoding="utf-8")
        terms = (ROOT / "LICENSE").read_text().split("Permission is hereby", 1)[1]
        (root / "ATLAS-LICENSE.txt").write_text(
            "ATLAS-15k by Qualzz20\n"
            + ATLAS
            + "\n\nMIT License\n\nPermission is hereby"
            + terms
        )
        for row in manifest:
            write_case(root, work, row, scores[row["name"]])
        with ZipFile(out, "x") as archive:
            for f in sorted(root.rglob("*")):
                if f.is_file():
                    archive.writestr(
                        ZipInfo(f.relative_to(temp).as_posix()),
                        f.read_bytes(),
                        compress_type=ZIP_DEFLATED,
                    )
    print(out, out.stat().st_size, hashlib.sha256(out.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "examples/paired.zip")
    args = parser.parse_args()
    build(args.work, args.out)
