"""Opposing-mark correction on a curved proposal with a flat approved rim."""

import numpy as np
import pytest

from lamina import opposed
from lamina.guidance import plan


@pytest.fixture
def patch():
    r, c = np.mgrid[:26, :28]
    target = (r >= 5) & (r < 21) & (c >= 5) & (c < 23)
    known = (r > 0) & (c > 0) & ~target
    mesh = np.stack([100 + 4 * c, 100 + 4 * r, 90 + 0.0 * r], -1)
    mesh[target, 2] += 3 * np.cos(r[target] / 3) + np.sin(c[target] / 2)
    mesh[~(known | target)] = -1
    return plan(mesh, known, target), mesh, known, target


@pytest.mark.parametrize("v", [[], [0], [2, 5, 0], [-16, -1, 0]])
def test_no_opposition_exact_fallback(patch, v):
    model, q, k, s = patch
    ids = list(range(len(v)))
    expected = model.apply(q, ids, v)
    np.testing.assert_array_equal(opposed.apply(model, q, k, s, ids, v), expected)


def test_opposed_pins_and_frozen_region(patch):
    model, q, k, s = patch
    original = q.copy()
    ids = np.array([4, 1, 3])
    v = np.array([-8.5, 12.0, 0.0])
    u = opposed.rim_offsets(model, q, k, s)
    assert np.all(u[~s] == 0)
    pin = tuple(model.sites[ids].T)
    actual = opposed.apply(model, q, k, s, ids, v)
    np.testing.assert_array_equal(original, q)
    np.testing.assert_array_equal(actual[~s], q[~s])
    np.testing.assert_allclose(actual[pin], q[pin] + v[:, None] * model.normal[pin])
    reverse = opposed.apply(model, q, k, s, ids[::-1], v[::-1])
    np.testing.assert_allclose(reverse, actual, atol=1e-10)
    assert np.max(abs(actual - model.apply(q, ids, v))) > 0.01


def test_half_weight_locality_and_clipped_residual(patch):
    model, _q, _k, s = patch
    ids, v = [1, 3], [4, -12]
    u = np.zeros(s.shape)
    u[s] = 50.0
    pins = model.sites[ids]
    u[tuple(pins.T)] = 0
    field = opposed.response(model, ids, v, u)
    rc = np.argwhere(s)
    d2 = ((rc[:, None] - pins) ** 2).sum(axis=2).min(axis=1)
    expected = model.response(ids, v)[s] * (0.5 + 0.5 * np.exp(-d2 / 72))
    expected += np.where(d2 == 0, 0, 4)
    np.testing.assert_allclose(field[s], expected)
    assert np.all(field[~s] == 0)


def test_malformed_grid_and_offsets(patch):
    model, q, k, s = patch
    u = opposed.rim_offsets(model, q, k, s)
    for bad in (u[:, :1], u[..., None], u + ~s, u * np.nan, 0.0):
        with pytest.raises(ValueError, match="offsets"):
            opposed.response(model, [0, 1], [1, -1], bad)
    for mesh, known, target in [
        (q[:, :1], k, s),
        (q, k, s[:, :1]),
        (q, k | s, s),
        (q, k, np.zeros_like(s)),
        (q * np.nan, k, s),
    ]:
        with pytest.raises(ValueError):
            opposed.rim_offsets(model, mesh, known, target)


@pytest.mark.parametrize(
    "ids,v",
    [
        ([0, 0], [1, -1]),
        ([0, 1], [1]),
        ([0.5], [1]),
        ([-1], [-1]),
        ([5], [0]),
        ([1], [np.inf]),
        ([2], [16.5]),
    ],
)
def test_invalid_marks(patch, ids, v):
    model, q, k, s = patch
    with pytest.raises(ValueError):
        opposed.apply(model, q, k, s, ids, v)
