"""Compare the cheaper schedule against the frozen CPU solvers."""

import numpy as np
import pytest

from lamina import alternative, fast, flow
from lamina.window import Window


def patch():
    r, c = np.mgrid[:35, :39]
    s = (r >= 12) & (r < 24) & (c >= 13) & (c < 23)
    s[19:, 18:] = False
    k = ~s & (r > 0) & (c < 38)
    origin = np.array([2471, 713, 1392])
    q = np.stack((5 + 3.5 * c, 3 + 3.5 * r, 53 + 3 * np.sin(c / 5)), axis=2)
    q = (q + origin).astype("f4")
    q[~k] = np.nan
    ct = np.random.default_rng(771).integers(0, 255, (109, 128, 144), dtype="u1")
    return q, k, s, ct, origin


@pytest.mark.parametrize("adaptive", [False, True])
@pytest.mark.parametrize("window", [False, True])
def test_same_coordinates(adaptive, window):
    q, k, s, ct, origin = patch()
    ref = alternative if adaptive else flow
    volume = Window(ct) if window else ct
    expected = ref.trace(q, k, s, volume, origin)
    original = q.copy()
    actual = fast.trace(q, k, s, volume, origin, adaptive=adaptive)
    np.testing.assert_array_equal(q, original)
    np.testing.assert_array_equal(actual[~s], original[~s])
    np.testing.assert_allclose(actual[s], expected[s], rtol=0, atol=1e-9)
    np.testing.assert_array_equal(actual[s].astype("f4"), expected[s].astype("f4"))
    q[s] = 10_000
    repeated = fast.trace(q, k, s, volume, origin, adaptive=adaptive)
    np.testing.assert_array_equal(repeated, actual)


def test_work_reduction(monkeypatch):
    q, k, s, ct, origin = patch()
    counts = []
    original = flow.sample

    def counting(*args):
        rays = original(*args)
        counts.append(rays.size)
        return rays

    monkeypatch.setattr(flow, "sample", counting)
    monkeypatch.setattr(fast, "sample", counting)
    flow.trace(q, k, s, ct, origin)
    total = sum(counts)
    counts.clear()
    fast.trace(q, k, s, ct, origin)
    assert 0 < sum(counts) < total / 2


def test_only_closed_holes():
    q, k, s, ct, origin = patch()
    k[:12, 14] = False
    with pytest.raises(ValueError, match="closed hole"):
        fast.trace(q, k, s, ct, origin)
