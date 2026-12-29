"""Rebuild the 12 PHerc0139 small holes from the four registered t2 meshes.

Use the published origins and measured winding spacings. Recreate only the
windows needed by this panel, with a nine-cell halo for smoothed normals.
The data and derived geometry retain the Vesuvius Challenge CC BY-NC 4.0 terms.

Only P[K], K and S are solver inputs. N and the rest of P are for scoring.
E is the upstream thin-plate control. Its 12-cell outer margin also holds
reference coordinates and must be excluded even when planning CT reads.
"""

# Sampling follows surfnet/common/geometry.py at RectoLocalScrollSolvers
# 54435f432b755469c4214105037507f667dd18f9. Thin-plate fitting uses the
# existing licensed implementation in build_holdouts.
# MIT License
#
# Copyright (c) 2026 nestorvfx
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

from .build_holdouts import thin_plate_fill
from .harness import KEYS, evaluate
from .match_reference import load

BUCKET = "https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/segments"
CELL_UM = 47.46
HALO = 9
# From RectoLocalScrollSolvers benchmark/cases.yaml, with SHA-256 of x,y,z.
MESHES = {
    "0139_w056": (
        "20260115000001-w056_2026011514",
        "f8b844c2816317368290b65729bd1994b3e879c0a195b2a040fc53da6f3eaf42",
        "780ebbc26fbde4c28c6e6457f3d2fb1804466460d9dd8e7e2ffec6b1ee3a5552",
        "d89525186c37380abe039c22bba76259a483101c4503f25c69905ebfbc15f749",
    ),
    "0139_w057": (
        "20260127000000-w057_2026012713",
        "b387198086d4fca0a2ae151a984cf2260cac4a6c899ceb7651839b9cc8405f23",
        "214cc500a1329a737b407ed59fc78d66c461885e7204b3e71a4845dd0a0d0c48",
        "c8c9ebf7b7fac82f78fc6448db10cafbc95a8353b6437ee75dafc65c5d2cc73b",
    ),
    "0139_w058": (
        "20260210000000-w058_2026021020",
        "420b3dee97552093ae2e62c10ff88e6e0460b7ae27e1abc5d88fafbbcef445a1",
        "7974a05763451662f8aeda026aa92e806c60e80694c1d493845c56246a8dfcc0",
        "c24db3f6b4c384e56438fb83d2d86ac9fcf926f0be0e97de81d87cbbd6fee629",
    ),
    "0139_w059": (
        "20250223000000-w059_2025022312",
        "ac2dfd5c603de6f7de55b4d79507534faa404d760bbf140e3147e9782ebd024c",
        "cac3bc7cd913e4a29cd2bdbaf52684776cd690d223fab0e1e4c15f26b70959f4",
        "7ca0b567ccb54ab47900b5a8bcdfc119efa982aebc6af04cd4ca46968ebaf936",
    ),
}


def read_mesh(cache, surface):
    """Use only the registered 9.362 µm t2 mesh for each winding."""
    segment, *hashes = MESHES[surface]
    path = cache / surface
    path.mkdir(parents=True, exist_ok=True)
    mesh = f"{segment[:14]}-on-20250728140407-9.362um-t2.tifxyz"
    channels = []
    for channel, digest in zip("xyz", hashes):
        tif = path / f"{channel}.tif"
        if tif.exists():
            data = tif.read_bytes()
        else:
            with urlopen(f"{BUCKET}/{segment}/mesh/{mesh}/{tif.name}", timeout=90) as f:
                data = f.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected bytes for {tif}")
        if not tif.exists():
            tif.write_bytes(data)
        channels.append(tifffile.imread(tif))
    return np.stack(channels, -1).astype(float)


def _kernel(start, size, step):
    """Indices and weights of a uniform Catmull-Rom spline along one axis."""
    x = (np.arange(-HALO, size + HALO) + start) * step
    base = np.floor(x).astype(int)
    t = x - base
    a = t * t
    b = a * t
    return base, np.stack(
        [-b + 2 * a - t, 3 * b - 5 * a + 2, -3 * b + 4 * a + t, b - a]
    ) / 2


def window(xyz, case):
    """Match the resampling in upstream surfnet/common/geometry.py on valid cells."""
    valid = np.isfinite(xyz).all(-1) & (xyz > 0).all(-1)
    pairs = [valid[1:] & valid[:-1], valid[:, 1:] & valid[:, :-1]]
    source = [
        np.median(np.linalg.norm(np.diff(xyz, axis=i)[both], axis=-1))
        for i, both in enumerate(pairs)
    ]
    steps = CELL_UM / case["pitch_um"] / np.array(source)
    n = case["extent"]
    top, left = case["origin"]
    r, wr = _kernel(top, n, steps[0])
    c, wc = _kernel(left, n, steps[1])
    if (
        r[0] < 1
        or c[0] < 1
        or r[-1] >= valid.shape[0] - 2
        or c[-1] >= valid.shape[1] - 2
    ):
        raise ValueError("Need an interior mesh window")
    # All 12 published windows allow the complete 4 x 4 interpolation stencil.
    if not valid[r[0] - 1 : r[-1] + 3, c[0] - 1 : c[-1] + 3].all():
        raise ValueError("Invalid mesh cell in reference stencil")
    q = np.zeros((len(r), len(c), 3))
    for i in range(4):
        for j in range(4):
            w = wr[i, :, None] * wc[j, None, :]
            q += w[..., None] * xyz[r[:, None] + i - 1, c[None, :] + j - 1]
    # A Gaussian radius of 8, then one additional cell for centred differences.
    blurred = gaussian_filter(q, (2, 2, 0), mode="constant")
    normal = np.cross(*np.gradient(blurred, axis=(0, 1)))
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-12)
    sl = np.s_[HALO:-HALO, HALO:-HALO]
    return q[sl], normal[sl]


def masks(case):
    """Return a closed approved ring and a disjoint square target."""
    n = case["extent"]
    spec = case["case"]
    if (
        spec["kind"] != "fill"
        or spec["layout"] != "ring"
        or n != spec["size"] + 2 * spec["known"] + 24
    ):
        raise ValueError("Expected a published ring with 12 cells of padding")
    s = 12 + spec["known"]
    target = np.zeros((n, n), bool)
    target[s:-s, s:-s] = True
    known = np.zeros_like(target)
    known[12:-12, 12:-12] = True
    known &= ~target
    if known.sum() != case["known_cells"] or target.sum() != case["target_cells"]:
        raise ValueError("Inconsistent target or ring area")
    return known, target


def check_control(actual, expected):
    """All published control metrics match except for up to one threshold cell."""
    for key in KEYS:
        if key != "wrong_sheet" and actual[key] != expected[key]:
            raise ValueError(
                f"Thin plate {key} {actual[key]} differs from {expected[key]}"
            )
    count = actual["cells"]
    a, b = actual["wrong_sheet"], expected["wrong_sheet"]
    delta = round(a * count) - round(b * count)
    if abs(delta) > 1 or (a > 0.1) != (b > 0.1):
        raise ValueError("Thin plate failure count or status changed")
    return delta


def check_example(upstream, case, arrays):
    """Compare against the original 1.9 mm example supplied with SurfNet."""
    source = upstream / "examples" / "hole_1.9mm"
    if json.loads((source / "case.json").read_text())["name"] != case["name"]:
        raise ValueError("Different upstream example")
    with np.load(source / "arrays.npz") as original:
        for key in ("P", "E", "V", "S", "K"):
            np.testing.assert_array_equal(arrays[key], original[key])
        np.testing.assert_allclose(arrays["N"], original["N"], atol=1e-7, rtol=0)


def build(out, cache, upstream=None):
    out.mkdir(parents=True, exist_ok=False)
    mesh = {}
    for name, row in load().items():
        case = row["case"]
        surface = case["surface"]
        if surface not in mesh:
            mesh[surface] = read_mesh(cache, surface)
        p, normal = window(mesh[surface], case)
        known, target = masks(case)
        draft = thin_plate_fill(np.where(known[..., None], p, 0), known, target)
        # Match the archived arrays, including their unused outer margin.
        draft[~(known | target)] = p[~(known | target)]
        arrays = {
            "P": p.astype("f4"),
            "V": np.ones_like(known),
            "N": normal.astype("f4"),
            "K": known,
            "S": target,
            "E": draft.astype("f4"),
        }
        if upstream and name == "0139_w059__00_fill_ring_k20_s40__L2":
            check_example(upstream, case, arrays)
            print("Matched the released 1.9 mm example")
        folder = out / name
        folder.mkdir()
        (folder / "case.json").write_text(json.dumps(case, indent=2) + "\n")
        np.savez_compressed(folder / "arrays.npz", **arrays)
        actual = evaluate(folder, arrays["E"])
        delta = check_control(actual, row["E"])
        print(
            f"{name}  E {actual['score']:.4f}  threshold count delta {delta:+}",
            flush=True,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for the 12 cases")
    parser.add_argument("--cache", type=Path, help="Source mesh cache")
    parser.add_argument(
        "--upstream",
        type=Path,
        help="Verify the original example in the pinned SurfNet checkout",
    )
    args = parser.parse_args()
    build(args.output, args.cache or args.output.parent / "meshes", args.upstream)


if __name__ == "__main__":
    main()
