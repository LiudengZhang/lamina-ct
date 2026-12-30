import csv
import re
from collections import defaultdict
from itertools import product

import numpy as np
import pytest
import zarr
from PIL import Image

from benchmark import span_wide as replay
from lamina import cli
from lamina import span_mark as sm


def test_distant_support_and_reflection():
    d = np.arange(-34, 35)

    def peak(center):
        return 30 + 90 * np.exp(-(((d - center) / 3) ** 2))

    raw = np.broadcast_to(peak(0), (160, 200, 69)).astype("f4").copy()
    raw[:, 20:-20] = peak(-16) + 50 - 45 * np.exp(-((d / 3) ** 2))
    obs = sm.observe(raw[:, :, 16:-16])
    obs["sites"][2] = (80, 80)
    assert sm.supports_spread(raw, obs, np.full((160, 160), -16.0))
    assert not sm.supports_spread(raw, obs, np.full((160, 160), 16.0))
    guided, slope = sm.wide_field(raw, obs, -20)
    assert slope is not None and guided[80, 105] < -10
    # A contradictory answer must still reach its mark, but stay local.
    raw[80, 100, 54] = 200
    field, slope = sm.wide_field(raw, obs, 20)
    assert field[80, 80] == 20 and slope is None
    assert field[80, 105] == 0
    raw[80, 100, 53:56] = 0
    with pytest.raises(ValueError, match="No CT signal"):
        sm.wide_field(raw, obs, 20)
    for invalid in (-25, 16, 25, 17.5):
        with pytest.raises(ValueError):
            sm.wide_field(raw, obs, invalid)
    obs["sites"][2] = (0, 80)
    with pytest.raises(ValueError, match="surrounding"):
        sm.wide_field(raw, obs, -20)


def test_wide_view_id_and_inner_depth(tmp_path, capsys):
    mesh, ct = tmp_path / "mesh", tmp_path / "volume"
    r, c = np.indices((200, 200))
    xyz = np.stack((c + 1, r + 1, r * 0 + 40), axis=2).astype("f4")
    valid = (c >= 20) & (c < 180)
    xyz[~valid] = -1
    cli._write(mesh, xyz, {"scale": [1, 1]}, valid.astype("u1") * 255)
    vol = zarr.open_array(
        str(ct), mode="w", shape=(81, 204, 204), chunks=(27, 102, 102), dtype="u1"
    )
    data = np.broadcast_to(
        (100 + 30 * np.sin(np.arange(81)))[:, None, None], vol.shape
    ).astype("u1")
    data[:, 110:145, 60:86] = 200 - data[:, 110:145, 60:86]
    vol[:] = data
    args = ["--sheet", str(mesh), "--volume", str(ct), "--at", "20", "20"]

    def view(name, options):
        path = tmp_path / (name + ".png")
        sm.main(args + options + ["--view", str(path)])
        with Image.open(path) as image:
            assert image.size == (1110, 1256 if options else 808)
        return re.search(
            r"row (\d+) column (\d+). View ID (\w+)", capsys.readouterr().out
        ).groups()

    a = view("standard", [])
    b = view("wide", ["--wide"])
    assert a[:2] == b[:2] and a[2] != b[2]
    out = tmp_path / "wide"
    for token, depth in [(a[2], "2"), (b[2], "25")]:
        with pytest.raises(SystemExit):
            sm.main(args + ["--wide", "--apply", token, depth, "--out", str(out)])
        assert not out.exists()
    regular = tmp_path / "regular"
    sm.main(args + ["--apply", a[2], "2", "--out", str(regular)])
    sm.main(args + ["--wide", "--apply", b[2], "2", "--out", str(out)])
    np.testing.assert_array_equal(cli._sheet(regular)[0], cli._sheet(out)[0])
    assert cli._sheet(out)[1]["lamina_span_mark"]["limit"] == 24
    safe = tmp_path / "guard"
    with pytest.raises(SystemExit):
        sm.main(args + ["--bend-guard", "--view", str(tmp_path / "bad.png")])
    sm.main(args + ["--bend-guard", "--apply", a[2], "2", "--out", str(safe)])
    xyz, meta, _ = cli._sheet(safe)
    np.testing.assert_array_equal(xyz, cli._sheet(regular)[0])
    assert meta["lamina_span_mark"]["bend_guard"]
    assert not meta["lamina_span_mark"]["local_retry"]
    assert meta["lamina_span_mark"]["initial_new_quads"] == 0
    adaptive = tmp_path / "adaptive"
    request = ["--apply", b[2], "2", "--out", str(adaptive), "--adaptive-spread"]
    with pytest.raises(SystemExit):
        sm.main(args + request)
    assert not adaptive.exists()
    sm.main(args + ["--wide"] + request)
    edited, meta, flags = cli._sheet(adaptive)
    assert meta["lamina_span_mark"]["adaptive_spread"]
    assert meta["lamina_span_mark"]["bend_guard"]
    assert edited[int(b[0]), int(b[1]), 2] == xyz[int(b[0]), int(b[1]), 2]
    np.testing.assert_array_equal(flags, cli._sheet(mesh)[2])


def test_wide_ledger():
    groups = defaultdict(dict)
    with replay.TABLE.open() as f:
        for r in csv.DictReader(f):
            group = groups[r["case"], r["axis"]]
            key = r["method"], r["trial"], int(r["shift"])
            assert key not in group
            group[key] = r
            total = int(r["total"])
            assert total in (25597, 25598)
            assert int(r["before"]) == (10 * int(r["base"]) > total)
            assert int(r["after"]) == (10 * int(r["bad"]) > total)
            assert int(r["fixed"]) - int(r["added"]) == int(r["base"]) - int(r["bad"])
            if r["status"] != "used":
                assert r["fixed"] == r["added"] == "0"
                assert r["base_missing"] == r["missing"]
    assert len(groups) == 13 + 2 * (
        len(replay.PLAN["window_sha256"]) + len(replay.PLAN["confirm_sha256"])
    )
    for rows in groups.values():
        assert (
            len(
                {
                    (r["base"], r["base_missing"], r["base_largest"])
                    for r in rows.values()
                }
            )
            == 1
        )
        for trial, shifts in [
            ("offset", replay.PLAN["offsets"]),
            ("absolute", replay.PLAN["absolute_stress"]),
        ]:
            for key in product(replay.METHODS, [trial], shifts):
                assert key in rows
            for shift in shifts:
                assert (
                    rows["checked", trial, shift]["status"]
                    == rows["tilted", trial, shift]["status"]
                )


def test_isolated_bright_return_stays_local():
    d = np.arange(-34, 35)
    raw = (
        np.broadcast_to(30 + 90 * np.exp(-((d / 3) ** 2)), (160, 200, 69))
        .astype("f4")
        .copy()
    )
    raw[:, 20:-20] = (
        80 + 90 * np.exp(-(((d + 20) / 3) ** 2)) - 45 * np.exp(-((d / 3) ** 2))
    )
    raw[80, 100, 54] = 200
    obs = sm.observe(raw[:, :, 16:-16])
    obs["sites"][2] = (80, 80)
    field, slope = sm.wide_field(raw, obs, 20)
    assert slope is None and field[80, 80] == 20 and not field[80, 105]
