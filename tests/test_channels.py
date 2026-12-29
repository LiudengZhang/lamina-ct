"""Full-grid annotation carry-through and derived channel invalidation."""

import json
from zipfile import ZipFile

import numpy as np
import pytest
import tifffile
import zarr
from PIL import Image

from lamina import cli, combine, merge, repair


@pytest.fixture
def sheet(tmp_path):
    src = tmp_path / "original.tifxyz"
    r, c = np.mgrid[:50, :54]
    gap = (r >= 20) & (r < 28) & (c >= 21) & (c < 31)
    xyz = np.stack((c * 3 + 4, r * 3 + 3, r * 0 + 55), axis=-1).astype("f4")
    xyz[gap] = -1
    cli._write(src, xyz, {"scale": [1 / 3] * 2}, np.uint8(~gap) * 255)
    ink = np.arange(100 * 108, dtype="u2").reshape(100, 108)
    tifffile.imwrite(src / "ink.tif", ink, compression="deflate")
    tifffile.imwrite(src / "inpaint_support.tif", np.uint8(gap))
    meta = src / "meta.json"
    values = json.loads(meta.read_text())
    values["inpaint_support"] = {"status": "scored", "filled_cells": 80}
    meta.write_text(json.dumps(values))
    return src, xyz, gap


def test_repair_and_merge_keep_only_requested_annotation(sheet, tmp_path, capsys):
    src, xyz, gap = sheet
    original = {p.name: p.read_bytes() for p in src.iterdir()}
    volume = tmp_path / "ct.zarr"
    zarr.open_array(
        str(volume), mode="w-", shape=(110, 200, 200), dtype="u1", fill_value=120
    )
    proposed, page = tmp_path / "proposal", tmp_path / "local.html"
    repair.main(
        [
            "--sheet",
            str(src),
            "--at",
            "22",
            "25",
            "--volume",
            str(volume),
            "--out",
            str(proposed),
            "--review",
            str(page),
            "--keep-ink",
        ]
    )
    assert "inpaint_support.tif" in capsys.readouterr().err

    data = json.JSONDecoder().raw_decode(page.read_text().split("const data=", 1)[1])[0]
    a, b = data["offset"]
    marks = [{"row": a + y, "col": b + x, "shift": 1} for y, x in data["sites"]]
    edits = tmp_path / "edits.zip"
    with ZipFile(edits, "w") as pack:
        pack.writestr(
            "review.json", json.dumps({"panel_id": data["id"], "sites": marks})
        )
    reviewed = tmp_path / "reviewed"
    merge.main(
        [
            "--source",
            str(src),
            "--edits",
            str(edits),
            "--panel",
            str(page),
            "--out",
            str(reviewed),
            "--keep-ink",
        ]
    )
    for path in (proposed, reviewed):
        q, meta, valid = cli._sheet(path)
        np.testing.assert_array_equal(q[~gap], xyz[~gap])
        assert (valid == 255).all() and (q[gap, 2] > 0).all()
        assert (path / "ink.tif").read_bytes() == original["ink.tif"]
        assert not (path / "inpaint_support.tif").exists()
        assert meta["inpaint_support"]["status"] == "not_scored"
        assert "filled_cells" not in meta["inpaint_support"]
    assert {p.name: p.read_bytes() for p in src.iterdir()} == original
    assert np.any(cli._sheet(reviewed)[0][gap] != cli._sheet(proposed)[0][gap])


def test_default_skips_and_reports_extras(sheet, tmp_path, capsys):
    src, _, _ = sheet
    dest = tmp_path / "copy"
    (src / "other.tif").write_bytes(b"never decoded")
    cli._write(dest, *cli._sheet(src), source=src)
    assert {p.name for p in dest.iterdir()} == {
        "x.tif",
        "y.tif",
        "z.tif",
        "mask.tif",
        "meta.json",
    }
    stderr = capsys.readouterr().err
    assert all(
        name in stderr for name in ("ink.tif", "other.tif", "inpaint_support.tif")
    )
    assert cli._sheet(dest)[1]["inpaint_support"]["status"] == "not_scored"
    # Cropped assets and other callers without a full input path still drop old scores.
    old = {"scale": [1, 1], "inpaint_support": {"status": "scored"}}
    cli._write(tmp_path / "crop", cli._sheet(src)[0][:10, :10], old, None)
    assert cli._sheet(tmp_path / "crop")[1]["inpaint_support"]["status"] == "not_scored"
    assert old["inpaint_support"]["status"] == "scored"


@pytest.mark.parametrize(
    "bad",
    ["missing", "symlink", "shape", "stack", "rgb", "float", "truncated", "rotated"],
)
def test_bad_ink_rolls_back(sheet, bad, tmp_path):
    src, xyz, _ = sheet
    ink = src / "ink.tif"
    ink.unlink()
    if bad == "symlink":
        ink.symlink_to(src / "mask.tif")
    if bad == "shape":
        tifffile.imwrite(ink, np.zeros((100, 107), "u1"))
    if bad == "stack":
        tifffile.imwrite(ink, np.zeros((2, 50, 54), "u1"), photometric="minisblack")
    if bad == "rgb":
        tifffile.imwrite(ink, np.zeros(xyz.shape, "u1"), photometric="rgb")
    if bad == "float":
        tifffile.imwrite(ink, xyz[..., 0])
    if bad == "truncated":
        tifffile.imwrite(ink, np.zeros((50, 54), "u1"))
        ink.write_bytes(ink.read_bytes()[:-100])
    if bad == "rotated":
        tifffile.imwrite(
            ink, np.zeros((50, 54), "u1"), extratags=[(274, "H", 1, 6, False)]
        )
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="ink.tif"):
        cli._write(out, *cli._sheet(src), source=src, keep_ink=True)
    assert not out.exists()


def test_combine_uses_adaptive_annotation_only(sheet, tmp_path):
    src, _, gap = sheet
    r, c = np.indices(gap.shape)
    xyz = np.stack((c * 3 + 4, r * 3 + 3, r * 0 + 55), axis=-1).astype("f4")
    a, other = tmp_path / "adaptive", tmp_path / "other"
    for path in (a, other):
        cli._write(path, xyz, {"scale": [1 / 3] * 2}, None)
    (a / "ink.tif").write_bytes((src / "ink.tif").read_bytes())
    tifffile.imwrite(other / "ink.tif", np.zeros(gap.shape, "u1"))
    out = tmp_path / "blend"
    args = [
        "--adaptive",
        str(a),
        "--papyrus",
        str(other),
        "--out",
        str(out),
        "--keep-ink",
    ]
    for name, mask in [("known", ~gap), ("solve", gap)]:
        path = tmp_path / (name + ".png")
        Image.fromarray(np.uint8(mask) * 255).save(path)
        args.extend(["--" + name, str(path)])
    combine.main(args)
    assert (out / "ink.tif").read_bytes() == (src / "ink.tif").read_bytes()
