"""Replay the optional geometry gate on published Adaptive, Polish and PF_CT outputs."""

import argparse
import csv
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from guided_test import measure

from lamina.gate import gate

ROOT = Path(__file__).resolve().parents[1]


def run(item):
    work, name, source = item
    f = work / "cases2" / name / "arrays.npz"
    meta = json.loads(f.with_name("case.json").read_text())
    with np.load(f) as z:
        k, s = z["K"], z["S"]
    a, p, b, blend = [
        np.load(work / "auto" / f"{name}_{key}.npy")
        for key in ("Adaptive", "Polish", "PF_CT", "Blend")
    ]
    single, w, _ = gate(a, p, k, s)
    paired, _, u = gate(a, p, k, s, b)
    # No reference enters either proposal above.
    with np.load(f) as z:
        xyz, n = z["P"], z["N"]
    row = {
        "panel": source,
        "case": name,
        "scan": meta["ct"].split("/")[0],
        "plate_weight": round(w, 7),
        "alternative_weight": round(u, 7),
    }
    for key, q in (
        ("Polish", p),
        ("PF_CT", b),
        ("Blend", blend),
        ("Gate", single),
        ("Gate_PF", paired),
    ):
        if not np.array_equal(q[k], xyz[k]) or not np.isfinite(q[s]).all():
            raise ValueError(f"Invalid coordinates on {name} for {key}")
        row[key] = measure(xyz, n, q.astype("f4"), k, s, s, meta["spacing_vox"])[
            "score"
        ]
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "results/gate.csv")
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    folders = {}
    for work in args.work:
        for f in (work / "cases2").glob("*/arrays.npz"):
            name = f.parent.name
            if name in folders:
                raise ValueError(f"Duplicate case {name}")
            folders[name] = work
    expected = {}
    jobs = []
    for key, path in (("development", "auto_dev.csv"), ("transfer", "auto.csv")):
        with (ROOT / "results" / path).open() as stream:
            for row in csv.DictReader(stream):
                name = row["case"]
                if name not in expected:
                    if name not in folders:
                        raise ValueError(f"Missing {name} in supplied work directories")
                    jobs.append((folders[name], name, key))
                    expected[name] = {}
                expected[name][row["method"]] = float(row["score"])
    with Pool(args.workers) as pool:
        rows = pool.map(run, jobs, chunksize=1)
    for row in rows:
        for key in ("Polish", "PF_CT", "Blend"):
            if abs(row[key] - expected[row["case"]][key]) > 0.01:
                raise ValueError(f"Reproduced input differs on {row['case']} for {key}")
    with args.out.open("w", newline="") as stream:
        out = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


if __name__ == "__main__":
    main()
