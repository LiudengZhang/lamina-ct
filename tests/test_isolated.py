"""Regression tests for independent corrections across complete cuts."""

import base64
import json
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pytest

from lamina import cli, isolated, merge, opposed
from lamina.guidance import plan


def test_complete_faces_and_fixed_rim():
    # Diagonals connect if the other two corners are fixed. The same
    # diagonals over an incomplete quad do not share a face.
    for grid, expected in [
        ([[2, 1], [1, 2]], [[1, 0], [0, 1]]),
        ([[2, 0], [1, 2]], [[1, 0], [0, 2]]),
        ([[2, 1, 2], [2, 1, 2]], [[1, 0, 2], [1, 0, 2]]),
        ([[1, 1, 0], [2, 2, 2]], [[0, 0, 0], [1, 1, 2]]),
        ([[2, 2, 2]], [[1, 2, 3]]),
        ([[1, 0], [0, 1]], [[0, 0], [0, 0]]),
    ]:
        np.testing.assert_array_equal(
            isolated.components(np.array(grid, "u1")), expected
        )
    for bad in (np.array([2]), np.array([[1, 3]]), np.array([[-1, 2]])):
        with pytest.raises(ValueError):
            isolated.components(bad)


@pytest.fixture
def split():
    r, c = np.mgrid[:25, :25]
    q = np.stack([c + 1, r + 1, 60 + np.sin(c / 3)], axis=-1)
    s = (r >= 4) & (c >= 4) & (r < 21) & (c < 21)
    model = plan(q, ~s, s)
    visible = np.where(s, 2, 1).astype("u1")
    # Drop a column that doesn't contain a proposed mark.
    col = next(x for x in (12, 11, 13, 10, 14, 9) if x not in model.sites[:, 1])
    visible[s & (c == col)] = 0
    return model, visible, opposed.rim_offsets(model, q, ~s, s)


@pytest.mark.parametrize("use_opposed", [False, True])
def test_no_cross_cut_displacement(split, use_opposed):
    model, visible, u = split
    offsets = u if use_opposed else None
    labels = isolated.components(visible)
    assert labels.max() == 2
    ids = np.arange(5)
    pieces = labels[tuple(model.sites.T)]
    assert set(pieces) == {1, 2}
    active = np.bincount(pieces).argmax()
    selected = ids[pieces == active]
    moves = np.array([-3.0, 4.0, 1.0, 2.0])[: len(selected)]
    field = isolated.response(model, selected, moves, visible, offsets)
    np.testing.assert_array_equal(field[labels != active], 0)
    ordinary = (
        model.response(selected, moves)
        if offsets is None
        else opposed.response(model, selected, moves, offsets)
    )
    np.testing.assert_array_equal(field[labels == active], ordinary[labels == active])
    assert np.max(np.abs(ordinary[(labels != active) & (labels > 0)])) > 0.01
    both = np.ones(5)
    both[selected] = moves
    full = isolated.response(model, ids, both, visible, offsets)
    np.testing.assert_array_equal(full[labels == active], field[labels == active])
    np.testing.assert_allclose(full[tuple(model.sites.T)], both, atol=1e-8)
    np.testing.assert_array_equal(isolated.response(model, [], [], visible, offsets), 0)


def test_invalid_pieces_or_pins(split):
    model, visible, _ = split
    for ids, moves in [
        ([1, 1], [1, 2]),
        ([-1], [2]),
        ([0.1], [3]),
        ([0], []),
        ([5], [2]),
        ([2], [17]),
    ]:
        with pytest.raises(ValueError):
            isolated.response(model, ids, moves, visible)
    with pytest.raises(ValueError, match="two retained"):
        isolated.response(model, [], [], np.where(visible == 0, 2, visible))
    visible[tuple(model.sites[0])] = 0
    with pytest.raises(ValueError, match="Cannot pin"):
        isolated.response(model, [0], [1], visible)


@pytest.mark.parametrize("use_opposed", [False, True])
def test_archive_replay_and_fail_closed(tmp_path, use_opposed):
    page = tmp_path / "gap_893.html"
    with ZipFile(Path(__file__).resolve().parents[1] / "examples/gap_893.zip") as z:
        page.write_bytes(z.read(page.name))
    data = json.JSONDecoder().raw_decode(page.read_text().split("const data=", 1)[1])[0]
    # Use the verified geometry from the real kit, relocated to a crop.
    from lamina.panel import save

    data["offset"] = [0, 0]
    crop = tmp_path / "crop.html"
    save(crop, data)
    data = json.JSONDecoder().raw_decode(crop.read_text().split("const data=", 1)[1])[0]
    h, w = data["h"], data["w"]
    grid = np.frombuffer(base64.b64decode(data["grid"]), "u1").reshape(h, w)
    q = (
        np.frombuffer(base64.b64decode(data["xyz"]), "<f8")
        .reshape(h, w, 3)
        .astype("f4")
    )
    x = np.indices((h, w))[1]
    left = (grid == 2) & (x == 26)
    labels = isolated.components(np.where(left, 0, grid))
    moves = [3, -2, None, None, None]
    marks = [
        {"row": r, "col": c, "shift": v}
        for (r, c), v in zip(data["sites"], moves, strict=True)
    ]
    prefix = "partial-v1/isolated-v1/" + ("opposed-v1/" if use_opposed else "")
    rec = {
        "panel_id": prefix + data["id"],
        "isolated": True,
        "open_indices": np.flatnonzero(left).tolist(),
        "sites": marks,
    }
    if use_opposed:
        rec["strategy"] = "opposed-v1"
    edits = tmp_path / "edits.zip"

    def write(item):
        with ZipFile(edits, "w") as z:
            z.writestr("review.json", json.dumps(item))

    write(rec)
    with pytest.raises(ValueError, match="isolated edits"):
        merge.load_marks(crop, edits)
    active = labels[tuple(data["sites"][0])]
    assert active == labels[tuple(data["sites"][1])]
    for source in (False, True):
        base = tmp_path / f"base_{source}"
        out = tmp_path / f"out_{source}"
        inp = q.copy()
        if source:
            inp[grid == 2] = -1
        cli._write(base, inp, {"scale": data["scale"]}, None)
        merge.merge(base, crop, edits, out, source=source)
        patched = cli._sheet(out)[0]
        np.testing.assert_array_equal(patched[left], -1)
        np.testing.assert_array_equal(
            patched[~left & (labels != active)], q[~left & (labels != active)]
        )
        assert np.any(patched[labels == active] != q[labels == active])
    other = tmp_path / "broken"
    for invalid in [
        {k: v for k, v in rec.items() if k != "open_indices"},
        {k: v for k, v in rec.items() if k != "isolated"},
        {**rec, "isolated": 1},
        {**rec, "isolated": False},
        {**rec, "panel_id": rec["panel_id"].replace("isolated-v1/", "")},
        {**rec, "open_indices": [rec["open_indices"][0]]},
    ]:
        write(invalid)
        with pytest.raises(ValueError):
            merge.merge(base, crop, edits, other, source=True)
        assert not other.exists()


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
def test_browser_labels_agree_on_fragmented_charts():
    rng = np.random.default_rng(8429)
    grids = [
        rng.integers(0, 3, tuple(rng.integers(1, 25, 2)), dtype="u1")
        for _ in range(128)
    ]
    source = Path(isolated.__file__).with_suffix(".js").read_text()
    js = (
        source
        + """
const charts=JSON.parse(require('fs').readFileSync(0,'utf8'));
process.stdout.write(JSON.stringify(charts.map(([width,values])=>
  Array.from(cutParts(Uint8Array.from(values),width).labels))));
"""
    )
    encoded = json.dumps([(g.shape[1], g.ravel().tolist()) for g in grids])
    rows = json.loads(
        subprocess.run(
            ["node", "-e", js],
            input=encoded,
            text=True,
            check=True,
            capture_output=True,
        ).stdout
    )
    for chart, labels in zip(grids, rows, strict=True):
        np.testing.assert_array_equal(isolated.components(chart).ravel(), labels)
