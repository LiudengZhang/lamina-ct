"""Replay the outline of the 893-vertex PHerc0814 gap on 22 previously used locations."""

import argparse
import csv
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np
import zarr
from build_holdouts import thin_plate_fill
from guided_test import load_case, measure
from harness import _signed_error
from run_pf import Cached
from run_pf import repair as pf_repair
from scipy.ndimage import label

from lamina import cli, repair

ROOT = Path(__file__).resolve().parent


def transferred_mask(sheet):
    xyz, _, mask = cli._sheet(sheet)
    _, missing = repair.classify(xyz, mask)
    components, _ = label(missing)
    target = components == components[115, 1196]
    r, c = np.where(target)
    local = target[r.min() : r.max() + 1, c.min() : c.max() + 1]
    if local.shape != (39, 27) or local.sum() != 893:
        raise ValueError("Incorrect PHerc0814 source or vertex mask")
    return np.pad(local, 15)


def trial(row, work, s, folder):
    case = row["name"]
    f = work / "cases2" / case / "arrays.npz"
    meta = json.loads(f.with_name("case.json").read_text())
    k = ~s
    ct, o = load_case(f, work)
    lvl = int(meta["ct"].split("/")[-1])
    scale = 2**lvl
    off = (scale - 1) / 2
    with np.load(f) as z:
        if (
            hashlib.sha256(z["P"].astype("<f4").tobytes()).hexdigest()
            != row["xyz_sha256"]
        ):
            raise ValueError("Unexpected region")
        p, n = z["P"][:69, 6:63], z["N"][:69, 6:63]
    seed = np.where(k[..., None], p, -1.0).astype("f4")
    xyz = np.where(k[..., None], seed * scale + off, -1.0).astype("f4")
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        volume = d / "scan.zarr" / str(lvl)
        zarr.save_array(str(volume), ct, chunks=(128, 128, 128))
        sheet = d / "input.tifxyz"
        cli._write(sheet, xyz, {"scale": [0.05 if lvl == 2 else 0.25] * 2}, None)
        out = d / "out.tifxyz"
        repair.main(
            [
                "--sheet",
                str(sheet),
                "--at",
                "15",
                "19",
                "--volume",
                str(volume),
                "--level",
                str(lvl),
                "--origin",
                *map(str, o),
                "--out",
                str(out),
                "--polish",
            ]
        )
        polished = cli._sheet(out)[0]
        if not np.array_equal(polished[k], xyz[k]):
            raise ValueError("Rim moved")
        polished = ((polished - off) / scale).astype("f4")
    pf = pf_repair(
        seed.copy(), k, s, ct=Cached(meta["ct"], work / "cache"), evidence=None
    )
    flags = pf.export_issues()
    proposed = {
        "ThinPlate": thin_plate_fill(seed.copy(), k, s),
        "PF_CT": pf.apply(seed.copy()),
        "Polish": polished,
    }
    # All proposals have been fixed before comparing with the withheld vertices.
    rows = []
    for method, q in proposed.items():
        q = q.astype("f4")
        if not np.array_equal(q[k], seed[k]) or not np.isfinite(q[s]).all():
            raise ValueError("Invalid proposal")
        metrics = measure(p, n, q, k, s, s, meta["spacing_vox"])
        err = np.abs(
            _signed_error(
                p[s].astype(float), n[s].astype(float), q.astype(float), k | s
            )
        )
        rows.append(
            dict(
                case=case,
                scan=meta["ct"].split("/")[0],
                method=method,
                vertices=int(s.sum()),
                **metrics,
                p90_um=round(float(np.nanpercentile(err, 90) * meta["pitch_um"]), 3),
                pf_warnings=len(flags) if method == "PF_CT" else 0,
            )
        )
        if folder:
            np.save(folder / (case + "_" + method + ".npy"), q)
    print(case, [r["score"] for r in rows], flags, flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sheet", type=Path)
    ap.add_argument("work", type=Path)
    ap.add_argument("--out", type=Path, default=Path("results/irregular.csv"))
    ap.add_argument("--save", type=Path)
    args = ap.parse_args()
    if args.save:
        args.save.mkdir(parents=True, exist_ok=True)
    s = transferred_mask(args.sheet)
    manifest = json.loads((ROOT / "region_manifest.json").read_text())
    rows = [r for m in manifest for r in trial(m, args.work, s, args.save)]
    with args.out.open("w", newline="") as out:
        w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
