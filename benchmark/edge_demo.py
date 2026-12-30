"""Run the w059 edge command from a blank tifxyz and 132 public CT blocks."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from lamina import cli, extend

from . import edge_cases, edge_score, scroll_cache
from .harness import evaluate

WINDOWS = Path(__file__).with_name("edge_windows.json")


def keys(info):
    if info["volume"] != scroll_cache.volume_path("0139", "ct"):
        raise ValueError("Expected PHerc0139 L0")
    coords = set()
    for slab in info["reads_zyx"]:
        lo, hi = np.array(slab, dtype=int)[::-1].T
        coords.update(scroll_cache.chunk_keys(lo, hi, 128))
    if len(coords) != info["chunks"] or len(coords) != 132:
        raise ValueError("Expected all 132 CT blocks")
    return [".zarray", *("/".join(map(str, c)) for c in sorted(coords))]


def prepare(info, cache, fetch):
    """Check every block before opening the local array, including sparse fills."""
    volume = cache / info["volume"]
    required = keys(info)
    if fetch:
        scroll_cache.ensure([info["volume"] + "/.zarray"], cache)
        for i in range(1, len(required), 48):
            scroll_cache.ensure(
                [info["volume"] + "/" + k for k in required[i : i + 48]], cache
            )
    digest = hashlib.sha256()
    for key in required:
        f = volume / key
        if not f.is_file() or (key != ".zarray" and f.stat().st_size != 128**3):
            raise OSError(f"Missing or incomplete {f}. Use --fetch with a fresh cache")
        digest.update(f.read_bytes())
    if digest.hexdigest() != info["sha256"]:
        raise ValueError("The public CT or array metadata differ from this example")
    return volume


def setup(out):
    info = json.loads(WINDOWS.read_text())
    name = info["case"]
    case = edge_cases.load()[name]["case"]
    k, s = edge_cases.masks(case)
    seed = np.full((*s.shape, 3), -1, dtype="f4")
    with np.load(edge_score.BUNDLE) as data:
        seed[k] = data[name + "_P"][k[k | s]]
    out.mkdir(parents=True, exist_ok=False)
    sheet = out / "Input.tifxyz"
    dest = out / "Extension.tifxyz"
    cli._write(sheet, seed, {"scale": [case["pitch_um"] / 47.46] * 2}, None)
    (out / "CREDITS.txt").write_text(
        "PHerc0139 w059 t2, masked L0 CT. G. Angelotti et al., Vesuvius Challenge, 2026. "
        "CC BY-NC 4.0. Task by nestorvfx. Local inspection crops only.\n"
        "https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\n"
    )
    args = [
        "--sheet",
        str(sheet),
        "--at",
        "76",
        "76",
        "--direction",
        "right",
        "--size",
        "80",
        "--strip",
        "64",
    ]
    return info, case, k, s, seed, args, dest


def run(out, cache, fetch):
    info, case, k, s, seed, args, dest = setup(out)
    extend.main([*args, "--preview"])
    volume = prepare(info, cache, fetch)
    extend.main([*args, "--volume", str(volume), "--out", str(dest)])
    actual = cli._sheet(dest)[0]
    np.testing.assert_array_equal(actual[~s], seed[~s])
    with np.load(edge_score.BUNDLE) as data:
        p, n, _, _, surfaces = edge_score.unpack(data, case)
    error = np.linalg.norm(actual[s] - surfaces["V1"][s], axis=1).max()
    if error > 0.01:
        raise ValueError(
            f"Maximum displacement from archived output is {error:.4g} voxels"
        )
    cli._write(
        out / "Reference.tifxyz", p, {"scale": [case["pitch_um"] / 47.46] * 2}, None
    )
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        np.savez(folder / "arrays.npz", P=p, N=n, K=k, S=s)
        (folder / "case.json").write_text(json.dumps(case))
        result = evaluate(folder, actual)
    print("Maximum XYZ difference from saved prediction", float(error), "voxels")
    print(json.dumps(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    parser.add_argument(
        "--cache", type=Path, help="Reuse a CT cache instead of a temporary folder"
    )
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Download missing CT blocks (up to 264 MiB)",
    )
    args = parser.parse_args()
    if not args.fetch and not args.cache:
        parser.error("Use --fetch or supply a populated --cache")
    with TemporaryDirectory() as tmp:
        run(args.out, args.cache or Path(tmp), args.fetch)


if __name__ == "__main__":
    main()
