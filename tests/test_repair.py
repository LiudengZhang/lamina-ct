"""Selection, isolation and full-coordinate tests for the mask-free command."""

import json

import numpy as np
import pytest
import zarr

from lamina import alternative, cli, repair


def plane(n=68):
    r, c = np.mgrid[:n, :n]
    return np.stack([103 + 3 * c, 203 + 3 * r, r * 0 + 350], axis=-1).astype("f4")


def gap():
    q = plane()
    q[31:34, 29:32] = -1
    q[32:34, 31] = plane()[32:34, 31]
    return q


def choose(q, center=(31, 29), mask=None, redo=None):
    return repair.select(q, *repair.classify(q, mask), center, redo)


def test_irregular_selection_and_list(tmp_path, capsys):
    q = gap()
    q[3, 3] = -1
    k, s = choose(q)
    assert k.sum() == 33**2 - 7 and s.sum() == 7
    assert k[32, 31] and not s[3, 3] and not (k & s).any()
    src = tmp_path / "source"
    cli._write(src, q, {"scale": [1 / 3] * 2}, None)
    capsys.readouterr()
    repair.main(["--sheet", str(src), "--list"])
    text = capsys.readouterr().out
    assert "1 eligible gap" in text and "--at 31 29" in text
    assert "upper rim XYZ 190.00 293.00 350.00" in text
    repair.main(["--sheet", str(src), "--at", "33", "30", "--preview"])
    assert "7 vertices" in capsys.readouterr().out
    assert list(tmp_path.iterdir()) == [src]


def test_mask_disagreement_is_never_auto_approved():
    q = gap()
    mask = np.uint8(q[..., 2] > 0) * 255
    choose(q, mask=mask)
    mask[31, 29] = 255
    with pytest.raises(ValueError, match="missing vertex"):
        choose(q, mask=mask)
    mask[31, 29] = mask[30, 29] = 0
    with pytest.raises(ValueError, match="Incomplete rim"):
        choose(q, mask=mask)
    with pytest.raises(ValueError, match="missing vertex"):
        choose(q, center=(30, 29), mask=mask)
    with pytest.raises(ValueError, match="fully valid"):
        choose(plane(), mask=mask, redo=8)


@pytest.mark.parametrize("bad", [[-1, -1, -1], [3, 2, -1], [0, 0, 0], [3, 4, np.nan]])
def test_excluded_points_and_second_holes(bad):
    q = gap()
    q[34, 32] = bad
    with pytest.raises(ValueError, match="Incomplete rim"):
        choose(q)


def test_rim_seam_is_listed_as_skipped(capsys):
    q = gap()
    q[30, 31, 2] += 50
    with pytest.raises(repair.BrokenRim):
        choose(q)
    repair.list_gaps(q, *repair.classify(q, None))
    text = capsys.readouterr().out
    assert "Skipped" in text and "0 eligible" in text


def test_oversize_edge_and_wrong_seed():
    q = plane(200)
    q[20:150, 50] = -1
    q[3, 30] = -1
    for center in [(20, 50), (100, 50), (149, 50), (3, 30), (-1, 10), (5, 4)]:
        with pytest.raises(ValueError):
            choose(q, center)
    for size in (0, 81):
        with pytest.raises(ValueError, match="redo"):
            choose(q, (100, 100), redo=size)


def test_xyz_ambiguity_distance_and_scale():
    q = plane()
    center = q[32, 34].copy()
    valid = np.ones(q.shape[:2], bool)
    assert repair.nearest(q, valid, center + (0.1, -0.2, 0.7)) == (32, 34)
    with pytest.raises(ValueError, match="two local"):
        repair.nearest(q, valid, center + (0, 0, 7))
    with pytest.raises(ValueError, match="Ambiguous"):
        repair.nearest(q, valid, center + (0, 1.5, 0))
    q[4, 4] = center + (0, 0, 1)
    with pytest.raises(ValueError, match="nearby"):
        repair.nearest(q, valid, center)


def test_redo_even_square_hides_suspect_trace(tmp_path, monkeypatch, capsys):
    q = plane() * 4 + 1.5
    q[28:36, 30:38, 2] += 16
    src, out = tmp_path / "src", tmp_path / "result"
    panel = tmp_path / "panel.html"
    cli._write(src, q, {"scale": [1 / 12] * 2}, None)
    vol = tmp_path / "ct.zarr" / "2"
    zarr.open_array(
        str(vol), mode="w-", shape=(101, 216, 216), dtype="u1", fill_value=125
    )
    xyz = q[32, 34].tolist()
    cmd = ["--sheet", str(src), "--xyz", *map(str, xyz), "--redo", "8"]
    repair.main(cmd + ["--preview"])
    txt = capsys.readouterr().out
    assert "rows [28, 36)" in txt and "cols [30, 38)" in txt

    def trace(seed, k, s, volume, origin):
        assert s.sum() == 64 and k.sum() == 38**2 - 64
        assert (seed[~k] == -1).all()
        assert np.all(seed[k, 2] == 350)
        assert np.array_equal(origin, [100, 200, 300])
        from lamina.flow import init

        return init(seed, k, s)

    monkeypatch.setattr(alternative, "trace", trace)
    repair.main(
        cmd
        + [
            "--volume",
            str(vol),
            "--origin",
            "100",
            "200",
            "300",
            "--level",
            "2",
            "--out",
            str(out),
            "--review",
            str(panel),
        ]
    )
    data = json.JSONDecoder().raw_decode(panel.read_text().split("const data=", 1)[1])[
        0
    ]
    assert data["offset"] == [13, 15] and "prior" in data["xy"]
    assert np.array_equal(cli._sheet(src)[0], q)
    result = cli._sheet(out)[0]
    _, s = choose(q, (32, 34), redo=8)
    assert np.array_equal(result[~s], q[~s])
    np.testing.assert_allclose(result[s, 2], 1401.5, atol=0.001)


def test_real_solver_on_synthetic_hole(tmp_path):
    q = gap()
    q[4, 4] = -1
    mask = np.uint8(q[..., 2] > 0) * 255
    src, out, vol = (tmp_path / item for item in ["src", "out", "ct.zarr"])
    cli._write(src, q, {"scale": [1 / 3] * 2}, mask)
    zarr.open_array(
        str(vol), mode="w-", shape=(101, 216, 216), dtype="u1", fill_value=125
    )
    args = [
        "--sheet",
        str(src),
        "--at",
        "32",
        "30",
        "--origin",
        "100",
        "200",
        "300",
        "--out",
        str(out),
        "--volume",
        str(vol),
    ]
    repair.main(args)
    result, _, flags = cli._sheet(out)
    _, s = choose(q)
    assert (flags[s] == 255).all() and (result[s, 2] > 0).all()
    np.testing.assert_array_equal(result[~s], q[~s])
    np.testing.assert_array_equal(flags[~s], mask[~s])
    np.testing.assert_array_equal(cli._sheet(src)[0], q)
    with pytest.raises(SystemExit):
        repair.main(args)
    fast = tmp_path / "fast"
    args[args.index(str(out))] = str(fast)
    repair.main([*args, "--fast"])
    np.testing.assert_array_equal(cli._sheet(fast)[0], result)
    np.testing.assert_array_equal(cli._sheet(fast)[2], flags)
    half = tmp_path / "half"
    args[args.index(str(fast))] = str(half)
    repair.main([*args, "--fast", "--half-step"])
    np.testing.assert_array_equal(cli._sheet(half)[0][~s], q[~s])
    with pytest.raises(SystemExit):
        repair.main([*args, "--half-step", "--polish"])
