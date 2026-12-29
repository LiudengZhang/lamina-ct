"""Geometry gate invariants on a fixed collar and the optional tifxyz entry point."""

import numpy as np
import pytest
from PIL import Image

from lamina import cli, combine
from lamina.gate import gate


@pytest.fixture
def patch():
    r, c = np.mgrid[:54, :53]
    s = (r >= 17) & (r < 37) & (c >= 17) & (c < 36)
    k = (r > 0) & (c > 0) & ~s
    a = np.stack(
        (c * 5 + 100, r * 5 + 120, 200 + 0.2 * (-1.0) ** (r + c)), axis=-1
    ).astype("f4")
    p, b = a.copy(), a.copy()
    p[s, 2] += 1
    b[s, 2] += 3
    return a, p, b, k, s


def test_gate_conservative(patch):
    a, p, b, k, s = patch
    original = [q.copy() for q in (a, p, b)]
    q, w, u = gate(a, p, k, s, b)
    assert w == 0 and u == 0.5
    np.testing.assert_allclose(q[s, 2], a[s, 2] + 2)
    assert np.array_equal(q[~s], a[~s])
    for src, prev in zip((a, p, b), original, strict=True):
        assert np.array_equal(src, prev)
    single, _, u = gate(a, p, k, s)
    assert u == 0 and np.array_equal(single, p)
    p[~(k | s)] = np.nan
    assert np.array_equal(gate(a, p, k, s, b)[0], q)


@pytest.mark.parametrize("bad", ["rim", "nan", "open", "split"])
def test_gate_rejects(patch, bad):
    a, p, b, k, s = patch
    if bad == "rim":
        p[k, 0] += 1
    if bad == "nan":
        b[s, 2] = np.nan
    if bad == "open":
        k[:17, 25] = False
    if bad == "split":
        s[24, :] = False
    with pytest.raises(ValueError):
        gate(a, p, k, s, b)


def test_gate_round_trip(tmp_path, patch):
    a, p, b, k, s = patch
    flags = []
    for name, q in (("adaptive", a), ("polished", p), ("papyrus", b)):
        path = tmp_path / f"{name}.tifxyz"
        cli._write(path, q, {"scale": [0.25, 0.25]}, np.uint8(k | s) * 255)
        flags.extend(["--" + name, str(path)])
    for name, mask in (("known", k), ("solve", s)):
        path = tmp_path / f"{name}.png"
        Image.fromarray(np.uint8(mask) * 255).save(path)
        flags.extend(["--" + name, str(path)])
    dst = tmp_path / "new.tifxyz"
    combine.main([*flags, "--out", str(dst)])
    q, _, mask = cli._sheet(dst)
    assert np.array_equal(q, gate(a, p, k, s, b)[0].astype("f4"))
    assert np.array_equal(mask, np.uint8(k | s) * 255)
    with pytest.raises(SystemExit):
        combine.main([*flags, "--out", str(dst)])


def test_nonzero_plate_preserves_translation(patch):
    a, p, _b, k, s = patch
    r, _c = np.indices(k.shape)
    a[..., 2] = 200 + (1 + np.cos(r * 0.65)) * 0.9
    a[s, 2] = 201
    p = a.copy()
    p[s, 2] += 3
    q, w, _ = gate(a, p, k, s)
    assert 0 < w <= 0.6
    assert np.max(np.abs(q[s, 2] - p[s, 2])) > 0.01
    move = np.array([200, 10, 20], dtype=float)
    moved = gate(a + move, p + move, k, s)[0]
    np.testing.assert_allclose(moved, q + move, atol=0.0001)
