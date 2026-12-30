"""Recheck matched thin plates and measure first-pass CT slice bounds."""

import argparse
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_dilation

from lamina import flow, tiles

from .build_holdouts import thin_plate_fill
from .large_replay import panels
from .review_budget import evaluate


def reads(seed, k, s):
    """Same first-pass rays as fast.trace, before spatial grouping."""
    a = flow.init(seed, k, s)
    edge = binary_dilation(s)[k | s] | s[k | s]
    p = a[k | s][edge]
    reach = abs(flow.axes(a, k | s)[edge]) * 42

    def count(index):
        lo = np.floor((p[index] - reach[index]).min(0)).astype(int)
        hi = np.ceil((p[index] + reach[index]).max(0)).astype(int) + 1
        return int(np.prod(hi - lo))

    return count(slice(None)), max(map(count, tiles.groups(p)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mesh", type=Path, required=True)
    args = ap.parse_args()
    boxes = {}
    for key, row, p, n, k, s, seed, known, target in panels(args.mesh):
        if "E" not in row:
            continue
        case, ref = row["case"], row["E"]
        e = thin_plate_fill(np.where(k[..., None], p.astype(float), 0), k, s)
        bad, score, miss = evaluate(p, n, e.astype("f4"), k, s, s, case["spacing_vox"])
        wrong = round(bad.sum() / s.sum(), 4)
        coverage = round(1 - miss / s.sum(), 4)
        if (
            round(score / 100, 4) != ref["score"]
            or (wrong > 0.10) != (ref["wrong_sheet"] > 0.10)
            or abs(wrong - ref["wrong_sheet"]) > 0.00011
            or abs(coverage - ref["coverage"]) > 0.00011
        ):
            raise ValueError(f"Check geometry and scoring for {case['name']}")
        if key not in boxes:
            boxes[key] = reads(seed, known, target)
        print(case["name"], round(score, 2), coverage, wrong, *boxes[key])
    print(
        len(boxes),
        "distinct inputs. Max voxels per read",
        *np.max(list(boxes.values()), axis=0),
    )


if __name__ == "__main__":
    main()
