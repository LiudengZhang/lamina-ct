"""Apply a PHerc0814 example export to a new copy of the complete public sheet."""

import argparse
import base64
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile

import numpy as np

from . import cli, merge

SOURCE = {
    "surface": "PHerc0814_20250929040153.tifxyz",
    "mesh": "PHerc0814/segments/20250929040153-auto_grown_20250929040153260/mesh/"
    "20250929040153-on-20260309142202-2.399um.tifxyz",
    "sha256": [
        "bdfaf16f2dcf618b2c5f0595d281fba02b9bace66a312a8f500ed386eb0e6046",
        "ffffbe08f4a29c9469be24cb848e689c13838362e8a79dd76b33d2c968041b74",
        "88245a095da884bffe3845e8157af377d3c748fb7a8bdb0e6a87c24d40191523",
        "49396bd106518ed0c6c731bcc7517cdb96eacc331cfdefed90bb1be89c5aa531",
    ],
}

BASE = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"
PANELS = {
    "533027dc3bc084d8c3a07be96b2e5e97d2a4cf40a590f5fdf05ee30ca65732a9": 893,
    "1f5767924f29e09ae80503498c97e5a6ea2a7c896a6155f385f5d7c824b63dc5": 1158,
}


def original(folder, fetch):
    """Read only the four published files. Check bytes before interpreting TIFFs."""
    for name, digest in zip(
        ("meta.json", "x.tif", "y.tif", "z.tif"), SOURCE["sha256"], strict=True
    ):
        path = folder / name
        if fetch:
            with urlopen(BASE + SOURCE["mesh"] + "/" + name, timeout=90) as response:
                raw = response.read(8_000_000)
        else:
            raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Expected the original full PHerc0814 sheet ({name})")
        if fetch:
            with path.open("xb") as handle:
                handle.write(raw)
    if (folder / "mask.tif").exists():
        raise ValueError("The public PHerc0814 sheet has no mask.tif")


def apply(panel, edits, out, source=None):
    if out.exists() or (source and source.resolve() in out.resolve().parents):
        raise ValueError("Choose a new output outside the original sheet")
    data, marks, omitted, opposed, isolated, local = merge._load_marks(panel, edits)
    size = PANELS.get(data["id"])
    if size is None:
        raise ValueError(
            "Use one of the two real PHerc0814 gap kits. For other panels use lamina-merge"
        )
    with TemporaryDirectory() as scratch:
        folder = source or Path(scratch)
        original(folder, source is None)
        xyz, meta, mask = cli._sheet(folder)
        before = xyz.copy()
        pins, kept = merge.replay(
            xyz,
            meta,
            mask,
            data,
            marks,
            omitted=omitted,
            source=True,
            use_opposed=opposed,
            isolated=isolated,
            local=local,
        )
        changed = (xyz != before).any(axis=2)
        r, c = data["offset"]
        h, w = data["h"], data["w"]
        grid = np.frombuffer(base64.b64decode(data["grid"]), dtype="u1").reshape(h, w)
        expected = grid == 2
        expected.flat[omitted] = False
        if (
            not np.array_equal(changed[r : r + h, c : c + w], expected)
            or kept + len(omitted) != size
            or changed.sum() != kept
            or not np.all(before[changed] == -1)
        ):
            raise ValueError("Unexpected change outside the reviewed gap")
        cli._write(out, xyz, meta, mask)
        if not np.array_equal(cli._sheet(out)[0], xyz):
            raise ValueError("Output readback failed. Discard this copy.")
    print(
        f"PHerc0814 | {size} in gap | {pins} marks | {kept} proposed | {len(omitted)} left open"
    )
    print(
        f"{changed.size - size} grid entries outside the gap unchanged. Verified XYZ in {out}"
    )
    print(
        "Inspect on CT before use. The gap has no reference. Retain the HTML and edits ZIP."
    )
    print(
        "Vesuvius Challenge data and derivative mesh | CC BY-NC 4.0 | https://scrollprize.org/data#how-to-cite"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--fetch",
        action="store_true",
        help="Temporarily download the original public mesh (about 17 MiB)",
    )
    group.add_argument(
        "--source",
        type=Path,
        help="Unmodified local copy of the full PHerc0814 example mesh",
    )
    for key in ("panel", "edits", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        apply(args.panel, args.edits, args.out, args.source)
    except (OSError, BadZipFile, ValueError, KeyError, TypeError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
