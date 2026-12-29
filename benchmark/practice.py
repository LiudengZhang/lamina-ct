"""Create a standalone worked CT example using a saved PHerc0814 trial."""

import argparse
import json
from pathlib import Path

import numpy as np
from guided_test import load_case, measure

from lamina.cli import _write
from lamina.panel import package, save


def build(work, location, output):
    case = f"pherc0814_46527__hole40_{location:02d}"
    f = work / "cases2" / case / "arrays.npz"
    info = json.loads((work / "guided" / (case + ".json")).read_text())
    meta = json.loads(f.with_name("case.json").read_text())
    q, guided = [
        np.load(work / "guided" / (case + "_" + method + ".npy"))
        for method in ("Adaptive", "Guide5")
    ]
    ct, origin = load_case(f, work)
    scale = [0.05, 0.05]
    with np.load(f) as z:
        k, s = z["K"], z["S"]
        data = package(
            q,
            k,
            s,
            ct,
            origin,
            scale,
            level=2,
            title=f"PHerc0814 · 1.92 mm gap · Site {location:02d} · 20260309142202",
        )
        if data["sites"] != info["sites"]:
            raise ValueError("Site list changed")
        grid = s.copy()
        grid[tuple(np.array(data["sites"]).T)] = False
        scores = [
            measure(z["P"], z["N"], a, k, s, grid, meta["spacing_vox"])["score"]
            for a in (q, guided)
        ]
    data["demo"] = {
        "moves": info["depths"],
        "note": (
            f"The published surface supplied the simulated marks. Geometry score on 1,595 other vertices went from {scores[0]:.2f} to {scores[1]:.2f}. "
            "These scores describe the saved example only. Try your own marks before revealing it."
        ),
    }
    output.mkdir(parents=True, exist_ok=False)
    save(output / "Lamina_PHerc0814.html", data)
    _write(output / "base.tifxyz", (q * 4 + 1.5).astype("f4"), {"scale": scale}, None)
    print(case, data["demo"]["note"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--site", type=int, default=12, choices=range(15))
    args = ap.parse_args()
    build(args.work, args.site, args.out)
