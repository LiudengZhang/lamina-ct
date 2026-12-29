"""Replay every case with the same input strip and scoring function."""

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np
import scroll_cache as sc
from build_holdouts import load_crop
from harness import evaluate

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lamina.flow import trace


def files(w):
    return sc.cases(w / "solvers") + sorted((w / "cases").glob("*/arrays.npz"))


def load(f, w):
    meta = json.loads((f.parent / "case.json").read_text())
    ct, o = (
        load_crop(f, w / "cache")
        if "ct" in meta
        else sc.load_crop(f, "ct", w / "cache")
    )
    with np.load(f) as z:
        given = z["K"]
        target = z["S"]
        seed = np.where(given[..., None], z["P"], -1.0)
    return meta, ct, o, seed, given, target


def run(w, report, ablation=False):
    records = []
    (w / "outputs").mkdir(exist_ok=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    pub = json.loads(Path(__file__).with_name("reference_scores.json").read_text())
    for f in files(w):
        meta, ct, o, seed, k, s = load(f, w)
        name = meta["name"]
        split = "holdout" if "ct" in meta else "development"
        scroll = name.split("_")[0].lower().replace("pherc", "")

        def record(method, mt, flag="", scroll=scroll, name=name, split=split):
            records.append(
                dict(
                    scroll=scroll,
                    case=name,
                    split=split,
                    method=method,
                    flag=flag,
                    **{
                        field: mt.get(field)
                        for field in (
                            "cells",
                            "coverage",
                            "p50",
                            "p90",
                            "within_1vox",
                            "score",
                            "wrong_sheet",
                        )
                    },
                )
            )

        methods = [("Lamina", {})]
        if ablation:
            methods.extend(
                [
                    ("no_template", {"anchor": 0}),
                    ("no_tangent_fit", {"relax": 0}),
                    ("one_pass_grid", {"march": False}),
                ]
            )
        for method, opts in methods:
            t = time.perf_counter()
            Q = trace(seed, k, s, ct, o, **opts).astype("f4")
            elapsed = time.perf_counter() - t
            assert np.array_equal(Q[~s], seed[~s])
            mt = evaluate(f.parent, Q)
            record(method, mt)
            if method == "Lamina":
                np.save(w / "outputs" / (name + ".npy"), Q)
                print(
                    name, mt["score"], mt["wrong_sheet"], round(elapsed, 3), flush=True
                )
        with np.load(f) as z:
            record("ThinPlate", evaluate(f.parent, z["E"]))
        for m in ["ct"] if split == "holdout" else ["ct", "hybrid", "m7"]:
            p = w / "baseline" / m / (name + ".npy")
            flags = json.loads(p.with_suffix(".json").read_text())["flags"]
            record(
                "PF_" + m, evaluate(f.parent, np.load(p)), " | ".join(map(str, flags))
            )
        for m in ("G", "GF4CmedK", "RF", "S5"):
            if m in pub.get(name, {}):
                record("published_" + m, pub[name][m])
        del ct
        with report.open("w", newline="") as out:
            writer = csv.DictWriter(
                out, fieldnames=list(records[0]), lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(records)
    if len(files(w)) != 17:
        raise RuntimeError("Expected 7 development and 10 holdout cases")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--ablation", action="store_true")
    args = parser.parse_args()
    run(args.work, args.csv, args.ablation)
