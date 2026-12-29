"""Tests for differential CT registration with closed support."""

import numpy as np
import pytest
from lamina.polish import refine, trace


def patch():
    r, c = np.mgrid[:21, :24]
    target = (r >= 5) & (r <= 14) & (c >= 6) & (c <= 17)
    q = np.stack((5 + 4 * c, 6 + 4 * r, 50 + 0.06 * r), axis=2).astype(float)
    z, y, x = np.ogrid[:102, :96, :108]
    phase = z - 50 - 0.015 * (y - 6) + x * 0
    ct = np.uint8(105 + 40 * np.cos(2 * np.pi * phase / 13))
    return q, target, ct


def test_polish_preserves_rim_and_converges_towards_signal():
    true, s, ct = patch()
    q = true.copy()
    q[s, 2] += 1.5
    before = q.copy()
    result = refine(q, ~s, s, ct)
    np.testing.assert_array_equal(q, before)
    np.testing.assert_array_equal(result[~s], true[~s])
    assert np.abs(result[s, 2] - true[s, 2]).mean() < 1.5


def test_polish_uses_global_xyz_and_skips_open_edge():
    q, s, ct = patch()
    q[s, 2] += 1.5
    offset = np.array([104, 512, 880])
    np.testing.assert_allclose(
        refine(q + offset, ~s, s, ct, offset) - offset,
        refine(q, ~s, s, ct),
        atol=1e-4,
    )
    s[:6, 11] = True
    np.testing.assert_array_equal(refine(q, ~s, s, ct), q)


def test_polish_validation():
    q, s, ct = patch()
    with pytest.raises(ValueError):
        refine(q, s, s, ct)
    q[s, 2] = np.nan
    with pytest.raises(ValueError):
        refine(q, ~s, s, ct)


def test_trace_never_reads_hidden_coordinates():
    q, s, ct = patch()
    first = trace(q, ~s, s, ct)
    q[s] = np.nan
    second = trace(q, ~s, s, ct)
    np.testing.assert_array_equal(first, second)
    np.testing.assert_array_equal(second[~s], q[~s])
    assert np.isfinite(second).all()
