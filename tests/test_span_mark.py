import re

import numpy as np
import pytest
import zarr

from lamina import cli
from lamina import span_mark as mark


def test_dark_site_and_spread():
    samples = np.zeros((160, 200, 37), dtype="f4")
    obs = mark.observe(samples)
    assert list(obs["sites"][2]) == [-1, -1]
    with pytest.raises(ValueError):
        mark.move(obs, 2, 1)
    samples[:] = 100 + 45 * np.cos((np.arange(37) - 18) / 3)
    samples[70:91, 90:111] = 200 - samples[70:91, 90:111]
    samples[80, 100] = 0
    obs = mark.observe(samples)
    np.testing.assert_array_equal(obs["sites"][1], (80, 80))
    with pytest.raises(ValueError):
        mark.move(obs, 1, 10)
    i, j = obs["sites"][2]
    assert abs(i - 80) + abs(j - 80) == 1
    assert mark.choose_width(obs, 2, 10) == "along"
    assert mark.choose_width(obs, 2, 1) == "small"
    field = mark.move(obs, 2, 10)
    assert field[i, j] == 10 and field[80, 80] == 0
    assert field[i + 10, j] < field[i, j + 10]
    assert not field[0].any()
    for depth in (17, -17, 2.1, np.nan):
        with pytest.raises(ValueError):
            mark.move(obs, 2, depth)


@pytest.mark.parametrize("vertical", [False, True])
def test_span_review(tmp_path, capsys, vertical):
    mesh = tmp_path / "mesh"
    ct = tmp_path / "vol"
    view = tmp_path / "view.png"
    output = tmp_path / "copy"
    r, c = np.indices((200, 200))
    xyz = np.stack((c + 1, r + 1, 0 * r + 30), axis=2).astype("f4")
    valid = (r >= 20) & (r < 180)
    if vertical:
        valid = valid.T
    with pytest.raises(ValueError):
        mark.select(xyz, None, (20, 20))
    xyz[~valid] = -1
    cli._write(mesh, xyz, {"scale": [1, 1]}, valid.astype("u1") * 255)
    vol = zarr.open_array(
        str(ct), mode="w", shape=(64, 204, 204), chunks=(32, 102, 102), dtype="u1"
    )
    data = np.broadcast_to(
        (100 + 30 * np.sin(np.arange(64)))[:, None, None], vol.shape
    ).astype("u1")
    data[:, 110:145, 60:86] = 200 - data[:, 110:145, 60:86]
    vol[:] = data
    args = ["--sheet", str(mesh), "--volume", str(ct), "--at", "20", "20"]
    mark.main(args + ["--view", str(view)])
    match = re.search(r"row (\d+) column (\d+). View ID (\w+)", capsys.readouterr().out)
    i, j = int(match[1]), int(match[2])
    assert 109 <= i < 144 and 59 <= j < 85
    assert view.read_bytes().startswith(b"\x89PNG")
    apply = args + ["--apply", match[3], "2", "--out", str(output)]
    vol[30, i + 1, j + 1] = 255
    with pytest.raises(SystemExit):
        mark.main(apply)
    assert not output.exists()
    vol[:] = data
    mark.main(apply)
    edited, meta, mask = cli._sheet(output)
    keep = np.ones_like(valid)
    keep[20:-20, 20:-20] = False
    np.testing.assert_array_equal(edited[keep], xyz[keep])
    np.testing.assert_array_equal(mask, valid * 255)
    np.testing.assert_array_equal(cli._sheet(mesh)[0], xyz)
    assert meta["lamina_span_mark"]["view"] == match[3]
    assert edited[i, j, 2] == 28
    with pytest.raises(SystemExit):
        mark.main(apply)


def test_frozen_span_trials():
    import csv
    from collections import defaultdict
    from itertools import product

    from benchmark import span_mark as replay

    groups = defaultdict(list)
    with replay.TABLE.open() as f:
        for row in csv.DictReader(f):
            groups[row["case"], row["axis"]].append(row)
    assert len(groups) == 13
    assert list(mark.WIDTHS.values()) == [tuple(x) for x in replay.PLAN["widths"]]
    for rows in groups.values():
        keys = list(product(replay.METHODS, map(str, replay.PLAN["offsets"])))
        assert [(r["method"], r["offset"]) for r in rows] == keys
        assert len({r["base"] for r in rows}) == 1
        for r in rows:
            total = int(r["total"])
            assert total == 25598
            base, bad = int(r["base"]), int(r["bad"])
            assert int(r["before"]) == (10 * base > total)
            assert int(r["after"]) == (10 * bad > total)
            assert base - bad == int(r["fixed"]) - int(r["added"])
            assert int(r["missing"]) <= bad <= total
            if r["status"] != "used":
                assert r["fixed"] == r["added"] == "0"
                assert r["missing"] == r["base_missing"]
            if r["method"] == "guarded" and r["width"] == "along":
                assert abs(int(r["hit"]) + int(r["offset"])) >= 8


@pytest.mark.parametrize("vertical", [False, True])
def test_mark_union(vertical):
    from benchmark.span_mark import common_grid

    target = np.zeros((200, 200), bool)
    target[20:-20, 20:-20] = True
    grid, sites = common_grid(target, [(80, 80), (2, 4), (2, 4), (-1, -1)], vertical)
    assert target.sum() == 25600 and grid.sum() == 25598
    assert sites[-1] == -1
    assert not grid[100, 100]
    assert not grid[(24, 22) if vertical else (22, 24)]
