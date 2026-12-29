"""Run a PHerc0139 example on public CT data without downloading the answer mesh.

Inputs: nestorvfx/RectoLocalScrollSolvers, Vesuvius Challenge open data
(CC BY-NC 4.0). Run from the repository root with Python and dependencies installed.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import shlex
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import IncompleteRead
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import tifffile
import zarr
from PIL import Image

from lamina.flow import init

REV = "54435f432b755469c4214105037507f667dd18f9"
EXAMPLES = f"https://raw.githubusercontent.com/nestorvfx/RectoLocalScrollSolvers/{REV}/examples"
CT = (
    "https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/volumes/"
    "20250728140407-9.362um-1.2m-113keV-masked.zarr/0"
)
FILES = ["known.png", "area.png", "sheet.tifxyz/meta.json"] + [
    f"sheet.tifxyz/{a}.tif" for a in "xyz"
]
# SHA-256 for the six files in FILES order, then for the uncompressed ZYX crop.
DIGESTS = {
    "extension_1.9mm": (
        "0d184f6b590dec2c936798a81c2ebc299b514cd395b0998ae61c7627f8e335a2",
        "6ea9228160449073a8d9802224bf63a740720260549416adc048c67ff1306157",
    ),
    "hole_1.9mm": (
        "5f9d6c04c408e1c268bec1ad58fbfa52ca31cfbe5f1c6e7170eb710588cd1e1f",
        "862d4386f2e8558ec5946839d29ec60d821d6350fa407a9e95a8670f6df05ea6",
    ),
}


def fetch(url):
    for attempt in range(4):
        try:
            with urlopen(url, timeout=45) as reply:
                return reply.read()
        except (OSError, IncompleteRead):
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def mesh(path):
    return np.stack([tifffile.imread(path / f"{a}.tif") for a in "xyz"], axis=-1)


def download_crop(lo, hi, expected):
    """Read only chunks intersecting the half-open ZYX box [lo, hi)."""
    meta = json.loads(fetch(f"{CT}/.zarray"))
    schema = {
        "zarr_format": 2,
        "dtype": "|u1",
        "order": "C",
        "dimension_separator": "/",
        "chunks": [128] * 3,
        "compressor": None,
        "filters": None,
    }
    if any(meta[k] != v for k, v in schema.items()):
        raise ValueError("Upstream Zarr encoding changed")
    if np.any(lo < 0) or np.any(hi > meta["shape"]) or np.any(hi <= lo):
        raise ValueError("Bad CT bounds")
    blocks = [range(a // 128, (b - 1) // 128 + 1) for a, b in zip(lo, hi)]
    keys = list(itertools.product(*blocks))
    if len(keys) > 100:
        raise ValueError("Unexpected crop size")
    crop = np.empty(hi - lo, dtype=np.uint8)

    def copy_block(key):
        buf = fetch(CT + "/" + "/".join(map(str, key)))
        block = np.frombuffer(buf, dtype=np.uint8).reshape(128, 128, 128)
        start = 128 * np.asarray(key)
        a, b = np.maximum(start, lo), np.minimum(start + 128, hi)

        def region(o):
            return tuple(slice(x, y) for x, y in zip(a - o, b - o))

        crop[region(lo)] = block[region(start)]

    print(f"Downloading {len(keys)} CT chunks ({2 * len(keys)} MiB)...", flush=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        for i, _ in enumerate(pool.map(copy_block, keys), 1):
            if i % 20 == 0 or i == len(keys):
                print(f"  {i}/{len(keys)} chunks", flush=True)
    if hashlib.sha256(crop).hexdigest() != expected:
        raise ValueError("CT crop checksum mismatch")
    return crop


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=DIGESTS, default="extension_1.9mm")
    parser.add_argument(
        "--work",
        type=Path,
        default=Path("demo_output"),
        help="Parent directory for both examples",
    )
    parser.add_argument(
        "--review",
        action="store_true",
        help="Create a self-contained CT editor for hole_1.9mm",
    )
    args = parser.parse_args()
    if args.review and args.case != "hole_1.9mm":
        parser.error("Use --review with --case hole_1.9mm")
    root = args.work / args.case
    sheet, out = root / "sheet.tifxyz", root / "result.tifxyz"
    volume = root / "ct.zarr" / "0"
    if root.exists():
        parser.error(f"{root} already exists. Choose a new --work folder.")
    print(
        f"Downloading {args.case} masks and approved sheet from {REV[:8]}...",
        flush=True,
    )
    with ThreadPoolExecutor(max_workers=4) as pool:
        inputs = list(pool.map(fetch, [f"{EXAMPLES}/{args.case}/{f}" for f in FILES]))
    digest, ct_digest = DIGESTS[args.case]
    if hashlib.sha256(b"".join(inputs)).hexdigest() != digest:
        raise ValueError("Mesh or mask checksum mismatch")
    root.mkdir(parents=True)
    sheet.mkdir()
    for name, content in zip(FILES, inputs):
        (root / name).write_bytes(content)
    known, solve = (np.asarray(Image.open(root / f)) > 0 for f in FILES[:2])
    original = mesh(sheet)
    start = init(np.where(known[..., None], original, -1.0).astype(float), known, solve)
    points = start[known | solve]
    lo = np.floor(points.min(0)).astype(int) - 65
    hi = np.ceil(points.max(0)).astype(int) + 66
    crop = download_crop(lo[::-1], hi[::-1], ct_digest)
    local = zarr.open_array(
        str(volume),
        mode="w-",
        shape=crop.shape,
        dtype="u1",
        chunks=(128, 128, 128),
        zarr_version=2,
    )
    local[:] = crop
    local.attrs.update({"origin_xyz": lo.tolist(), "source": CT, "sha256": ct_digest})
    del crop

    cmd = [
        sys.executable,
        "-m",
        "lamina",
        "--sheet",
        str(sheet),
        "--known",
        str(root / "known.png"),
        "--solve",
        str(root / "area.png"),
        "--volume",
        str(volume),
        "--origin",
        *map(str, lo),
        "--out",
        str(out),
    ]
    if args.review:
        cmd.extend(
            [
                "--review",
                str(root / "review.html"),
                "--title",
                "PHerc0139 · 1.9 mm enclosed gap · 20250728140407",
            ]
        )
    print(shlex.join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    result = mesh(out)
    if not np.array_equal(result[~solve], original[~solve]):
        raise ValueError("An input vertex outside the solve region changed")
    if not (
        np.isfinite(result[solve]).all()
        and np.all(result[solve] >= lo)
        and np.all(result[solve] < hi)
    ):
        raise ValueError("Target contains missing or out-of-volume coordinates")
    print(
        f"Checked {int(solve.sum())} target coordinates and unchanged non-target geometry."
    )
    print(
        "To inspect, open the result in VC3D against the full PHerc0139 volume 20250728140407."
    )
    print(
        "Check continuity across the mask boundary in XY sections. Coordinates are global XYZ."
    )
    print(
        "For an independent rerun on this saved crop, repeat the printed command with a new --out."
    )


if __name__ == "__main__":
    main()
