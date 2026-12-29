"""Read the browser exporter with independent ZIP, TIFF and mesh readers."""

import io
import json
import shutil
import subprocess
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

import numpy as np
import pytest
import tifffile

from lamina.cli import _sheet

NODE = shutil.which("node")
SOURCE = Path(__file__).resolve().parents[1] / "lamina" / "export.js"
pytestmark = pytest.mark.skipif(NODE is None, reason="requires Node.js")


@pytest.mark.parametrize("dtype", ["Float32Array", "Float64Array"])
def test_export_roundtrip(dtype, tmp_path):
    xyz = np.array(
        [
            [[-1, -1, -1], [1001.07, 43, 84.2], [1010.3, 57, 818.03]],
            [[1450.3, 12.531, 999], [2100.21, 3, 951.75], [1800, 81, 1024.5]],
        ]
    )
    review = {"provenance": "PHerc0814 · 纸莎草", "edits": [{"row": 1, "col": 2}]}
    js = (
        SOURCE.read_text()
        + """
const item = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const args = [new DTYPE(item.xyz), 2, 3, [0.05, 0.025], item.review];
const bytes = patchZip(...args);
require('assert').deepStrictEqual(bytes, patchZip(...args));
process.stdout.write(bytes);
""".replace("DTYPE", dtype)
    )
    payload = json.dumps({"xyz": xyz.ravel().tolist(), "review": review}).encode()
    result = subprocess.run(
        [NODE, "-e", js], input=payload, capture_output=True, check=True
    )
    with ZipFile(io.BytesIO(result.stdout)) as z:
        assert z.testzip() is None
        assert set(z.namelist()) == {
            "proposal.tifxyz/meta.json",
            "review.json",
            "proposal.tifxyz/x.tif",
            "proposal.tifxyz/y.tif",
            "proposal.tifxyz/z.tif",
        }
        assert all(e.compress_type == ZIP_STORED for e in z.infolist())
        assert json.loads(z.read("review.json")) == review
        z.extractall(tmp_path)
    folder = tmp_path / "proposal.tifxyz"
    for axis in "xyz":
        with tifffile.TiffFile(folder / f"{axis}.tif") as f:
            assert len(f.pages) == 1 and f.pages[0].compression == 1
            assert f.pages[0].dtype == np.dtype("float32")
    coords, meta, mask = _sheet(folder)
    assert mask is None
    np.testing.assert_array_equal(coords, xyz.astype("f4"))
    assert meta["scale"] == [0.05, 0.025]
    valid = coords.reshape(-1, 3)[1:]
    np.testing.assert_array_equal(meta["bbox"], [valid.min(0), valid.max(0)])


def test_export_invalid_inputs():
    js = (
        SOURCE.read_text()
        + """
const check = require('assert').throws;
const put = (xyz,scale=[0.05,0.05]) => patchZip(new Float64Array(xyz),1,1,scale,{});
check(() => put([-1, -1, -1]), RangeError);
check(() => put([1, 2]), RangeError);
check(() => put([1, 2, NaN]), RangeError);
check(() => put([1, 2, 1e41]), RangeError);
check(() => put([1, 2, 3], [0, 0.05]), RangeError);
"""
    )
    subprocess.run([NODE, "-e", js], check=True)
