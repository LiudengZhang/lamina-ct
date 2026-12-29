"""Replay simulated corrections on all twelve half-step predictions."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from lamina.halfstep import midpoint

from .match_fresh import MANIFEST
from .match_predict import inputs
from .review_budget import simulate

REFERENCE = Path(__file__).resolve().parents[1] / "results" / "match_review.csv"


def replay(mesh, predictions):
    for row in json.loads(MANIFEST.read_text())["windows"]:
        name = row["name"]
        folder = mesh / name
        # Use the same 15-cell rim as the automatic repair and the same padding.
        seed, k, s = inputs(folder)
        q = seed.astype("f4")
        with np.load(predictions / (name + ".npz")) as z:
            q[s] = midpoint(z["Adaptive"], z["Polish"])
        with np.load(folder / "arrays.npz") as z:
            start = (z["S"].shape[0] - s.shape[0]) // 2
            stop = start + s.shape[0]
            panel = np.s_[start:stop, start:stop]
            np.testing.assert_array_equal(z["S"][panel], s)
            p, n = z["P"][panel], z["N"][panel]
        for r in simulate("transfer", name, q, p, n, k, s, row["spacing_vox"]):
            if r["requests"] == 0:
                r["method"] = "HalfStep"
            yield r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    rows = list(replay(args.mesh, args.predictions))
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
                raise ValueError("Simulated review differs from match_review.csv")
    for method in dict.fromkeys(r["method"] for r in rows):
        trials = [r for r in rows if r["method"] == method]
        print(
            method,
            "failures",
            sum(r["bad"] > 0.1 * r["scored"] for r in trials),
            "bad",
            sum(r["bad"] for r in trials),
            "fixed",
            sum(r["corrected"] for r in trials),
            "added",
            sum(r["added"] for r in trials),
        )


if __name__ == "__main__":
    main()
