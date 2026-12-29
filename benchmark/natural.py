"""Rebuild two candidate fills in the public PHerc0814 auto-grown mesh.

Run from the repository root with 'python -m benchmark.natural --gap both'.
Requires the Lamina dependencies, curl >= 7.76 and about 350 MiB free.
Vesuvius Challenge CT and derivative geometry retain CC BY-NC 4.0.
See ATTRIBUTION.md for credits. The source has no reference inside these gaps.
"""

import argparse
import hashlib
import shlex
import tempfile
from pathlib import Path

import numpy as np
import zarr
from scipy import ndimage

from benchmark import build_holdouts, new_b, scroll_cache
from lamina import cli, repair

SOURCE = {
    "surface": "PHerc0814_20250929040153.tifxyz",
    "mesh": "PHerc0814/segments/20250929040153-auto_grown_20250929040153260/mesh/"
    "20250929040153-on-20260309142202-2.399um.tifxyz",
    "sha256": [
        "bdfaf16f2dcf618b2c5f0595d281fba02b9bace66a312a8f500ed386eb0e6046",
        "ffffbe08f4a29c9469be24cb848e689c13838362e8a79dd76b33d2c968041b74",
        "88245a095da884bffe3845e8157af377d3c748fb7a8bdb0e6a87c24d40191523",
        "49396bd106518ed0c6c731bcc7517cdb96eacc331cfdefed90bb1be89c5aa531",
    ],
}

# Row-major first missing vertex, SHA-256 of raw C-order uint8 ZYX crop.
GAPS = {
    1158: (
        (450, 1332),
        "39b7a62d1988d6c34bf50218e7a33ab0edc0caaef065dd9c0a5707dbb3288eb5",
    ),
    893: (
        (115, 1196),
        "253b775e38d69cffd744c9fbfac1901b072a7a21e8678923801c6cfb633fcb68",
    ),
}


def census(xyz):
    """Return each eligible gap in this specific mesh, indexed by area."""
    valid, missing = repair.classify(xyz, None)
    labels, _ = ndimage.label(missing)
    eligible = {}
    for index, (rows, cols) in enumerate(ndimage.find_objects(labels), 1):
        if max(rows.stop - rows.start, cols.stop - cols.start) > repair.MAX_SIDE:
            continue
        target = labels[rows, cols] == index
        r, c = np.unravel_index(target.argmax(), target.shape)
        point = (int(rows.start + r), int(cols.start + c))
        area = int(target.sum())
        try:
            repair.select(xyz, valid, missing, point)
        except ValueError as error:
            print(f"Skip {area} vertices at {point}. {error}")
            continue
        if area in eligible:
            raise ValueError("Expected distinct gap sizes on the reference mesh")
        eligible[area] = point
    if eligible != {n: rc for n, (rc, _) in GAPS.items()}:
        raise ValueError("Unexpected candidate list")
    return valid, missing


def download(work, lo, hi):
    """Use temporary source blocks. Keep only a complete local crop."""
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        cache = Path(tmp)
        new_b.check_meta(cache)
        blocks = list(scroll_cache.chunk_keys(lo, hi, 128))
        keys = [new_b.CT + "/" + "/".join(map(str, block)) for block in blocks]
        print(f"Fetching {len(keys)} CT chunks ({2 * len(keys)} MiB)", flush=True)
        scroll_cache.ensure(keys, cache, workers=5)
        if not all((cache / key).stat().st_size == 128**3 for key in keys):
            raise ValueError("Incomplete CT block")
        array = zarr.open_array(str(cache / new_b.CT), mode="r")
        return array[tuple(map(slice, lo[::-1], hi[::-1]))]


def prepare(work, volume, rim, digest):
    # Transform global L0 mesh coordinates to level 2, then pad by 56 voxels.
    points = (rim.astype(float) - 1.5) / 4
    lo = np.floor(points.min(0)).astype(int) - 56
    hi = np.ceil(points.max(0)).astype(int) + 57
    if volume.exists():
        arr = zarr.open_array(str(volume), mode="r")
        if (
            arr.attrs.get("origin_xyz") != lo.tolist()
            or arr.attrs.get("ct") != new_b.CT
        ):
            raise ValueError("Unexpected crop coordinates")
        ct = arr[:]
    else:
        ct = download(work, lo, hi)
    if (
        ct.shape != tuple((hi - lo)[::-1])
        or ct.dtype != np.uint8
        or hashlib.sha256(ct).hexdigest() != digest
    ):
        raise ValueError("Unexpected CT crop")
    if not volume.exists():
        arr = zarr.open_array(
            str(volume), mode="w-", dtype="u1", shape=ct.shape, chunks=(128, 128, 128)
        )
        arr[:] = ct
        arr.attrs.update({"origin_xyz": lo.tolist(), "ct": new_b.CT})
    return lo


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work", type=Path, default=Path("work/natural"))
    p.add_argument("--gap", choices=("1158", "893", "both"), default="1158")
    args = p.parse_args()
    work = args.work
    sizes = list(GAPS) if args.gap == "both" else [int(args.gap)]
    if any(
        (work / f"gap_{size}.{ext}").exists()
        for size in sizes
        for ext in ("html", "tifxyz")
    ):
        p.error("Choose a fresh --work directory to preserve previous outputs")
    sheet = work / "meshes" / SOURCE["surface"]
    if (sheet / "mask.tif").exists():
        p.error("The public source has no mask.tif. Use a fresh --work directory")
    xyz = build_holdouts.get_mesh(work, SOURCE)
    valid, missing = census(xyz)
    for size in sizes:
        at, digest = GAPS[size]
        known, solve = repair.select(xyz, valid, missing, at)
        volume = work / f"gap_{size}.zarr" / "2"
        origin = prepare(work, volume, xyz[known], digest)
        out, editor = work / f"gap_{size}.tifxyz", work / f"gap_{size}.html"
        cmd = [
            "--sheet",
            str(sheet),
            "--volume",
            str(volume),
            "--level",
            "2",
            "--origin",
            *map(str, origin),
            "--at",
            *map(str, at),
            "--out",
            str(out),
            "--review",
            str(editor),
            "--title",
            f"PHerc0814 · native gap of {size:,} vertices",
        ]
        print(shlex.join(["python", "-m", "lamina.repair", *cmd]), flush=True)
        repair.main(cmd)
        result = cli._sheet(out)[0]
        changed = np.any(result != xyz, axis=2)
        if (
            not np.array_equal(changed, solve)
            or not np.isfinite(result[solve]).all()
            or not np.all(xyz[solve] == -1)
        ):
            raise ValueError("Invalid repair or change outside the gap")
        print(f"{size} missing vertices replaced. All other coordinates unchanged.")
        print(
            "Output XYZ float32 SHA-256",
            hashlib.sha256(result.astype("<f4").tobytes()).hexdigest(),
        )
        print(f"Open {editor} for CT review. A gap may represent a physical tear.")


if __name__ == "__main__":
    main()
