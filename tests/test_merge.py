"""Check the full round trip through a browser ZIP and a nonzero crop offset."""

import json
import shutil
import subprocess
from zipfile import ZipFile

import numpy as np
import pytest
import tifffile
import zarr
from PIL import Image

from lamina import cli, merge
from lamina.guidance import plan


@pytest.fixture
def existing(tmp_path):
    r, c = np.mgrid[:30, :27]
    q = np.stack((c * 3 + 4, r * 3 + 5, 55 + 0.3 * r - c * 0.15), -1)
    hole = (r >= 13) & (r <= 19) & (c >= 10) & (c <= 17)
    valid = (r > 9) & (r < 23) & (c > 6) & (c < 21)
    meta = {"scale": [1 / 12, 1 / 12]}
    mask = np.full(r.shape, 255, "u1")
    mask[:2] = 0
    xyz = (4 * q + 1.5).astype("f4")
    base = tmp_path / "complete.tifxyz"
    cli._write(base, xyz, meta, mask)
    for name, m in (("rim", valid & ~hole), ("edit", hole)):
        Image.fromarray(m.astype("u1") * 255).save(tmp_path / (name + ".png"))
    zarr.save(str(tmp_path / "ct"), np.ones((100, 100, 100), "u1"))
    page = tmp_path / "local.html"
    cmd = [
        "--sheet",
        str(base),
        "--level",
        "2",
        "--known",
        str(tmp_path / "rim.png"),
        "--solve",
        str(tmp_path / "edit.png"),
        "--review",
        str(page),
        "--volume",
        str(tmp_path / "ct"),
        "--existing",
    ]
    cli.main(cmd)
    return base, page, xyz, valid, hole, mask


def fake_zip(page, path, delta=1, kind="valid"):
    data = json.JSONDecoder().raw_decode(page.read_text().split("const data=", 1)[1])[0]
    r, c = data["offset"]
    marks = [{"row": y + r, "col": x + c, "shift": delta} for y, x in data["sites"]]
    if kind == "site":
        marks[0]["col"] += 1
    with ZipFile(path, "w") as pack:
        pack.writestr(
            "review.json",
            json.dumps(
                {
                    "panel_id": "wrong" if kind == "identity" else data["id"],
                    "sites": marks,
                }
            ),
        )


@pytest.mark.parametrize("kind", ["identity", "site", "step", "wrong_mesh"])
def test_stale_inputs_rejected(existing, tmp_path, kind):
    base, page, xyz, _, _, _ = existing
    if kind == "wrong_mesh":
        xyz[16, 11, 0] += 0.5
        tifffile.imwrite(base / "x.tif", xyz[..., 0])
    archive = tmp_path / "edits.zip"
    fake_zip(page, archive, 1.25 if kind == "step" else 1, kind)
    out = tmp_path / "new"
    with pytest.raises(ValueError):
        merge.merge(base, page, archive, out)
    assert not out.exists()


@pytest.mark.skipif(not shutil.which("node"), reason="requires Node.js")
def test_third_party_replay(existing, tmp_path):
    base, page, xyz, valid, hole, mask = existing
    edits = tmp_path / "from_browser.zip"
    script = page.read_text().split("<script>", 1)[1].split("// UI", 1)[0]
    script += """
    const marks=[0,-2,null,2.5,null];
    const patch=patchZip(corrected(response(marks)),h,w,data.scale,provenance(marks));
    process.stdout.write(Buffer.from(patch));
    """
    edits.write_bytes(
        subprocess.run(
            ["node", "-"], input=script.encode(), check=True, capture_output=True
        ).stdout
    )
    out = tmp_path / "new.tifxyz"
    merge.merge(base, page, edits, out)
    original, _, _ = cli._sheet(base)
    corrected, _, output_mask = cli._sheet(out)
    np.testing.assert_array_equal(original, xyz)
    np.testing.assert_array_equal(corrected[~hole], original[~hole])
    np.testing.assert_array_equal(output_mask, mask)
    q = (xyz.astype(float) - 1.5) / 4
    a = plan(q[2:30], (valid & ~hole)[2:30], hole[2:30])
    expected = a.apply(q[2:30], [0, 1, 3], [0, -2, 2.5])
    np.testing.assert_array_equal(corrected[2:30], (expected * 4 + 1.5).astype("f4"))
    assert np.any(corrected[hole] != original[hole])
    with pytest.raises(ValueError):
        merge.merge(base, page, edits, out)
