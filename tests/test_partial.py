"""Verify interactive gap-only exclusions and replay against the original sheet."""

import json
import shutil
import subprocess
from zipfile import ZipFile

import numpy as np
import pytest
import zarr

from lamina import cli, merge, repair
from lamina.window import Window


@pytest.fixture
def scene(tmp_path):
    r, c = np.mgrid[:55, :51]
    q = np.stack((10 + 3 * c, 12 + 3 * r, 55 + 0 * r), axis=-1).astype("f4")
    missing = (r >= 20) & (r < 34) & (c >= 19) & (c < 32)
    q[missing] = -1
    flags = np.where(missing, 0, 255).astype("u1")
    flags[0, 0] = 0
    source = tmp_path / "source.tifxyz"
    cli._write(source, q, {"scale": [1 / 3, 1 / 3]}, flags)
    volume = tmp_path / "scan.zarr"
    zarr.open_array(
        str(volume), mode="w-", shape=(110, 210, 210), dtype="u1", fill_value=120
    )
    page = tmp_path / "panel.html"
    repair.main(
        [
            "--sheet",
            str(source),
            "--at",
            "24",
            "24",
            "--volume",
            str(volume),
            "--review",
            str(page),
        ]
    )
    assert set(tmp_path.iterdir()) == {source, volume, page}
    data = json.JSONDecoder().raw_decode(page.read_text().split("const data=", 1)[1])[0]
    assert data["partialVersion"] == 1 and data["support"]["reason"] == "flat"
    a, b = data["offset"]
    marks = [
        {"row": int(a + y), "col": int(b + x), "shift": None} for y, x in data["sites"]
    ]
    return source, page, data, marks, q, flags, missing


def archive(path, data, marks, skipped):
    with ZipFile(path, "w") as z:
        z.writestr(
            "review.json",
            json.dumps(
                {
                    "panel_id": "partial-v1/" + data["id"],
                    "open_indices": skipped,
                    "sites": marks,
                }
            ),
        )


def test_replay_protects_masks_and_source(scene, tmp_path):
    src, page, d, marks, q, flags, target = scene
    first = 15 * d["w"] + 15
    edits = tmp_path / "edits.zip"
    archive(edits, d, marks, [first])
    out = tmp_path / "applied"
    merge.main(
        [
            "--source",
            str(src),
            "--panel",
            str(page),
            "--edits",
            str(edits),
            "--out",
            str(out),
        ]
    )
    result, _, mask = cli._sheet(out)
    kept = target.copy()
    kept[20, 19] = False
    np.testing.assert_array_equal(result[~kept], q[~kept])
    np.testing.assert_array_equal(mask[~kept], flags[~kept])
    assert np.all(result[kept, 2] > 0) and np.all(mask[kept] == 255)
    np.testing.assert_array_equal(cli._sheet(src)[0], q)
    with pytest.raises(ValueError, match="contains data"):
        merge.merge(out, page, edits, tmp_path / "stale", source=True)
    with pytest.raises(ValueError, match="geometry"):
        merge.merge(src, page, edits, tmp_path / "wrong")


def test_invalid_exclusions_never_write(scene, tmp_path):
    src, page, d, marks, q, flags, _target = scene
    first = 15 * d["w"] + 15
    edits = tmp_path / "bad.zip"
    out = tmp_path / "bad"

    def rejected(skip):
        archive(edits, d, marks, skip)
        with pytest.raises(ValueError):
            merge.merge(src, page, edits, out, source=True)
        assert not out.exists()

    for idx in (
        [],
        [0],
        [-1],
        [first, first],
        [True],
        [first + 0.5],
        [d["h"] * d["w"]],
        None,
    ):
        rejected(idx)
    # Removing all but a floating fragment is not a legitimate partial fit.
    all_cells = [r * d["w"] + c for r in range(15, 29) for c in range(15, 28)]
    rejected([i for i in all_cells if i != 20 * d["w"] + 20])
    marks[0]["shift"] = 0.5
    rejected(all_cells)
    d["observedGap"] = False
    with pytest.raises(ValueError, match="missing gap"):
        merge.replay(q, {"scale": d["scale"]}, flags, d, marks, source=True)
    np.testing.assert_array_equal(cli._sheet(src)[0], q)


@pytest.mark.skipif(not shutil.which("node"), reason="node required")
def test_mixed_edits_replay_and_islands(scene, tmp_path):
    source, page, _data, _marks, q, _flags, target = scene
    editor = page.read_text().split("<script>", 1)[1].split("// UI", 1)[0]
    script = (
        editor
        + """
const assert=require("assert").strict;
const cut=new Uint8Array(total);
brushCells(cut,grid,w,15,15,1,true);
assert.equal(cut.reduce((a,b)=>a+b),3);
const moves=[.5,null,null,null,null], retain=connectedGrid(grid,cut,w);
const left=Array.from(grid.keys()).filter(i=>grid[i]===2 && !retain[i]);
assert.equal(left.length,3);
const edited=omitFromMesh(corrected(response(moves)),left);
const pack=patchZip(edited,h,w,data.scale,recordOmissions(provenance(moves),left));
const island=Array.from(grid,n=>n===2);
island[18*w+18]=0;
assert.equal(connectedGrid(grid,island,w)[18*w+18],0);
assert.equal(connectedGrid(grid,island,w)[0],1);
process.stdout.write(Buffer.from(pack));
"""
    )
    path = tmp_path / "drawn.zip"
    path.write_bytes(
        subprocess.run(
            ["node", "-"], input=script.encode(), check=True, capture_output=True
        ).stdout
    )
    dest = tmp_path / "out"
    merge.merge(source, page, path, dest, source=True)
    out, _, mask = cli._sheet(dest)
    assert (mask[target] == 0).sum() == 3
    assert np.all(out[target & (mask == 0)] == -1)
    np.testing.assert_array_equal(out[~target], q[~target])


def test_window_hit_bypass_and_eviction():
    src = np.arange(10 * 20 * 30, dtype="int32").reshape(10, 20, 30)
    cache = Window(src, max_bytes=4 * 5 * 10 * 20)
    for key in [
        np.s_[2:7, 3:13, 2:22],
        np.s_[3:6, 4:9, 3:13],
        np.s_[2:4, 3:5, 2:4],
        np.s_[:, :, :],
        np.s_[2:4, 3:5, 2:4],
        np.s_[0:0, :, :],
    ]:
        np.testing.assert_array_equal(cache[key], src[key])
    assert (cache.reads, cache.hits) == (3, 2)
    assert cache.bytes_read == 4 * (5 * 10 * 20 + 6000 + 8)
    with pytest.raises(TypeError):
        cache[::2, :, :]
