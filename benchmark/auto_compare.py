"""Score frozen automated proposals on every vertex of a hidden patch."""

import argparse
import csv
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from guided_test import load_case, measure

from lamina.alternative import trace as adaptive
from lamina.blend import blend
from lamina.flow import trace
from lamina.polish import refine


def run(item):
    root, f, reuse = item
    name = f.parent.name
    meta = json.loads(f.with_name("case.json").read_text())
    ref = root / "baseline" / "ct"
    with np.load(f) as z:
        k, s = z["K"], z["S"]
        seed = np.full((*k.shape, 3), -1.0)
        seed[k] = z["P"][k]
        thin = z["E"]
    if s.sum() != 1600 or (s & k).any() or k.sum() != 3300:
        raise ValueError("Unexpected region")
    ct, o = load_case(f, root)
    pf = np.load(ref / (name + ".npy"))
    flags = json.loads((ref / (name + ".json")).read_text())["flags"]
    if reuse:
        if "__next_" in name or root.name == "prospective":
            raise ValueError("Reuse applies only to earlier development cases")
        base, ad = (
            np.load(root / "guided" / (name + "_" + m + ".npy"))
            for m in ("V1", "Adaptive")
        )
    else:
        base = trace(seed, k, s, ct, o).astype("f4")
        ad = adaptive(seed, k, s, ct, o).astype("f4")
    proposals = {
        "ThinPlate": thin,
        "PF_CT": pf,
        "V1": base,
        "Adaptive": ad,
        "Polish": refine(ad, k, s, ct, o),
        "Mean": (ad.astype(float) + pf) / 2,
        "Blend": blend(ad, pf, k, s),
    }
    # Reference geometry enters only after the complete proposal set is fixed.
    with np.load(f) as z:
        p, n = z["P"], z["N"]
    store = root / "auto"
    store.mkdir(exist_ok=True)
    rows = []
    for method, q in proposals.items():
        q = q.astype("f4")
        if not np.array_equal(q[k], seed[k]) or not np.isfinite(q[s]).all():
            raise ValueError(f"Invalid proposal for {name} {method}")
        metrics = measure(p, n, q, k, s, s, meta["spacing_vox"])
        np.save(store / f"{name}_{method}.npy", q)
        rows.append(
            {
                "case": name,
                "scan": meta["ct"].split("/")[0],
                "method": method,
                "vertices": int(s.sum()),
                **metrics,
                "pf_warning_count": len(flags),
                "ct_sha256": hashlib.sha256(ct).hexdigest(),
            }
        )
    print(name, " ".join(f"{r['method']}={r['score']:.2f}" for r in rows), flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--reuse-development", action="store_true")
    args = parser.parse_args()
    jobs = [
        (w, f, args.reuse_development)
        for w in args.work
        for f in sorted((w / "cases2").glob("*/arrays.npz"))
    ]
    if not args.reuse_development:
        manifest = json.loads(
            Path(__file__).with_name("region_manifest.json").read_text()
        )
        users = {r["name"]: r["xyz_sha256"] for r in manifest}
        if sorted(users) != sorted(f.parent.name for _, f, _ in jobs):
            raise ValueError("Expected every reserved case exactly once")
        for _, f, _ in jobs:
            with np.load(f) as z:
                digest = hashlib.sha256(z["P"].astype("<f4").tobytes()).hexdigest()
            if digest != users[f.parent.name]:
                raise ValueError("Input mesh mismatch")
    with Pool(args.workers) as pool:
        results = pool.map(run, jobs, chunksize=1)
    with args.out.open("w", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=results[0][0], lineterminator="\n")
        writer.writeheader()
        for records in results:
            writer.writerows(records)


if __name__ == "__main__":
    main()
