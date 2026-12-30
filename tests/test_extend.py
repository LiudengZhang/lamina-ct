"""One-sided extensions never silently reuse an occupied or masked area."""

import csv

import numpy as np
import pytest
import zarr

from benchmark.edge_cases import load, masks
from benchmark.edge_score import BUNDLE, TABLE, replay, unpack
from lamina import cli, extend


def test_whole_replay():
    with TABLE.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 78
    assert [{k: str(v) for k, v in row.items()} for row in replay()] == rows
    local = [r for r in rows if r["method"] == "V1"]
    assert sum(r["vs_S5"] == "rescued" for r in local) == 11
    assert sum(r["vs_G"] == "rescued" for r in local) == 1
    assert all(float(r["wrong_sheet"]) <= 0.10 for r in local)


def test_all_published_edge_selections_in_four_directions():
    with np.load(BUNDLE) as data:
        for row in load().values():
            case = row["case"]
            p, _, k, s, _ = unpack(data, case)
            seed = np.where(k[..., None], p, -1)
            np.testing.assert_array_equal((k, s), masks(case))
            for i, side in enumerate(("right", "up", "left", "down")):
                a, b = np.rot90(k, i), np.rot90(s, i)
                args = (
                    np.rot90(seed, i),
                    None,
                    np.argwhere(b).min(axis=0),
                    side,
                    case["case"]["size"],
                    case["case"]["known"],
                )
                known, solve = extend.select(*args)
                np.testing.assert_array_equal(known, a)
                np.testing.assert_array_equal(solve, b)


def flat():
    y, x = np.indices((64, 105), dtype="f4")
    p = np.full((*x.shape, 3), -1, "f4")
    k = np.zeros_like(x, dtype=bool)
    k[8:48, 12:52] = True
    p[k] = np.stack([x * 3 + 5, y * 3 + 5, x * 0 + 49], -1)[k]
    return p, k


def test_bad_selections():
    p, k = flat()
    flags = k.astype("u1") * 255

    def check(q=p, mask=flags, at=(8, 52)):
        return extend.select(q, mask, at, "right", 40, 40)

    check()
    for point in ((8, 52), (7, 52), (48, 53), (15, 92)):
        bad = p.copy()
        bad[point] = [52, 22, 30]
        with pytest.raises(ValueError):
            check(bad, None)
        flag = flags.copy()
        flag[point] = 1
        with pytest.raises(ValueError):
            check(mask=flag)
    with pytest.raises(ValueError, match="fit within"):
        check(at=(8, 12))
    with pytest.raises(ValueError, match="fit within"):
        check(at=(26, 52))
    flags[12, 15] = 0
    with pytest.raises(ValueError, match="strip"):
        check()
    flags[12, 15] = 255
    p[12, 15, 2] += 50
    with pytest.raises(ValueError, match="jump"):
        check()


def test_from_preview_to_output(tmp_path):
    p, k = flat()
    sheet = tmp_path / "sheet.tifxyz"
    cli._write(sheet, p, {"scale": [0.3, 0.3]}, k.astype("u1") * 255)
    common = [
        "--sheet",
        str(sheet),
        "--at",
        "8",
        "52",
        "--size",
        "40",
        "--strip",
        "40",
        "--direction",
        "right",
    ]
    extend.main([*common, "--preview"])
    assert list(tmp_path.iterdir()) == [sheet]
    vol = tmp_path / "block.zarr"
    v = zarr.open_array(
        str(vol), mode="w", shape=(100, 170, 290), chunks=(50, 85, 145), dtype="u1"
    )
    v[48:51, :, :] = 150
    out = tmp_path / "new.tifxyz"
    command = [*common, "--volume", str(vol), "--out", str(out)]
    extend.main(command)
    xyz, _, mask = cli._sheet(out)
    target = np.zeros_like(k)
    target[8:48, 52:92] = True
    np.testing.assert_array_equal(xyz[~target], p[~target])
    assert (xyz[target] > 0).all()
    assert np.array_equal(mask, (k | target).astype("u1") * 255)
    np.testing.assert_array_equal(cli._sheet(sheet)[0], p)
    with pytest.raises(SystemExit):
        extend.main(command)


def test_follow_edge_retains_the_approved_prefix_and_rejects_islands():
    from benchmark.edge_shapes import PREFIX, masked

    rows, cols = np.indices((40, 80))
    k = cols < 40
    points = np.stack([100 + cols * 5, 100 + rows * 5, rows * 0 + 36], axis=-1).astype(
        "f4"
    )
    seed, known, target = masked(points, k, ~k, 40)
    assert target.sum() == 1550
    assert known.sum() == 1650
    np.testing.assert_array_equal(known[:, 40:].sum(axis=1), PREFIX)
    assert not list(extend.suggestions(seed, None, 40, 40))
    for i, side in enumerate(("right", "up", "left", "down")):
        p = np.rot90(seed, i)
        options = list(extend.suggestions(p, None, 40, 40, follow=True))
        assert len(options) == 1
        r, c, direction, count = options[0]
        assert direction == side and count == 1550
        a, t = extend.select(p, None, (r, c), side, 40, 40, follow=True)
        np.testing.assert_array_equal(a, np.rot90(known, i))
        np.testing.assert_array_equal(t, np.rot90(target, i))
    with pytest.raises(ValueError, match="must be blank"):
        extend.select(seed, None, (0, 40), "right", 40, 40)
    seed[10, 61] = points[10, 61]
    assert not list(extend.suggestions(seed, None, 40, 40, True))
    with pytest.raises(ValueError, match="island"):
        extend.select(seed, None, (0, 40), "right", 40, 40, follow=True)
    seed[10, 61] = [-1, -1, 7]
    with pytest.raises(ValueError, match="ambiguous"):
        extend.select(seed, None, (0, 40), "right", 40, 40, follow=True)


def test_list_needs_no_scan_and_respects_mask(tmp_path, capsys):
    p, k = flat()
    sheet = tmp_path / "sheet.tifxyz"
    cli._write(sheet, p, {"scale": [0.3, 0.3]}, k.astype("u1") * 255)
    args = ["--sheet", str(sheet), "--list", "--size", "40", "--strip", "40"]
    extend.main(args)
    assert "--at 8 52 --direction right" in capsys.readouterr().out
    assert list(tmp_path.iterdir()) == [sheet]
    with pytest.raises(SystemExit):
        extend.main([*args, "--out", str(tmp_path / "bad")])
    assert list(tmp_path.iterdir()) == [sheet]
    flag = k.astype("u1") * 255
    flag[20, 60] = 1
    assert not list(extend.suggestions(p, flag, 40, 40, True))
    assert not list(extend.suggestions(p, None, 80, 64, True))


def test_demo_checks_ct_before_tracing(tmp_path):
    import json

    from benchmark import edge_demo

    info = json.loads(edge_demo.WINDOWS.read_text())
    assert len(edge_demo.keys(info)) == 133
    with pytest.raises(OSError, match="incomplete"):
        edge_demo.prepare(info, tmp_path, False)
    with pytest.raises(ValueError):
        edge_demo.keys({**info, "volume": "different"})


def test_synthetic_edge_panel_keeps_same_denominators():
    from benchmark.edge_shapes import TABLE as shapes

    with shapes.open() as f:
        records = list(csv.DictReader(f))
    assert len(records) == 36
    for name in {r["case"] for r in records}:
        for panel, target in [("square", "1600"), ("ragged", "1550")]:
            sub = [x for x in records if x["case"] == name and x["panel"] == panel]
            assert len(sub) == 2 and {r["target"] for r in sub} == {target}
            assert sub[0]["known"] == sub[1]["known"]


def test_far_sites_and_pin_preview(tmp_path, capsys):
    for side, first in zip(
        extend.DIRECTIONS, [(48, 131), (48, 52), (87, 92), (8, 92)], strict=True
    ):
        sites = list(extend.far_sites((8, 52), side, 80))
        assert sites[0] == first and len(set(sites)) == 3
    p, k = flat()
    sheet = tmp_path / "input.tifxyz"
    cli._write(sheet, p, {"scale": [0.3, 0.3]}, k.astype("u1") * 255)
    args = [
        "--sheet",
        str(sheet),
        "--at",
        "8",
        "52",
        "--size",
        "40",
        "--strip",
        "40",
        "--direction",
        "right",
    ]
    extend.main([*args, "--preview"])
    assert "(28, 91)" in capsys.readouterr().out
    pins = tmp_path / "pin.csv"
    args.extend(["--pins", str(pins)])
    for bad in ("8,51,3,3,3", "28,91,3,3,3\n28,91,4,4,4", "28,91,nan,5,10"):
        pins.write_text("row,col,x,y,z\n" + bad + "\n")
        with pytest.raises(SystemExit):
            extend.main([*args, "--preview"])
    pins.write_text("row,col,x,y,z\n28,91,278,89,50\n")
    extend.main([*args, "--preview"])
    assert "CSV pin count 1" in capsys.readouterr().out
    volume = tmp_path / "vol"
    z = zarr.open_array(
        str(volume), mode="w", shape=(100, 170, 290), chunks=(50, 85, 145), dtype="u1"
    )
    z[48:51] = 150
    dest = tmp_path / "pinned.tifxyz"
    extend.main([*args, "--volume", str(volume), "--out", str(dest)])
    xyz, _, mask = cli._sheet(dest)
    np.testing.assert_array_equal(xyz[28, 91], [278, 89, 50])
    assert mask[28, 91] == 255
    np.testing.assert_array_equal(xyz[k], p[k])
    np.testing.assert_array_equal(cli._sheet(sheet)[0], p)


def test_pinned_seed_has_no_unapproved_input():
    from benchmark.edge_pins import panels, seed_for, sites

    _, _, p, _, k, s, q = next(panels())
    points = [p[pt] for pt in sites(s)]
    altered = q.copy()
    altered[~k] = np.nan
    a, known, solve = seed_for(altered, k, s, points, "three")
    assert known.sum() == k.sum() + 3 and solve.sum() == 6397
    assert not np.any(known & solve)
    np.testing.assert_array_equal(a[k], p[k])
    np.testing.assert_array_equal(a[~known], -1)
    for xy in sites(s):
        np.testing.assert_array_equal(a[xy], p[xy])
    noisy, _, _ = seed_for(q, k, s, points, "three_minus8")
    assert np.linalg.norm(noisy[sites(s)[0]] - points[0]) == pytest.approx(8, abs=0.001)
    keep = np.ones_like(k)
    keep[sites(s)[0]] = False
    np.testing.assert_array_equal(noisy[keep], a[keep])


def test_edge_example_and_frozen_pins(tmp_path):
    from benchmark.edge_check import export
    from benchmark.edge_pins import BUNDLE as pins
    from benchmark.edge_pins import panels, sites

    export(tmp_path / "example")
    for m in ("one", "three"):
        folder = tmp_path / "example"
        xyz, _, mask = cli._sheet(folder / (m + ".tifxyz"))
        raw, _, valid = cli._sheet(folder / "Input.tifxyz")
        np.testing.assert_array_equal(xyz[valid > 0], raw[valid > 0])
        assert np.count_nonzero(mask) == 9600
        with (folder / (m + ".csv")).open() as f:
            for row in csv.DictReader(f):
                np.testing.assert_array_equal(
                    xyz[int(row["row"]), int(row["col"])],
                    [float(row[key]) for key in "xyz"],
                )
    with np.load(pins) as data:
        for _, case, p, _, _, s, _ in panels():
            fit = p.copy()
            fit[s] = data[case["name"] + "_three_V1"]
            for point in sites(s):
                np.testing.assert_array_equal(fit[point], p[point])


@pytest.mark.parametrize("offset", ["minus8", "plus8", "minus1", "plus1"])
def test_only_center_normal_changes_center(offset):
    from benchmark.edge_pins import NOISE, panels, seed_for, sites
    from lamina.flow import axes

    _, _, p, _, k, s, q = next(panels())
    xy = sites(s)
    points = [p[pt] for pt in xy]
    normal = np.zeros_like(q, dtype=float)
    normal[k | s] = axes(q.astype(float), k | s)
    expected = (points[0] + NOISE[offset] * normal[xy[0]]).astype("f4")
    for mode, count in ((offset, 1), ("three_" + offset, 3)):
        seed, _, _ = seed_for(q, k, s, points[:count], mode)
        np.testing.assert_array_equal(seed[xy[0]], expected)
        for pt in xy[1:count]:
            np.testing.assert_array_equal(seed[pt], p[pt])


def test_off_center_extension_keeps_strip_in_first_fit(tmp_path, monkeypatch):
    from benchmark.edge_pins import panels, sites
    from lamina import flow

    _, _, p, _, k, s, _ = next(panels())
    sheet = tmp_path / "input.tifxyz"
    raw = np.where(k[..., None], p, -1.0)
    cli._write(sheet, raw, {"scale": [0.2, 0.2]}, k.astype("u1") * 255)
    volume = tmp_path / "vol"
    zarr.open_array(
        str(volume), mode="w", shape=(20000,) * 3, chunks=(128,) * 3, dtype="u1"
    )
    r, c = np.argwhere(s).min(0)
    pt = sites(s)[1]
    path = tmp_path / "pins.csv"
    path.write_text("row,col,x,y,z\n")
    calls = []

    def spy(name):
        def fit(seed, approved, solve, *args, **kwargs):
            calls.append((name, int(approved.sum()), int(solve.sum())))
            np.testing.assert_array_equal(seed[~approved], -1)
            seed[solve] = [1, 1, 1]
            return seed

        return fit

    monkeypatch.setattr(flow, "_walk", spy("walk"))
    monkeypatch.setattr(flow, "_fit", spy("joint"))
    args = [
        "--sheet",
        str(sheet),
        "--volume",
        str(volume),
        "--at",
        str(r),
        str(c),
        "--size",
        "80",
        "--strip",
        "40",
        "--direction",
        "right",
    ]
    extend.main([*args, "--out", str(tmp_path / "automatic")])
    extend.main([*args, "--pins", str(path), "--out", str(tmp_path / "empty")])
    path.write_text("row,col,x,y,z\n" + ",".join(map(str, (*pt, *p[pt]))) + "\n")
    extend.main([*args, "--pins", str(path), "--out", str(tmp_path / "pinned")])
    assert calls == [("walk", 3200, 6400), ("walk", 3200, 6400), ("joint", 3201, 6399)]
    out, _, _ = cli._sheet(tmp_path / "pinned")
    np.testing.assert_array_equal(out[~s], raw[~s])
    np.testing.assert_array_equal(out[pt], p[pt])


def test_outer_pin_replay_never_seeds_other_unknowns(tmp_path):
    from benchmark.edge_offset import request
    from benchmark.edge_offset_demo import examples, export

    export(tmp_path / "outer")
    for case, p, _, k, s, fits in examples():
        dest = tmp_path / "outer" / case["name"]
        original, _, flag = cli._sheet(dest / "Input.tifxyz")
        np.testing.assert_array_equal(flag > 0, k)
        np.testing.assert_array_equal(original[~k], -1)
        blind = fits["auto"].copy()
        blind[~k] = np.nan
        for mode in ("top", "bottom"):
            _, (a, known, solve) = request(case, p, k, s, blind, mode, "")
            assert (known & s).sum() == 1 and solve.sum() == 6399
            np.testing.assert_array_equal(a[known], p[known])
            np.testing.assert_array_equal(a[~known], -1)
            with (dest / (mode + ".csv")).open() as f:
                (pin,) = list(csv.DictReader(f))
            pt = int(pin["row"]), int(pin["col"])
            assert known[pt] and s[pt]
            for key in (mode, "direct_" + mode):
                xyz, _, mask = cli._sheet(dest / (key + ".tifxyz"))
                np.testing.assert_array_equal(xyz[~s], original[~s])
                np.testing.assert_array_equal(mask > 0, k | s)
                np.testing.assert_array_equal(xyz[pt], [float(pin[c]) for c in "xyz"])
            for noise in ("minus8", "minus1", "plus1", "plus8"):
                seeds = [
                    request(case, p, k, s, fits["auto"], key, noise)[1][0]
                    for key in (mode, "direct_" + mode)
                ]
                np.testing.assert_array_equal(*seeds)
                np.testing.assert_array_equal(seeds[0][~(known & s)], a[~(known & s)])
