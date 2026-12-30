"""Bridge two explicitly approved strips on one mesh."""

import numpy as np
import pytest

from lamina import cli, extend


def chart():
    y, x = np.indices((56, 104), dtype="f4")
    p = np.stack([x * 4 + 20, y * 4 + 20, x * 0 + 40], axis=-1)
    k = np.zeros_like(x, dtype=bool)
    k[8:48, 8:48] = k[8:48, 88:96] = True
    s = np.zeros_like(k)
    s[8:48, 48:88] = True
    return np.where(k[..., None], p, -1), k, s


@pytest.mark.parametrize("side", extend.DIRECTIONS)
@pytest.mark.parametrize("follow", [True, False])
def test_bridge_all_orientations(side, follow):
    p, k, s = chart()
    if follow:
        p[10, 48] = p[10, 47] + [4, 0, 0]
        k[10, 48] = True
        s[10, 48] = False
    turns = ("right", "up", "left", "down").index(side)
    p, k, s = [np.rot90(a, turns) for a in (p, k, s)]
    at = tuple(np.argwhere(s).min(0))
    mask = k.astype("u1") * 255
    with pytest.raises(ValueError, match="unapproved neighbor"):
        extend.select(p, mask, at, side, 40, 40, follow=follow)
    assert [(*at, side, int(s.sum()))] == list(
        extend.suggestions(p, mask, 40, 40, follow, bridge=True)
    )
    known, solve = extend.select(p, mask, at, side, 40, 40, follow=follow, bridge=True)
    np.testing.assert_array_equal(known, k)
    np.testing.assert_array_equal(solve, s)


def test_bridge_fails_closed(tmp_path, capsys):
    p, k, _ = chart()
    sheet = tmp_path / "input.tifxyz"
    cli._write(sheet, p, {"scale": [0.25, 0.25]}, k.astype("u1") * 255)
    args = ["--sheet", str(sheet), "--bridge", "--size", "40", "--strip", "40"]
    extend.main([*args, "--list"])
    assert (
        "--at 8 48 --direction right --size 40 --strip 40 --bridge"
        in capsys.readouterr().out
    )
    extend.main([*args, "--at", "8", "48", "--direction", "right", "--preview"])
    msg = capsys.readouterr().out
    assert "cols [88, 96)" in msg and "far-edge checks" not in msg
    assert list(tmp_path.iterdir()) == [sheet]

    def check(q, mask=None):
        return extend.select(q, mask, (8, 48), "right", 40, 40, bridge=True)

    with pytest.raises(ValueError, match="eight complete"):
        check(p[:, :95])
    flag = k.astype("u1") * 255
    flag[12, 95] = 1
    with pytest.raises(ValueError, match="eight complete"):
        check(p, flag)
    assert not list(extend.suggestions(p, flag, 40, 40, bridge=True))
    bad = p.copy()
    bad[12, 91] = bad[12, 90]
    with pytest.raises(ValueError, match="duplicate"):
        check(bad)
    bad = p.copy()
    bad[7, 55] = [4, 5, 6]
    with pytest.raises(ValueError, match="unapproved"):
        check(bad)
    bad = p.copy()
    bad[8:48, 88:96, 0] += 1000
    with pytest.raises(ValueError, match="too far"):
        check(bad)


def test_registered_windows_and_frozen_outputs():
    from benchmark.edge_span import panels
    from lamina.bends import cells

    names = []
    for group, case, p, _, k, s, q, _, bundle, seed, known, target in panels():
        names.append(case["name"])
        np.testing.assert_array_equal(seed[~known], -1)
        np.testing.assert_array_equal(seed[8:88, 8:48].reshape(-1, 3), q[k])
        assert known.sum() == 3840 and target.sum() == s.sum() == 6400
        assert not (known & target).any()
        assert list(extend.suggestions(seed, None, 80, 40, bridge=True)) == [
            (8, 48, "right", 6400)
        ]
        assert not list(extend.suggestions(seed, None, 80, 40))
        if group == "test":
            proposal = seed.copy()
            proposal[target] = bundle[case["name"] + "_opp8_V1"]
            assert not len(cells(proposal, known | target, target))
    assert len(set(names)) == len(names) == 20


def test_bridge_warning_in_full_grid_coordinates(capsys):
    from lamina.support import warn_bridge

    p, k, s = chart()
    y, x = np.where(s)
    p[s] = np.stack([x * 4 + 20, y * 4 + 20, x * 0 + 40], axis=-1)
    raw = p.copy()
    scan = np.zeros((84, 268, 450), dtype="u1")
    scan[40] = 160
    warn_bridge(p, k, s, scan, (0, 0, 0), (50, 100))
    assert not capsys.readouterr().out
    scan[:, :, 212:216] = 0
    warn_bridge(p, k, s, scan, (0, 0, 0), (50, 100))
    msg = capsys.readouterr().out
    assert "40/1600 all-zero" in msg and "row 58, column 148" in msg
    np.testing.assert_array_equal(raw, p)
