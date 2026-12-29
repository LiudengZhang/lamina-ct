"""Replay one reference-derived correction per site from the offline depth kits.

Zero means a black, contrast-scaled display sample. This cannot establish that
raw CT is absent or whether a reviewer could determine the correct depth.
"""

import argparse
import base64
import csv
import io
import math
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from benchmark.match_demo import CASES, KITS
from benchmark.refresh_editors import read_data
from benchmark.review_budget import evaluate, intersect
from lamina.guidance import Plan

REFERENCE = KITS.parent / "results" / "match_visibility.csv"


def all_black(ray, depth):
    """Inspect all displayed depths from floor(d-2) through ceil(d+2)."""
    lo, hi = math.floor(depth - 2) + 18, math.ceil(depth + 2) + 18
    if not 0 <= lo <= hi < 37 or len(ray) != 37:
        raise ValueError("Outside the displayed stack")
    return not ray[lo : hi + 1].any()


def replay(key, kits=KITS):
    with ZipFile(kits / f"depth_{key}.zip") as kit:
        data = read_data(kit.read(key + ".html"))
        with np.load(io.BytesIO(kit.read("reference.npz"))) as z:
            p, n, k, s, q, grid = (z[a] for a in ("P", "N", "K", "S", "Q", "grid"))
            spacing = float(z["spacing"])

    def array(name, dtype="<f8"):
        return np.frombuffer(base64.b64decode(data[name], validate=True), dtype=dtype)

    step, sites = data["step"], np.asarray(data["sites"])
    h, w = s.shape
    texture = array("texture", "u1").reshape((h - 1) * step + 1, (w - 1) * step + 1, 37)
    plan = Plan(
        sites,
        array("normal").reshape(q.shape),
        array("kernel").reshape(h, w, 5),
        np.asarray(data["gram"]),
        np.empty(0),
    )
    expected = s.copy()
    expected[tuple(sites.T)] = False
    np.testing.assert_array_equal(expected, grid)
    np.testing.assert_array_equal(array("xyz").reshape(q.shape), q)
    before = evaluate(p, n, q, k, s, grid, spacing)[0]
    for i, (r, c) in enumerate(sites):
        depth = np.round(2 * intersect(p, k | s, q[r, c], plan.normal[r, c])) / 2
        if not np.isfinite(depth):
            raise ValueError("No reference crossing in the practice panel")
        fit = plan.apply(q, [i], [depth]).astype("f4")
        after = evaluate(p, n, fit, k, s, grid, spacing)[0]
        ray = texture[r * step, c * step]
        yield {
            "case": CASES[key],
            "site": i + 1,
            "depth_vox": float(depth) or 0.0,
            "start_all_black": all_black(ray, 0),
            "mark_all_black": all_black(ray, depth),
            "scored": int(grid.sum()),
            "before": int(before.sum()),
            "fixed": int((before & ~after).sum()),
            "added": int((~before & after).sum()),
            "after": int(after.sum()),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    rows = [row for key in CASES for row in replay(key)]
    if args.out:
        with args.out.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with REFERENCE.open(newline="") as f:
            if list(csv.DictReader(f)) != [
                {k: str(v) for k, v in r.items()} for r in rows
            ]:
                raise ValueError("Results differ from the archived single edits")
    for row in rows:
        print(row["case"], row["site"], row["before"], "->", row["after"])


if __name__ == "__main__":
    main()
