"""Recreate a bridge review from cached observable features, without a CT volume."""

import argparse
from pathlib import Path

import numpy as np

from lamina import bridge_mark as mark
from lamina import cli

from .bridge_mark import BUNDLE, FEATURES, later


def demo(dest, window, depth):
    name = f"pherc1667_w030__side_{window}"
    with np.load(BUNDLE) as data:
        _, q, b, t, _ = next(row for row in later(data) if row[0]["name"] == name)
        obs = {k: data[name + "_" + k] for k in FEATURES}
    field = mark.move(obs, 2, depth)
    changed = mark.apply(q, b, t, "right", field)
    i, j = map(int, obs["sites"][2])
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "CREDITS.txt").write_text(
        "PHerc1667 w030. G. Angelotti et al., Vesuvius Challenge, 2026. CC BY-NC 4.0.\n"
        "Cropped mesh, simulated bridge and depth edit in level-zero XYZ.\n"
        "https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\n"
    )
    for label, y in [("Fit", q), ("Edited", changed)]:
        meta = {"scale": [0.05, 0.05], "lamina_example": name}
        if label == "Edited":
            meta["lamina_bridge_mark"] = {
                "row": 8 + i,
                "col": 48 + j,
                "depth": depth,
                "level": 2,
                "direction": "right",
                "at": [8, 48],
            }
        xyz = np.where((b | t)[..., None], y * 4 + 1.5, -1).astype("f4")
        cli._write(dest / (label + ".tifxyz"), xyz, meta, (b | t).astype("u1") * 255)
    print(f"{name} row {8 + i} column {48 + j}, signed offset {depth} at level 2")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--window", type=int, choices=(21, 23), required=True)
    ap.add_argument("--depth", type=int, required=True)
    args = ap.parse_args()
    demo(args.out, args.window, args.depth)
