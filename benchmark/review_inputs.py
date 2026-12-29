"""Offline Adaptive inputs and separate reference geometry for 87 simulated gaps."""

import argparse
import hashlib
import io
import json
from itertools import islice
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import tifffile

from benchmark import review_budget as budget
from benchmark.replay_pairs import PACK_SHA256

EXAMPLES = budget.ROOT / "examples"
BUNDLE = EXAMPLES / "review57.npz"
PAIRED = EXAMPLES / "paired.zip"
CREDITS = """Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà,
Johannes Rudolph, Paul Tafforeau, Alessandro Mirone and colleagues.
Vesuvius Challenge – CT Scans of Herculaneum Papyri (2026).
https://scrollprize.org/data#how-to-cite
https://github.com/ScrollPrize/open-data
Lamina cropped and masked published traces, transformed coordinates and predicted
repairs from CT. The archive contains no raw CT. The scans and derived geometry
retain CC BY-NC 4.0 https://creativecommons.org/licenses/by-nc/4.0/
Keep attribution and license, indicate changes and respect noncommercial terms.
ATLAS-15k by Qualzz20 supplied 26 surfaces under the included MIT license.
https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md
See manifest for scan paths, chart identifiers and row/column origins.
Adaptive holds proposals in selected-level voxels. reference_target holds
withheld positions for evaluation only, in row-major target-mask order.
"""


def normals(p):
    dy, dx = np.gradient(p, axis=(0, 1))
    n = np.cross(dx, dy)
    return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)


def build(parent, out):
    """Pack the first three groups. All cases use the same centered mask."""
    manifest, fits, refs = [], [], []
    mask = np.zeros((70, 70), bool)
    mask[15:55, 15:55] = True
    for panel, name, q, p, n, k, s, _ in islice(budget.cases(parent), 57):
        path = parent / panel / "cases2" / name / "case.json"
        info = json.loads(path.read_text())
        if not (
            panel in ("freshA", "freshB", "atlas")
            and name == info["name"]
            and q.dtype == p.dtype == np.float32
            and np.array_equal(s, mask)
            and np.array_equal(k, ~mask)
            and np.array_equal(p[k], q[k])
            and np.array_equal(n, normals(p))
        ):
            raise ValueError(f"Unexpected inputs for {name}")
        manifest.append({"panel": panel, **info})
        fits.append(q)
        refs.append(p[s])
    if len({entry["name"] for entry in manifest}) != 57:
        raise ValueError("Expected all 57 earlier cases")
    with ZipFile(PAIRED) as archive:
        license_text = archive.read("paired/ATLAS-LICENSE.txt").decode()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("xb") as f:
        np.savez_compressed(
            f,
            credits=CREDITS,
            atlas_license=license_text,
            manifest=json.dumps(manifest, sort_keys=True),
            target=mask,
            Adaptive=np.stack(fits),
            reference_target=np.stack(refs),
        )


def earlier(path=BUNDLE):
    with np.load(path, allow_pickle=False) as data:
        info = json.loads(str(data["manifest"]))
        target = data["target"]
        fits = data["Adaptive"]
        refs = data["reference_target"]
    if not (
        len(info) == 57
        and target.shape == (70, 70)
        and target.dtype == bool
        and target.sum() == 1600
        and fits.shape == (57, 70, 70, 3)
        and refs.shape == (57, 1600, 3)
    ):
        raise ValueError("Unexpected review57 layout")
    for entry, q, ref in zip(info, fits, refs, strict=True):
        p = q.copy()
        p[target] = ref
        yield (
            entry["panel"],
            entry["name"],
            q,
            p,
            normals(p),
            ~target,
            target.copy(),
            entry["spacing_vox"],
        )


def later():
    """Recover the 22 selected-level proposals without extracting any files."""
    data = PAIRED.read_bytes()
    if hashlib.sha256(data).hexdigest() != PACK_SHA256:
        raise ValueError("Unexpected paired.zip digest")
    manifest = json.loads((budget.HERE / "region_manifest.json").read_text())
    with ZipFile(io.BytesIO(data)) as archive:
        for info in sorted(manifest, key=lambda x: x["name"]):
            name = info["name"]
            base = f"paired/{name}/Adaptive.tifxyz"
            xyz = np.stack(
                [
                    tifffile.imread(io.BytesIO(archive.read(f"{base}/{axis}.tif")))
                    for axis in "xyz"
                ],
                axis=2,
            )
            with np.load(
                io.BytesIO(archive.read(f"paired/evaluation/{name}.npz")),
                allow_pickle=False,
            ) as ref:
                factor = 2 ** int(ref["level"])
                q = ((xyz.astype(float) - (factor - 1) / 2) / factor).astype("f4")
                p, n, k, s = (ref[key] for key in ("P", "N", "K", "S"))
                spacing = float(ref["spacing_vox"])
            if not np.array_equal(q[k], p[k]):
                raise ValueError(f"Coordinate frame mismatch in {name}")
            yield "prospective", name, q, p, n, k, s, spacing


def cases():
    """Yield the same ordered tuples as review_budget.cases, with no workdirs."""
    yield from earlier()
    yield from later()
    yield from budget.irregular()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--build",
        type=Path,
        required=True,
        help="Parent of the three earlier work directories",
    )
    parser.add_argument("--out", type=Path, required=True, help="New NPZ path")
    args = parser.parse_args()
    build(args.build, args.out)
