"""Practice a single depth correction and score the exported coordinates."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np
import tifffile

from lamina.halfstep import midpoint
from lamina.panel import package, render

from .match_predict import crop, inputs
from .match_review import REFERENCE
from .refresh_editors import read_data
from .review_budget import evaluate

CASES = {"w057": "0139_w057__fresh_02", "w058": "0139_w058__fresh_00"}
KITS = Path(__file__).resolve().parents[1] / "examples"


def build(key, mesh, predictions, cache, out):
    name = CASES[key]
    folder = mesh / name
    case = json.loads((folder / "case.json").read_text())
    seed, k, s = inputs(folder)
    ct, origin = crop(seed, k, s, cache, True)
    q = seed.astype("f4")
    with np.load(predictions / (name + ".npz")) as z:
        if hashlib.sha256(ct).hexdigest() != str(z["ct_sha256"]):
            raise ValueError("Wrong CT data")
        q[s] = midpoint(z["Adaptive"], z["Polish"])
    data = package(
        q,
        k,
        s,
        ct,
        origin,
        [case["pitch_um"] / 47.46] * 2,
        title=f"PHerc0139 · {key} · One depth correction",
    )
    with REFERENCE.open() as f:
        trials = {r["method"]: r for r in csv.DictReader(f) if r["case"] == name}
    before, after = trials["HalfStep"], trials["Guide1"]
    data["demo"] = {
        "moves": [float(after["depths_vox"]), None, None, None, None],
        "note": f"One simulated depth from a hidden reference. Large errors on 6,395 other vertices fell from {int(before['bad']):,} to {int(after['bad']):,}. "
        f"The change fixed {int(after['corrected']):,} and introduced {after['added']}. These counts apply only to the saved example. Try the CT first.",
    }
    r, c = data["offset"]
    win = np.s_[r : r + data["h"], c : c + data["w"]]
    with np.load(folder / "arrays.npz") as z:
        start = (z["S"].shape[0] - s.shape[0]) // 2
        stop = start + s.shape[0]
        ref = np.s_[start:stop, start:stop]
        np.testing.assert_array_equal(z["S"][ref], s)
        p, n = z["P"][ref][win], z["N"][ref][win]
    buf = io.BytesIO()
    grid = s[win].copy()
    grid[tuple(np.asarray(data["sites"]).T)] = False
    np.savez_compressed(
        buf,
        P=p,
        N=n,
        K=k[win],
        S=s[win],
        Q=q[win],
        grid=grid,
        spacing=case["spacing_vox"],
    )
    credit = (
        f"Open {key}.html locally. Inspect site 1, apply simulated marks, then download the tifxyz ZIP.\n"
        f"Score your own ZIP from the repository root with python -m benchmark.match_demo {key} --patch Lamina_patch.zip\n"
        f"Practice case {name} on a deliberately masked reference mesh. Local crop only.\n"
        "Data, registered surfaces and derived samples CC BY-NC 4.0. G. Angelotti et al., Vesuvius Challenge, 2026.\n"
        "https://creativecommons.org/licenses/by-nc/4.0/\nhttps://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\n"
    )
    with ZipFile(out, "x") as archive:
        for path, value in [
            (key + ".html", render(data)),
            ("reference.npz", buf.getvalue()),
            ("README.txt", credit),
            ("LICENSE", (KITS.parent / "LICENSE").read_bytes()),
        ]:
            archive.writestr(ZipInfo(path), value, compress_type=ZIP_DEFLATED)
    print(data["demo"]["note"])


def measure(key, patch, kits=KITS):
    return measure_kit(kits / ("depth_" + key + ".zip"), key + ".html", patch)


def measure_kit(archive, page, patch):
    """Score an exported TIFF patch against its own practice panel."""
    with ZipFile(archive) as f:
        panel = read_data(f.read(page))
        with np.load(io.BytesIO(f.read("reference.npz"))) as z:
            p, n, k, s, q, grid = (z[x] for x in ("P", "N", "K", "S", "Q", "grid"))
            spacing = float(z["spacing"])
    with ZipFile(patch) as f:

        def read(path):
            if f.getinfo(path).file_size > 500000:
                raise ValueError("Unexpected patch size")
            return f.read(path)

        review = json.loads(read("review.json"))
        strategy = review.get("strategy", "standard")
        prefix = "" if strategy == "standard" else strategy + "/"
        if (
            strategy not in ("standard", "local20-v1", "opposed-v1")
            or review["panel_id"] != prefix + panel["id"]
        ):
            raise ValueError("Use a complete patch from the matching practice panel")

        def channel(axis):
            with tifffile.TiffFile(
                io.BytesIO(read("proposal.tifxyz/" + axis + ".tif"))
            ) as img:
                page = img.pages[0]
                if (
                    page.shape != s.shape
                    or page.dtype != np.float32
                    or page.compression != 1
                ):
                    raise ValueError("Unexpected channel")
                return page.asarray()

        fit = np.stack([channel(axis) for axis in "xyz"], axis=-1)
    if np.any(fit[s] < 0):
        raise ValueError("This exercise requires all target vertices")

    def bad(a):
        return evaluate(p, n, a, k, s, grid, spacing)[0]

    a, b = bad(q), bad(fit)
    return {
        "scored": int(grid.sum()),
        "before": int(a.sum()),
        "after": int(b.sum()),
        "fixed": int((a & ~b).sum()),
        "added": int((b & ~a).sum()),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("case", choices=CASES)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--patch", type=Path)
    group.add_argument("--build", type=Path, help="New kit ZIP path")
    ap.add_argument("--mesh", type=Path, default=Path("work/fresh"))
    ap.add_argument("--predictions", type=Path, default=Path("work/estimates"))
    ap.add_argument("--cache", type=Path, default=Path("work/ct"))
    args = ap.parse_args()
    if args.patch:
        print(measure(args.case, args.patch))
    else:
        build(args.case, args.mesh, args.predictions, args.cache, args.build)


if __name__ == "__main__":
    main()
