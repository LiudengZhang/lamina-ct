"""Replay an experimental mark set from the shipped offline worked example."""

import io
import json
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pytest
import tifffile

from lamina import cli, merge, panel

KIT = Path(__file__).resolve().parents[1] / "examples" / "PHerc0814.zip"


@pytest.fixture
def example(tmp_path):
    page = tmp_path / "Lamina_PHerc0814.html"
    base = tmp_path / "base.tifxyz"
    base.mkdir()
    with ZipFile(KIT) as z:
        page.write_bytes(z.read(page.name))
        for name in ("meta.json", "x.tif", "y.tif", "z.tif"):
            (base / name).write_bytes(z.read("base.tifxyz/" + name))
    data = json.JSONDecoder().raw_decode(page.read_text().split("const data=", 1)[1])[0]
    return base, page, data


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
def test_opposed_export(example, tmp_path):
    base, page, _ = example
    js = page.read_text().split("<script>", 1)[1].split("// UI", 1)[0]
    js += """
const moves=[-4,5.5,null,2,-3];
const globalField=response(moves),local=opposedResponse(moves);
const assert=require('node:assert/strict');
assert(local.some((x,i)=>Math.abs(x-globalField[i])>.01));
moves.forEach((x,i)=>{if(x!==null)assert(Math.abs(x-local[index(i)])<1e-9)});
const review=recordOmissions(provenance(moves,true),[]);
process.stdout.write(patchZip(corrected(local),h,w,data.scale,review));
"""
    edits = tmp_path / "edits.zip"
    edits.write_bytes(
        subprocess.run(
            ["node", "-"], input=js.encode(), stdout=subprocess.PIPE, check=True
        ).stdout
    )
    out = tmp_path / "edited.tifxyz"
    merge.merge(base, page, edits, out)
    with ZipFile(edits) as z:
        record = json.loads(z.read("review.json"))
        assert record["panel_id"].startswith("opposed-v1/")
        assert record["strategy"] == "opposed-v1"
        patch = np.stack(
            [
                tifffile.imread(io.BytesIO(z.read(f"proposal.tifxyz/{axis}.tif")))
                for axis in "xyz"
            ],
            axis=-1,
        )
    np.testing.assert_array_equal(cli._sheet(out)[0], patch)


def test_strategy_binding(example, tmp_path):
    _, page, data = example
    edits = tmp_path / "edits.zip"

    def read(prefix, **kw):
        with ZipFile(edits, "w") as z:
            z.writestr(
                "review.json",
                json.dumps(dict(panel_id=prefix + data["id"], sites=[], **kw)),
            )
        return merge.load_marks(page, edits)[-1]

    for prefix, strategy in [
        ("opposed-v1/", "standard"),
        ("", "opposed-v1"),
        ("", "new-method"),
    ]:
        with pytest.raises(ValueError):
            read(prefix, strategy=strategy)
    assert read("partial-v1/opposed-v1/", strategy="opposed-v1", open_indices=[121])
    with pytest.raises(ValueError):
        read("partial-v1/", strategy="opposed-v1", open_indices=[121])
    del data["rimOffsets"]
    data["id"] = panel.fingerprint(data)
    page.write_text("const data=" + json.dumps(data))
    assert not read("")
    with pytest.raises(ValueError, match="lacks rim offsets"):
        read("opposed-v1/", strategy="opposed-v1")
