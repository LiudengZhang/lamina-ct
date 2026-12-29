"""Test a fixed half-step on 12 new windows, without borrowing other models' scores."""

import argparse
import csv
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from lamina import alternative, polish
from lamina.halfstep import midpoint

from .harness import evaluate
from .match_fresh import MANIFEST
from .match_predict import crop, inputs

REFERENCE = Path(__file__).resolve().parents[1] / "results" / "match_transfer.csv"


def fit(source, cache, fetch=False):
    seed, k, s = inputs(source)
    ct, origin = crop(seed, k, s, cache, fetch)
    initial = alternative.trace(seed, k, s, ct, origin)
    initial[s] = initial[s].astype("f4")
    corrected = polish.refine(initial, k, s, ct, origin)
    for q in (initial, corrected):
        if not np.array_equal(q[~s], seed[~s]):
            raise ValueError("Changed approved coordinates")
    return {
        "Adaptive": initial[s].astype("f4"),
        "Polish": corrected[s].astype("f4"),
        "ct_sha256": hashlib.sha256(ct).hexdigest(),
    }


def score(source, row, estimates):
    info = json.loads((source / "case.json").read_text())
    if not all(info[k] == v for k, v in row.items()):
        raise ValueError("Incorrect comparison case")
    with np.load(source / "arrays.npz") as z:
        k, s = z["K"], z["S"]
        if hashlib.sha256(z["P"].astype("<f4").tobytes()).hexdigest() != row["sha256"]:
            raise ValueError("Unexpected reference geometry")
        if s.sum() != 6400 or k.sum() != 8000 or np.any(k & s):
            raise ValueError("Unexpected task size")
        q = np.where(k[..., None], z["P"], -1)
    A, B = estimates["Adaptive"], estimates["Polish"]
    out = []
    for name, points in [("Adaptive", A), ("HalfStep", midpoint(A, B)), ("Polish", B)]:
        q[s] = points
        out.append(
            dict(
                case=row["name"],
                method=name,
                **evaluate(source, q),
                ct_sha256=str(estimates["ct_sha256"]),
            )
        )
    return out


def report(rows):
    methods = ("Adaptive", "HalfStep", "Polish")
    for name in methods:
        values = [r for r in rows if r["method"] == name]
        print(
            name,
            "mean",
            round(100 * np.mean([r["score"] for r in values]), 3),
            "failures",
            sum(r["wrong_sheet"] > 0.10 for r in values),
            "max bad",
            max(r["wrong_sheet"] for r in values),
        )
    for name in ("Adaptive", "Polish"):
        delta = (
            np.array(
                [
                    b["score"] - a["score"]
                    for b, a in zip(
                        [r for r in rows if r["method"] == "HalfStep"],
                        [r for r in rows if r["method"] == name],
                        strict=True,
                    )
                ]
            )
            * 100
        )
        print(
            "HalfStep vs",
            name,
            "mean",
            round(delta.mean(), 3),
            "wins",
            int((delta > 0).sum()),
            "losses",
            int((delta < 0).sum()),
            "worst",
            round(delta.min(), 3),
        )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mesh", type=Path)
    ap.add_argument(
        "--cache",
        type=Path,
        help="Retain public CT chunks instead of downloading to a temporary folder per case",
    )
    ap.add_argument(
        "--predictions",
        type=Path,
        help="Rescore a previously saved directory instead of refitting",
    )
    ap.add_argument("--save", type=Path, help="New directory for target predictions")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    if args.save:
        args.save.mkdir(parents=True)
    rows = []
    for row in json.loads(MANIFEST.read_text())["windows"]:
        name = row["name"]
        folder = args.mesh / name
        if args.predictions:
            with np.load(args.predictions / (name + ".npz")) as z:
                data = dict(z)
        else:
            with tempfile.TemporaryDirectory() as td:
                data = fit(folder, args.cache or Path(td), True)
        if args.save:
            np.savez_compressed(args.save / (name + ".npz"), **data)
        rows.extend(score(folder, row, data))
    if args.out:
        with args.out.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    else:
        with REFERENCE.open(newline="") as f:
            if list(csv.DictReader(f)) != [
                {k: str(v) for k, v in r.items()} for r in rows
            ]:
                raise ValueError("Check the input version, geometry and CT hashes")
    report(rows)


if __name__ == "__main__":
    main()
