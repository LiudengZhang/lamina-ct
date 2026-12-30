import numpy as np
import pytest
from PIL import Image

from lamina import extend, sections


def scene(side):
    _, x = np.indices((80, 128))
    k = (x < 40) | (x >= 120)
    s = ~k
    rays = np.broadcast_to(x[..., None], (80, 128, 37)).copy()

    def orient(a):
        if side in ("left", "up"):
            a = a[:, ::-1]
        return a.swapaxes(0, 1) if side in ("up", "down") else a

    return orient(rays).reshape(-1, 37), orient(k), orient(s)


@pytest.mark.parametrize("side", extend.DIRECTIONS)
def test_read_near_to_far(side, tmp_path, capsys):
    raw, k, s = scene(side)
    samples = sections.lines(raw, k, s, side)
    assert samples.shape == (80, 96, 37)
    np.testing.assert_array_equal(
        samples[:, :, 0], np.broadcast_to(np.arange(32, 128), (80, 96))
    )
    phase = np.arange(128)[None, :, None] * 0.18
    t = np.arange(-18, 19)[None, None, :]
    wave = np.broadcast_to(
        100 + 50 * np.cos((t - phase) * 2 * np.pi / 12), (80, 128, 37)
    )
    if side in ("left", "up"):
        wave = wave[:, ::-1]
    if side in ("up", "down"):
        wave = wave.swapaxes(0, 1)
    raw = wave.reshape(-1, 37)
    png = tmp_path / "join.png"
    sections.inspect(raw, k, s, side, (51, 103), png)
    log = capsys.readouterr().out
    assert "Median phase drift" in log
    assert ("row 51" if side in ("left", "right") else "column 103") in log
    with Image.open(png) as im:
        assert im.format == "PNG" and im.size == (1080, 842)
        im.verify()
    with pytest.raises(FileExistsError):
        sections.inspect(raw, k, s, side, (51, 103), png)


def test_constant_profiles_and_incomplete_selection():
    raw, k, s = scene("right")
    raw[:] = 100
    v = sections.phase_paths(sections.lines(raw, k, s, "right"))
    assert v.shape == (80, 81)
    assert sections.drift(v.sum(1))[0] == pytest.approx(0)
    assert sections.drift(np.full(80, -8.0))[0] == pytest.approx(8.0)
    s[0, 43] = False
    with pytest.raises(ValueError, match="complete"):
        sections.lines(raw, k, s, "right")


def test_reject_invalid_destination_before_loading(tmp_path, capsys):
    path = tmp_path / "scan"
    path.mkdir()
    old = tmp_path / "keep.png"
    old.write_bytes(b"keep")
    base = [
        "--sheet",
        "a",
        "--size",
        "80",
        "--strip",
        "40",
        "--direction",
        "right",
        "--at",
        "8",
        "48",
        "--out",
        str(tmp_path / "dest"),
        "--volume",
        str(path),
        "--bridge",
    ]
    for dest in (old, path / "test.png", tmp_path / "dest", tmp_path / "a.jpg"):
        with pytest.raises(SystemExit):
            extend.main([*base, "--sections", str(dest)])
        assert "new PNG" in capsys.readouterr().err
    for arg in (["--follow-edge"], ["--pins", "file.csv"]):
        with pytest.raises(SystemExit):
            extend.main([*base, "--sections", str(tmp_path / "a.png"), *arg])
        assert "without pins" in capsys.readouterr().err
    assert old.read_bytes() == b"keep"
    assert not list(path.iterdir())


@pytest.mark.parametrize("direction", extend.DIRECTIONS)
def test_only_common_shift_and_only_on_target(direction):
    _, k, s = scene(direction)
    r, c = np.indices(k.shape)
    p = np.stack((c * 5, r * 5, np.full_like(c, 60)), axis=-1).astype(float)
    edges = np.ones((80, 81))
    # Constant positive drift from near to far implies opposite corrections.
    np.testing.assert_array_equal(sections.balance(p, k, s, edges, direction), p)
    edges[:, 41:] = -1
    q = sections.balance(p, k, s, edges, direction)
    np.testing.assert_array_equal(q[k], p[k])
    np.testing.assert_array_equal(q[..., :2], p[..., :2])
    dz = extend.outward(p[..., 2] - q[..., 2], direction)[:, 40:120]
    assert dz.max() == pytest.approx(5)
    assert 0 < dz[0, 0] < 1 and 0 < dz[-1, -1] < 1
    np.testing.assert_array_equal(p[..., 2], 60)


def test_unsupported_correction_is_rejected(capsys):
    with pytest.raises(SystemExit):
        extend.main(
            [
                "--sheet",
                "a",
                "--size",
                "40",
                "--strip",
                "40",
                "--direction",
                "right",
                "--at",
                "8",
                "48",
                "--out",
                "b",
                "--volume",
                "c",
                "--bridge",
                "--balance-bridge",
            ]
        )
    assert "80-cell" in capsys.readouterr().err


def test_replay_all_eight_registered_bridges():
    from benchmark.bridge_drift import NEW, ROOT, panels, score

    with (
        np.load(ROOT / "examples/bridge_next.npz") as data,
        np.load(ROOT / "examples/bridge_phase.npz") as phase,
    ):
        counts = []
        for group, case, p, n, k, s, args in panels(data):
            if group != "next":
                continue
            seed, known, target = args
            assert (seed[target] == -1).all()
            prefix = case["name"] + "_0_"
            seed[target] = data[prefix + "V1"]
            balanced = sections.balance(
                seed, known, target, phase[prefix + "g"], "right"
            )
            np.testing.assert_array_equal(balanced[~target], seed[~target])
            old = score(p, n, k, s, case, seed[target])[0]
            new = score(p, n, k, s, case, balanced[target])[0]
            counts.append(
                [old.sum(), new.sum(), (old & ~new).sum(), (~old & new).sum()]
            )
        assert len(counts) == len(NEW) == 8
        np.testing.assert_array_equal(np.sum(counts, axis=0), [2400, 1844, 600, 44])
