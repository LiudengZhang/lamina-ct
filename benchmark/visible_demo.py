"""Offline practice on the w057 masked gap with two CT-supported sites.

Rebuild with the predictions from benchmark.match_transfer. Run without
arguments to replay both layouts against the same hidden vertices.
"""

import argparse
import base64
import hashlib
import io
import itertools
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np

from benchmark.match_demo import CASES, KITS, measure_kit
from benchmark.match_fresh import MANIFEST
from benchmark.match_predict import crop, inputs
from benchmark.match_visibility import all_black
from benchmark.refresh_editors import read_data
from benchmark.review_budget import evaluate, intersect, largest
from lamina.flow import sample
from lamina.guidance import Plan, plan
from lamina.halfstep import midpoint
from lamina.panel import package, render
from lamina.signal_sites import support_mask

NAME = CASES["w057"]
HTML = "visible_w057.html"
KIT = KITS / "visible_w057.zip"


def layout(panel, signal):
    """Choose using the initial profile, before reading reference depths."""
    sites = np.asarray(panel["sites"])
    keep = np.flatnonzero(signal[tuple(sites.T)])
    if len(keep) < 2:
        raise ValueError("Fewer than two supported marks")
    return keep[:2]


def simulate(panel, ref, ids, offsets=(0, 0)):
    """Intersections with the hidden mesh simulate one response at each site."""
    q, s = ref["Q"], ref["S"]

    def array(key, shape):
        return np.frombuffer(
            base64.b64decode(panel[key], validate=True), "<f8"
        ).reshape(shape)

    np.testing.assert_array_equal(array("xyz", q.shape), q)
    model = Plan(
        np.array(panel["sites"]),
        array("normal", q.shape),
        array("kernel", (*s.shape, 5)),
        np.asarray(panel["gram"]),
        np.empty(0),
    )
    depths = []
    for y, x in model.sites[ids]:
        depth = intersect(ref["P"], ref["K"] | s, q[y, x], model.normal[y, x])
        depths.append(np.round(2 * depth) / 2)
    values = np.array(depths) + offsets
    if not np.isfinite(values).all() or (abs(values) > 16).any():
        raise ValueError("Unavailable simulated answer")
    fit = model.apply(q, ids, values).astype("f4")
    return values.tolist(), fit


def score(ref, fit):
    return evaluate(
        ref["P"], ref["N"], fit, ref["K"], ref["S"], ref["grid"], float(ref["spacing"])
    )


def errors(ref, fit):
    return score(ref, fit)[0]


def build(mesh, predictions, cache, dest, fetch=False):
    item = next(
        row
        for row in json.loads(MANIFEST.read_text())["windows"]
        if row["name"] == NAME
    )
    folder = mesh / NAME
    seed, k, s = inputs(folder)
    ct, origin = crop(seed, k, s, cache, fetch)
    q = seed.astype("f4")
    with np.load(predictions / (NAME + ".npz")) as z:
        if hashlib.sha256(ct).hexdigest() != str(z["ct_sha256"]):
            raise ValueError("CT digest differs from the saved fit")
        q[s] = midpoint(z["Adaptive"], z["Polish"])
    data = package(
        q,
        k,
        s,
        ct,
        origin,
        [9.362 / 47.46] * 2,
        title="PHerc0139 · w057 · Two marks near the masked region",
        signal_sites=True,
    )
    original = plan(q, k, s)
    active = k | s
    peaks = np.zeros(s.shape, dtype="f4")
    peaks[active] = sample(
        ct, origin, q[active], original.normal[active], np.arange(-2, 3)
    ).max(-1)
    r, c = data["offset"]
    win = np.s_[r : r + data["h"], c : c + data["w"]]
    lit = support_mask(k, s, peaks)[win]
    ids = layout(data, lit)
    old = original.sites - [r, c]
    grid = s[win].copy()
    grid[tuple(old.T)] = False
    grid[tuple(np.asarray(data["sites"]).T)] = False
    if grid.sum() != 6392 or ids.tolist() != [0, 1]:
        raise ValueError("Unexpected site layout")
    # Only now use the concealed mesh to synthesize answers and evaluate.
    with np.load(folder / "arrays.npz") as z:
        if hashlib.sha256(z["P"].astype("<f4").tobytes()).hexdigest() != item["sha256"]:
            raise ValueError("Unknown reference")
        j = (len(z["S"]) - len(s)) // 2
        region = np.s_[j : j + len(s), j : j + len(s)]
        np.testing.assert_array_equal(z["S"][region], s)
        ref = {
            "P": z["P"][region][win],
            "N": z["N"][region][win],
            "K": k[win],
            "S": s[win],
            "Q": q[win],
            "grid": grid,
            "spacing": item["spacing_vox"],
            "signal": lit,
        }
    moves, fit = simulate(data, ref, ids)
    if moves != [4.0, 5.0] or (errors(ref, q[win]).sum(), errors(ref, fit).sum()) != (
        1109,
        598,
    ):
        raise ValueError("Worked example changed")
    data["demo"] = {
        "moves": [*moves, None, None, None],
        "note": "Inspect sites 1 and 2 before applying the two simulated depths. The first is faint. In this saved exercise large errors fell from 1,109 to 598 on 6,392 other vertices. Only two of four one-voxel perturbations passed. Leave uncertain sites unmarked.",
    }
    out = io.BytesIO()
    np.savez_compressed(out, **ref)
    note = (
        f"Open {HTML} locally. Inspect the CT near sites 1 and 2. Apply simulated marks, compare the green and white curves and download the tifxyz ZIP.\n"
        "To score that ZIP in a Lamina checkout run python -m benchmark.visible_demo --patch Lamina_patch.zip\n"
        "The demo depths are from a deliberately hidden reference. Nonzero samples do not establish human readability. Practice crop only.\n"
        f"Source {NAME}, PHerc0139 at 9.362 micrometers. Masked CT, cropped meshes and derived samples CC BY-NC 4.0. G. Angelotti et al., Vesuvius Challenge, 2026.\n"
        "https://creativecommons.org/licenses/by-nc/4.0/\nhttps://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\n"
    )
    with ZipFile(dest, "x") as z:
        for filename, value in [
            (HTML, render(data)),
            ("reference.npz", out.getvalue()),
            ("README.txt", note),
            ("LICENSE", (KITS.parent / "LICENSE").read_bytes()),
        ]:
            z.writestr(ZipInfo(filename), value, compress_type=ZIP_DEFLATED)


def replay(kit=KIT):
    with ZipFile(KITS / "depth_w057.zip") as z:
        old = read_data(z.read("w057.html"))
    with ZipFile(kit) as z:
        new = read_data(z.read(HTML))
        with np.load(io.BytesIO(z.read("reference.npz"))) as arrays:
            ref = dict(arrays)
    if old["texture"] != new["texture"] or old["offset"] != new["offset"]:
        raise ValueError("Practice cases differ")
    grid = ref["S"].copy()
    for panel in [old, new]:
        grid[tuple(np.array(panel["sites"]).T)] = False
    np.testing.assert_array_equal(grid, ref["grid"])
    before, _, initial_missing = score(ref, ref["Q"])
    for label, panel in [("original", old), ("relocated", new)]:
        ids = layout(panel, ref["signal"])
        step = panel["step"]
        texture = np.frombuffer(base64.b64decode(panel["texture"]), "u1").reshape(
            (panel["h"] - 1) * step + 1, (panel["w"] - 1) * step + 1, 37
        )
        for delta in [(0, 0), *itertools.product((-1, 1), repeat=2)]:
            depths, fit = simulate(panel, ref, ids, delta)
            bad, _, missing = score(ref, fit)
            points = np.array(panel["sites"])[ids]
            dark = [
                all_black(texture[y * step, x * step], d)
                for (y, x), d in zip(points, depths, strict=True)
            ]
            yield {
                "layout": label,
                "sites": (ids + 1).tolist(),
                "depths": depths,
                "offsets": list(delta),
                "black_at_response": dark,
                "scored": int(grid.sum()),
                "before": int(before.sum()),
                "before_missing": initial_missing,
                "before_largest_bad": largest(before),
                "fixed": int((before & ~bad).sum()),
                "added": int((bad & ~before).sum()),
                "after": int(bad.sum()),
                "missing": missing,
                "largest_bad": largest(bad),
                "failed": bool(10 * bad.sum() > grid.sum()),
            }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kit", type=Path, default=KIT)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--build", type=Path, help="Create a new practice ZIP")
    group.add_argument("--patch", type=Path, help="Evaluate an actual browser export")
    ap.add_argument("--mesh", type=Path, default=Path("work/fresh"))
    ap.add_argument("--predictions", type=Path, default=Path("work/estimates"))
    ap.add_argument("--cache", type=Path, default=Path("work/ct"))
    ap.add_argument(
        "--fetch",
        action="store_true",
        help="Fetch public chunks missing during a build",
    )
    args = ap.parse_args()
    if args.patch:
        print(measure_kit(args.kit, HTML, args.patch))
    elif args.build:
        build(args.mesh, args.predictions, args.cache, args.build, args.fetch)
    else:
        for row in replay(args.kit):
            print(json.dumps(row))


if __name__ == "__main__":
    main()
