"""Build the offline inspection kits from verified outputs of benchmark.natural."""

import argparse
import base64
import json
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np

from benchmark.natural import GAPS, SOURCE
from lamina import cli, panel

REPO = Path(__file__).resolve().parents[1]


def pack(folder, path):
    with ZipFile(path, "x") as archive:
        for f in sorted(folder.rglob("*")):
            if f.is_file():
                name = f.relative_to(folder).as_posix()
                archive.writestr(
                    ZipInfo(name), f.read_bytes(), compress_type=ZIP_DEFLATED
                )
    with ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Corrupt archive")


def prepare(root, folder, size):
    html = root / f"gap_{size}.html"
    text = html.read_text(encoding="utf8")
    data = json.JSONDecoder().raw_decode(text.split("const data=", 1)[1])[0]
    if not data["observedGap"] or panel.fingerprint(data) != data["id"]:
        raise ValueError("Unexpected panel")
    r, c = data["offset"]
    h, w = data["h"], data["w"]
    win = np.s_[r : r + h, c : c + w]
    source = root / "meshes" / SOURCE["surface"]
    xyz, meta, _ = cli._sheet(source)
    proposal, _, _ = cli._sheet(root / f"gap_{size}.tifxyz")
    target = np.frombuffer(base64.b64decode(data["grid"]), "u1").reshape(h, w) == 2
    coords = np.frombuffer(base64.b64decode(data["xyz"]), "<f8").reshape(h, w, 3)
    if (
        target.sum() != size
        or not np.all(xyz[win][target] == -1)
        or np.any(xyz[win][~target] != proposal[win][~target])
        or not np.array_equal(coords.astype(proposal.dtype), proposal[win])
    ):
        raise ValueError("Panel does not match the proposed geometry")
    for name, arr in (("input", xyz), ("proposal", proposal)):
        dest = folder / f"{name}_{size}.tifxyz"
        cli._write(dest, arr[win], meta, None)
        if not np.array_equal(cli._sheet(dest)[0], arr[win]):
            raise ValueError("Coordinate round trip failed")
    (folder / html.name).write_bytes(html.read_bytes())
    (folder / "LICENSE").write_bytes((REPO / "LICENSE").read_bytes())
    (folder / "README.txt").write_text(
        f"""PHerc0814 | {size:,} missing vertices | No reference inside this gap

Open {html.name} locally in a desktop browser. No installation or network
connection is needed. In XY slices hide Proposal. Trace the fixed sheet from
both sides. Compare Proposal and Rim only across all 17 slices. Inspect
Surface and both sections. If the layer changes or a tear seems possible,
leave the gap open. The view covers only part of the surface.
In Surface, choose Leave open and paint over a doubtful part. The rim is
protected. Stripes also include detached fragments. Removing a marked site
clears its mark. Undo restores it. Recheck retained fibers and XY slices.
The signal hint describes the starting fit and can miss layer jumps.
Use Inspect to check both sections at any sampled grid point without editing.
Locate on XY works only inside this small stack. Opposing depth changes can
be compared with the experimental local correction. Check both versions.
The optional review note and timer stay on your device.

The two tifxyz folders are inspection crops for a separate scratch project.
They start at full mesh row {r}, column {c} and contain {h} rows by {w} columns.
Both use global XYZ of PHerc0814 volume 20260309142202 at level zero.
Input retains the gap. Proposal is an unverified automatic estimate.
Do not use either crop as a full merge base or overwrite production work.
Use the HTML you edited and its matching Download tifxyz ZIP with the
current lamina.merge --source on the original full mesh. To rebuild the
whole example run python -m benchmark.natural --gap {size}.

Guide, source, feedback and reproduction
https://github.com/LiudengZhang/lamina-ct/blob/main/TRIAL.md

G. Angelotti et al., Vesuvius Challenge – CT Scans of Herculaneum Papyri, 2026.
https://scrollprize.org/data#how-to-cite
Segment 20250929040153-auto_grown_20250929040153260 on volume 20260309142202.
Cropped mesh, estimated fill and contrast-adjusted CT samples at level 2
(9.596 micrometers, native 2.399 micrometers). Data and derivatives retain
CC BY-NC 4.0 https://creativecommons.org/licenses/by-nc/4.0/
Software under the MIT license in LICENSE.
""",
        encoding="utf8",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for n in GAPS:
        with tempfile.TemporaryDirectory() as d:
            prepare(args.root, Path(d), n)
            pack(Path(d), args.out / f"gap_{n}.zip")
