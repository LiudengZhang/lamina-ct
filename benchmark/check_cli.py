"""Replay automatic repairs through tifxyz, Zarr and the public commands."""

import argparse
import contextlib
import csv
import io
import json
import tempfile
from pathlib import Path

import numpy as np
import zarr
from guided_test import load_case, measure
from PIL import Image

from lamina import cli, combine


def prepare(root, work, f):
    name = f.parent.name
    meta = json.loads(f.with_name("case.json").read_text())
    level = int(meta["ct"].split("/")[-1])
    scale = [0.05] * 2 if level == 2 else [0.25] * 2
    factor = 2**level
    ct, o = load_case(f, work)
    volume = root / "scan.zarr" / str(level)
    arr = zarr.open_array(
        str(volume), shape=ct.shape, dtype=ct.dtype, chunks=(128, 128, 128), mode="w-"
    )
    arr[:] = ct
    arr.attrs.update({"origin_xyz": o.tolist(), "source": meta["ct"]})
    with np.load(f) as z:
        k, s = z["K"], z["S"]
        values = np.full((*k.shape, 3), -1.0, dtype="f4")
        values[k] = z["P"][k] * factor + (factor - 1) / 2
    pf = np.load(work / "baseline" / "ct" / (name + ".npy"))
    cli._write(root / "input.tifxyz", values, {"scale": scale}, None)
    cli._write(
        root / "pf.tifxyz",
        (pf * factor + (factor - 1) / 2).astype("f4"),
        {"scale": scale},
        None,
    )
    for mask, path in ((k, "known.png"), (s, "area.png")):
        Image.fromarray(np.uint8(mask) * 255).save(root / path)
    return o, level


def check(root, work, f):
    meta = json.loads(f.with_name("case.json").read_text())
    name = f.parent.name
    o, level = prepare(root, work, f)
    factor = 2**level
    masks = ["--known", str(root / "known.png"), "--solve", str(root / "area.png")]
    source = [
        "--sheet",
        str(root / "input.tifxyz"),
        "--volume",
        str(root / "scan.zarr" / str(level)),
        "--origin",
        *map(str, o),
        "--level",
        str(level),
        *masks,
    ]
    paths = {m: root / (m + ".tifxyz") for m in ("Adaptive", "Polish", "Blend")}
    with contextlib.redirect_stdout(io.StringIO()):
        for method in ("Adaptive", "Polish"):
            cli.main([*source, "--" + method.lower(), "--out", str(paths[method])])
        combine.main(
            [
                "--adaptive",
                str(paths["Adaptive"]),
                "--papyrus",
                str(root / "pf.tifxyz"),
                *masks,
                "--out",
                str(paths["Blend"]),
            ]
        )
    with np.load(f) as z:
        p, n, k, s = z["P"], z["N"], z["K"], z["S"]
    inp = cli._sheet(root / "input.tifxyz")[0]
    if not (inp[s] == -1).all():
        raise ValueError("Unmasked input")
    rows = []
    for method, path in paths.items():
        xyz = cli._sheet(path)[0]
        if not np.array_equal(xyz[k], inp[k]) or not np.isfinite(xyz[s]).all():
            raise ValueError("Approved coordinate changed or invalid output")
        g = (xyz.astype(float) - (factor - 1) / 2) / factor
        expected = np.load(work / "auto" / (name + "_" + method + ".npy"))
        delta = float(np.max(abs(g[s] - expected[s])))
        score = measure(p, n, g.astype("f4"), k, s, s, meta["spacing_vox"])["score"]
        ref = measure(p, n, expected, k, s, s, meta["spacing_vox"])["score"]
        rows.append(
            {
                "case": name,
                "method": method,
                "level": level,
                "score": score,
                "score_difference": round(score - ref, 5),
                "max_abs_xyz_selected_level": round(delta, 8),
                "fixed_unchanged": True,
            }
        )
    return rows


def run(f):
    with tempfile.TemporaryDirectory() as temp:
        return check(Path(temp), f.parents[2], f)


if __name__ == "__main__":
    from multiprocessing import Pool

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("--out", type=Path, default=Path("results/auto_cli.csv"))
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    files = sorted((args.work / "cases2").glob("*/arrays.npz"))
    if len(files) != 22:
        raise ValueError("Expected 22 regions")
    with Pool(args.workers) as pool:
        rows = [r for group in pool.map(run, files, chunksize=1) for r in group]
    with args.out.open("w", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(
        "Largest absolute score difference",
        max(abs(r["score_difference"]) for r in rows),
    )
