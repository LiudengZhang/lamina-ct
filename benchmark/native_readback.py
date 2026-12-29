"""Check the public Lamina kits with Volume Cartographer's vc_tifxyz2obj.

Run from the repository root or supply --surface with small tifxyz patches.
Tested on the native Linux 583a11a converter with regular float32 meshes.
The CLI must support --keep=100 and --no-inpaint. Avoid full-scroll grids
as the temporary OBJ and comparison arrays may be large.
"""

import argparse
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import tifffile


def check(obj, folder):
    xyz = np.stack([tifffile.imread(folder / f"{a}.tif") for a in "xyz"], axis=-1)
    meta = json.loads((folder / "meta.json").read_text())
    h, w, _ = xyz.shape
    valid = np.isfinite(xyz).all(-1) & (xyz[..., :2] >= 0).all(-1) & (xyz[..., 2] > 0)
    if (folder / "mask.tif").exists():
        valid &= tifffile.imread(folder / "mask.tif") != 0
    quads = valid[1:, 1:] & valid[:-1, :-1] & valid[1:, :-1] & valid[:-1, 1:]
    # Only vertices belonging to a complete quad can appear in an OBJ.
    keep = np.zeros_like(valid)
    for i in (0, 1):
        for j in (0, 1):
            keep[i : i + h - 1, j : j + w - 1] |= quads
    vertices, uv, faces = [], [], []
    for line in obj.read_text().splitlines():
        if line.startswith("v "):
            vertices.append([float(v) for v in line.split()[1:]])
        if line.startswith("vt "):
            uv.append([float(v) for v in line.split()[1:]])
        if line.startswith("f "):
            tri = [tuple(int(v) - 1 for v in x.split("/")) for x in line.split()[1:]]
            assert len(tri) == 3 and all(a == b == c for a, b, c in tri)
            faces.append([a for a, b, c in tri])
    assert len(vertices) == len(uv) == keep.sum()
    assert len(faces) == 2 * quads.sum()
    # Coordinates in the OBJ are scaled by reciprocal XY mesh scale.
    xy = np.asarray(uv) * meta["scale"]
    np.testing.assert_allclose(xy, np.rint(xy), atol=2e-5, rtol=1e-7)
    col, row = np.rint(xy).astype(int).T
    indices = np.ravel_multi_index((row, col), (h, w))
    np.testing.assert_array_equal(np.sort(indices), np.flatnonzero(keep))
    # vc_tifxyz2obj emits six fractional digits. Large scanner coordinates
    # should round-trip exactly as float32. Allow .5e-6 at the volume origin.
    np.testing.assert_allclose(
        np.asarray(vertices), xyz[row, col].astype("f4"), atol=5.1e-7, rtol=0
    )
    exact = np.array_equal(np.asarray(vertices, dtype="f4"), xyz[row, col].astype("f4"))
    # Validate both triangles of each valid quad, including the diagonal.
    base = np.flatnonzero(quads.ravel())
    base += base // (w - 1)
    expected = np.stack(
        [base[:, None] + [0, 1, w], base[:, None] + [1, w, w + 1]], axis=1
    )
    corners = np.sort(indices[np.asarray(faces)], axis=1)
    np.testing.assert_array_equal(corners, expected.reshape(-1, 3))
    print(
        f"{folder.name}  {h} x {w}  {len(uv)} vertices  {len(faces)} triangles  float32 exact={exact}  OK"
    )


def run(tool, kit, name):
    with TemporaryDirectory() as tmp, ZipFile(kit) as archive:
        root = Path(tmp)
        folder = root / name
        folder.mkdir()
        for key in ("meta.json", "x.tif", "y.tif", "z.tif", "mask.tif"):
            src = f"{name}/{key}"
            if key == "mask.tif" and src not in archive.namelist():
                continue
            (folder / key).write_bytes(archive.read(src))
        convert(tool, folder)


def convert(tool, folder):
    with TemporaryDirectory() as tmp:
        obj = Path(tmp) / "mesh.obj"
        subprocess.run(
            [tool, str(folder), str(obj), "--keep=100", "--no-inpaint"],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        check(obj, folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", default="vc_tifxyz2obj")
    parser.add_argument("--kits", type=Path, default=Path("examples"))
    parser.add_argument("--edits", type=Path, nargs="*", default=[])
    parser.add_argument(
        "--surface",
        type=Path,
        nargs="+",
        help="Check these crops instead of the bundled examples",
    )
    args = parser.parse_args()
    if args.surface:
        for folder in args.surface:
            print(folder.parent.name + "/", end="")
            convert(args.tool, folder)
        raise SystemExit(0)
    for size in (893, 1158):
        for key in ("input", "proposal"):
            run(args.tool, args.kits / f"gap_{size}.zip", f"{key}_{size}.tifxyz")
    run(args.tool, args.kits / "PHerc0814.zip", "base.tifxyz")
    for edited in args.edits:
        print(edited.name)
        run(args.tool, edited, "proposal.tifxyz")
