"""Rebuild eight intact windows with the larger PHerc0814 gap outline."""

import argparse
import csv
import hashlib
import json
import tempfile
from pathlib import Path

import build_holdouts as b
import new_a
import numpy as np
import quilt
from guided_test import measure
from run_pf import Cached, repair
from scipy import ndimage

from benchmark import natural
from lamina import alternative, blend, gate, polish, support
from lamina.repair import BrokenRim, window

HERE = Path(__file__).resolve().parent
BASE = Path(b.__file__).resolve().parent
SEED = 202612291158
SOURCES = (new_a.SOURCE, b.SOURCES["1667"])


def outline(work):
    xyz = b.get_mesh(work, natural.SOURCE)
    labels, _ = ndimage.label((xyz == -1).all(-1))
    mask = labels == labels[450, 1332]
    r, c = np.where(mask)
    mask = mask[r.min() : r.max() + 1, c.min() : c.max() + 1]
    if mask.shape != (42, 31) or mask.sum() != 1158:
        raise ValueError("Unexpected native outline")
    return np.pad(mask, 15)


def draw(xyz, source, s):
    ok = ndimage.binary_erosion((np.isfinite(xyz) & (xyz > 0)).all(2), iterations=2)
    if source is new_a.SOURCE:
        prior = json.loads((BASE / "region_manifest.json").read_text())
        origins = new_a.locations(xyz) + [
            x["origin"] for x in prior if x["surface"] == source["surface"]
        ]
        assert len(origins) == 21
        blocks = [(origins, 70)]
    else:
        prior = json.loads((BASE / "hole_sites.json").read_text())["scrolls"]["1667"]
        blocks = [
            (prior["excluded_origins"], prior["excluded_side"]),
            (prior["origins"], 70),
            ([quilt.select(xyz)], quilt.FULL),
        ]
    for origins, side in blocks:
        for r, c in origins:
            ok[r : r + side, c : c + side] = False
    m, n = s.shape
    t = np.pad(ok.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    pool = np.argwhere(t[m:, n:] - t[:-m, n:] - t[m:, :-n] + t[:-m, :-n] == m * n)
    rng = np.random.default_rng(SEED)
    count = 0
    while count < 4:
        idx = rng.integers(len(pool))
        rc = pool[idx]
        r, c = rc
        patch = xyz[r : r + m, c : c + n]
        try:
            window(patch, ~s, slice(15, m - 15), slice(15, n - 15), s[15:-15, 15:-15])
        except BrokenRim:
            pool = np.delete(pool, idx, axis=0)
            continue
        pool = pool[(abs(pool - rc) >= s.shape).any(1)]
        p = patch if source is new_a.SOURCE else (patch - 1.5) / 4
        yield rc.tolist(), p.astype("<f4")
        count += 1


def setup(work):
    s = outline(work)
    manifest = {
        "seed": SEED,
        "shape": list(s.shape),
        "mask_sha256": hashlib.sha256(s.astype("u1").tobytes()).hexdigest(),
        "cases": [],
    }
    for source in SOURCES:
        xyz = b.get_mesh(work, source)
        for i, (rc, p) in enumerate(draw(xyz, source, s)):
            name = f"{source['surface']}__irregular_{i:02d}"
            info = {
                "name": name,
                "origin": rc,
                "ct": source["ct"],
                "mesh": source["mesh"],
                "pitch_um": source["pitch"],
                "xyz_sha256": hashlib.sha256(p.tobytes()).hexdigest(),
            }
            manifest["cases"].append(info)
            folder = work / name
            folder.mkdir(exist_ok=True, parents=True)
            dy, dx = np.gradient(p, axis=(0, 1))
            n = np.cross(dx, dy)
            n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
            plate = b.thin_plate_fill(np.where(s[..., None], 0, p), ~s, s).astype("f4")
            (folder / "case.json").write_text(json.dumps(info, indent=2) + "\n")
            np.savez(folder / "arrays.npz", P=p, N=n, E=plate, K=~s, S=s)
    return manifest


def trial(work, info, cache, save=False):
    name = info["name"]
    f = work / name / "arrays.npz"
    loader = new_a.load_crop if info["ct"] == new_a.SOURCE["ct"] else b.load_crop
    ct, origin = loader(f, cache)
    with np.load(f) as z:
        k, s = z["K"], z["S"]
        q = np.full((*k.shape, 3), -1, dtype="f4")
        q[k] = z["P"][k]
        plate = z["E"]
    adaptive = alternative.trace(q, k, s, ct, origin).astype("f4")
    polished = polish.refine(adaptive, k, s, ct, origin).astype("f4")
    meta = support.support(adaptive, k, s, ct, origin)
    vol = Cached(info["ct"], cache)
    result = repair(q.copy(), k, s, evidence=None, ct=vol)
    pf = result.apply(q.copy()).astype("f4")
    joint = blend.blend(adaptive, pf, k, s)
    single, w, _ = gate.gate(adaptive, polished, k, s)
    pair, _, u = gate.gate(adaptive, polished, k, s, pf)
    proposals = {
        "ThinPlate": plate,
        "Adaptive": adaptive,
        "Polish": polished,
        "PF_CT": pf,
        "Blend": joint,
        "Gate": single,
        "Gate_PF": pair,
    }
    # Reserve the hidden trace and normals for scoring after all methods finish.
    with np.load(f) as z:
        p, n = z["P"], z["N"]
    digest = hashlib.sha256(ct).hexdigest()
    rows = []
    for method, pred in proposals.items():
        pred = pred.astype("f4")
        if not np.array_equal(pred[k], q[k]) or not np.isfinite(pred[s]).all():
            raise ValueError(f"Invalid {method} proposal for {name}")
        scores = measure(p, n, pred, k, s, s, 122.2 / info["pitch_um"])
        rows.append(
            {
                "case": name,
                "scan": info["ct"].split("/")[0],
                "method": method,
                "vertices": int(s.sum()),
                **scores,
                "plate_weight": round(w, 7) if method.startswith("Gate") else "",
                "alternative_weight": round(u, 7) if method == "Gate_PF" else "",
                "pf_warnings": len(result.export_issues()) if method == "PF_CT" else "",
                "support_flag": meta["reason"] if method == "Adaptive" else "",
                "support_largest": meta["largest"] if method == "Adaptive" else "",
                "ct_sha256": digest,
            }
        )
    if save:
        np.savez(f.with_name("proposals.npz"), **proposals)
    print(name, [(v["method"], round(v["score"], 2)) for v in rows], flush=True)
    return rows


def locked(work):
    manifest = setup(work)
    text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if (
        hashlib.sha256(text.encode()).hexdigest()
        != "337a4a15af3580e7cd8d4793eb60048bc5d9a8f473b32cc9f131652cb8d71176"
        or text != (HERE / "eight.json").read_text()
    ):
        raise ValueError("Unexpected region list or outline")
    return manifest["cases"]


def write(rows, out):
    with out.open("w", newline="") as stream:
        wr = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("--out", type=Path, default=Path("results/eight.csv"))
    ap.add_argument(
        "--save",
        action="store_true",
        help="Save selected-level geometry arrays for inspection",
    )
    ap.add_argument(
        "--prepare-only",
        action="store_true",
        help="Verify window hashes without CT downloads",
    )
    args = ap.parse_args()
    cases = locked(args.work)
    if not args.prepare_only:
        rows = []
        for info in cases:
            with tempfile.TemporaryDirectory(dir=args.work) as d:
                rows.extend(trial(args.work, info, Path(d), args.save))
        write(rows, args.out)
