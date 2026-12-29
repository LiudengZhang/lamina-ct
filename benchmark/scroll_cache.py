"""Fetch Zarr v2 chunks for the open RectoLocalScrollSolvers examples.

Uses numpy, numcodecs and curl >=7.76. No access keys required.
Crops use the published thin-plate extrapolations, plus extra z padding on
the curved one-sided development example. The padding only controls I/O.
"""

import itertools
import json
import subprocess
import tempfile
import warnings
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from numcodecs import blosc

HERE = Path(__file__).resolve().parent
ROOT = HERE / "solvers"
CACHE = HERE / "cache"
VOLUMES = {"0139": "20250728140407", "0211": "20250821151803"}
SERVER = "https://vesuvius-challenge-open-data.s3.amazonaws.com"


def cases(root=ROOT):
    """Return arrays.npz paths in deterministic order."""
    return sorted((Path(root) / "examples").glob("*/arrays.npz")) + sorted(
        (Path(root) / "benchmark/finetune_pherc0211/cases").glob("*/arrays.npz")
    )


def volume_path(scroll, kind):
    v = VOLUMES[scroll]
    if kind == "ct":
        return f"PHerc{scroll}/volumes/{v}-9.362um-1.2m-113keV-masked.zarr/0"
    if kind == "m7":
        return f"PHerc{scroll}/representations/predictions/surfaces/{v}-surface-20260413222639-surface-m7-L0-th0.2.zarr/0"
    raise ValueError(kind)


def case_box(case, margin=56):
    f = Path(case)
    if f.is_dir():
        f = f / "arrays.npz"
    name = json.loads((f.parent / "case.json").read_text())["name"]
    scroll = "0211" if name.lower().startswith("pherc0211") else "0139"
    with np.load(f) as a:
        pts = a["E"][a["K"] | a["S"]]
    lo = np.floor(pts.min(0)).astype(int) - margin
    hi = np.ceil(pts.max(0)).astype(int) + margin + 1
    # Curved foreground on the one-sided 3.8 mm extension requires a wider search in z.
    if name == "pherc0211__1_extension":
        hi[2] += 230
    return scroll, lo, hi


def chunk_keys(lo, hi, s):
    """Map an xyz box to intersecting zyx chunk coordinates."""
    yield from itertools.product(
        *(range(a, b + 1) for a, b in zip(lo[::-1] // s, (hi[::-1] - 1) // s))
    )


def ensure(keys, cache=CACHE, workers=6):
    """Fetch public Zarr blocks. Mark verified sparse fills and reject other errors."""
    paths = []
    for key in dict.fromkeys(keys):
        if (
            not key.startswith("PHerc")
            or ".." in key
            or not all(c.isalnum() or c in "/._-" for c in key)
        ):
            raise ValueError(f"Invalid data key: {key}")
        target = Path(cache) / key
        if target.is_file() and target.stat().st_size > 0:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        paths.append((SERVER + "/" + key, target))
    if not paths:
        return
    with tempfile.TemporaryDirectory(dir=cache) as temp:
        spec = "".join(
            f'url = "{url}"\noutput = "{i}"\n' for i, (url, _) in enumerate(paths)
        )
        run = subprocess.run(
            [
                "curl",
                "--parallel",
                "--parallel-max",
                str(workers),
                "--location",
                "--silent",
                "--show-error",
                "--fail-with-body",
                "--retry",
                "4",
                "--max-time",
                "90",
                "--write-out",
                "%{http_code} %{url_effective}\n",
                "--config",
                "-",
            ],
            cwd=temp,
            input=spec,
            text=True,
            check=False,
            stdout=subprocess.PIPE,
        )
        codes = {
            line.split(" ", 1)[1]: line.split(" ", 1)[0]
            for line in run.stdout.splitlines()
            if " " in line
        }
        missing = []
        for i, (url, target) in enumerate(paths):
            f = Path(temp) / str(i)
            if (
                codes.get(url) == "404"
                and f.is_file()
                and "/volumes/" in url
                and not url.endswith(".zarray")
            ):
                info = json.loads((target.parents[2] / ".zarray").read_text())
                msg = ET.parse(f).getroot()
                if (
                    msg.findtext("Code") == "NoSuchKey"
                    and msg.findtext("Key") == url[len(SERVER) + 1 :]
                    and info["fill_value"] == 0
                    and info["dtype"] == "|u1"
                    and not info["compressor"]
                ):
                    warnings.warn(f"Sparse Zarr fill, verified S3 NoSuchKey: {url}")
                    target.with_name(target.name + ".sparse").write_bytes(
                        f.read_bytes()
                    )
                    f.write_bytes(bytes(int(np.prod(info["chunks"]))))
                    f.replace(target)
                    continue
            if codes.get(url) == "200" and f.is_file() and f.stat().st_size:
                f.replace(target)
            else:
                missing.append(url)
        if missing:
            raise OSError(f"Missing {len(missing)} chunks, first URL: {missing[0]}")


def metadata(scroll, kind, cache=CACHE):
    p = volume_path(scroll, kind)
    ensure([p + "/.zarray"], cache)
    m = json.loads((Path(cache) / p / ".zarray").read_text())
    if (
        m["dtype"] != "|u1"
        or m["order"] != "C"
        or m["dimension_separator"] != "/"
        or m["filters"]
        or len(set(m["chunks"])) != 1
        or (m["compressor"] or {}).get("id") not in (None, "blosc")
    ):
        raise ValueError(f"Unsupported Zarr schema: {m}")
    return p, m["chunks"][0], m["compressor"] is not None, np.asarray(m["shape"][::-1])


def fetch(case, kind="m7", cache=CACHE, margin=56):
    scroll, lo, hi = case_box(case, margin)
    p, s, _compressed, shape = metadata(scroll, kind, cache)
    if np.any(lo < 0) or np.any(hi > shape):
        raise ValueError("out of range")
    ensure([p + "/" + "/".join(map(str, k)) for k in chunk_keys(lo, hi, s)], cache)


def load_crop(case, kind="m7", cache=CACHE, margin=56):
    """Return (volume_zyx uint8, xyz_origin integer array) in the L0 voxel grid."""
    scroll, lo, hi = case_box(case, margin)
    p, s, compressed, _shape = metadata(scroll, kind, cache)
    fetch(case, kind, cache, margin)
    vol = np.empty(tuple((hi - lo)[::-1]), dtype=np.uint8)
    for k in chunk_keys(lo, hi, s):
        f = Path(cache) / p / ("/".join(map(str, k)))
        b = f.read_bytes()
        if compressed:
            b = blosc.decompress(b)
        if len(b) != s**3:
            raise OSError(f"Wrong chunk length: {f}")
        block = np.frombuffer(b, dtype="u1").reshape((s, s, s))
        origin = np.asarray(k) * s
        start = np.maximum(lo[::-1], origin)
        stop = np.minimum(hi[::-1], origin + s)
        dst = tuple(map(slice, start - lo[::-1], stop - lo[::-1]))
        src = tuple(map(slice, start - origin, stop - origin))
        vol[dst] = block[src]
    return vol, lo


if __name__ == "__main__":
    import sys

    for what in sys.argv[1:] or ["m7", "ct"]:
        for file in cases():
            print("Fetching", what, file, flush=True)
            v, offset = load_crop(file, what)
            print(v.shape, offset, v.min(), v.max(), v.mean(), flush=True)
            del v
