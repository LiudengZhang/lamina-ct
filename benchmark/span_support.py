"""Replay the anchor preview. The optional reference diagnosis is post-score only."""

import argparse
from pathlib import Path

import numpy as np

from lamina import flow, span, tiles

from .edge_fit import EdgeVolume
from .span_stiff import cr, load, new_inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mesh", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument(
        "--diagnose",
        action="store_true",
        help="Also inspect hidden profiles at the two later sites after scoring",
    )
    args = parser.parse_args()

    def preview(case, data):
        volume = EdgeVolume(args.cache, key=case.get("ct"))
        approved = data["anchors"].astype("f4").astype(float)
        zeros = span.zero_anchors(volume, np.zeros(3), approved)
        print(case["name"], f"zero anchors {zeros}/{len(approved)}")
        return volume

    for case in cr.CASES:
        preview(case, load(case))
    for case, data in new_inputs(args.mesh):
        volume = preview(case, data)
        if args.diagnose:
            p, _, k, s, _ = cr.unpack(case, data)
            normals = flow.axes(p, k | s)
            rays = tiles.profiles(
                volume, np.zeros(3), p[s], normals[s[k | s]], np.arange(-18, 19)
            )
            black = np.count_nonzero(np.all(rays == 0, axis=1))
            print(f"  reference only: {black}/{len(rays)} all-zero profiles")


if __name__ == "__main__":
    main()
