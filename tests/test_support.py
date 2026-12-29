"""Regression checks for the contiguous low-signal prompt."""

import json

import numpy as np
import pytest

from lamina.support import from_profiles, support


def scene():
    s = np.zeros((14, 16), dtype=bool)
    s[2:-2, 2:-2] = True
    profiles = np.full(s.shape + (37,), 20.0)
    profiles[..., 18] = 100
    return ~s, s, profiles


def test_connected_not_scattered():
    k, s, y = scene()
    y[2:7, 2:7, 18] = 30
    result = from_profiles(y[k | s], k, s)
    assert result["flagged"] and result["reason"] == "weak"
    assert result["largest"] == 25 and result["threshold"] == 40
    assert result["focus"] == [4, 4]
    assert result["largest_component"] == [
        r * s.shape[1] + c for r in range(2, 7) for c in range(2, 7)
    ]
    assert json.loads(json.dumps(result)) == result
    y[2, 2, 20] = 40
    assert not from_profiles(y[k | s], k, s)["flagged"]
    y[..., 18] = 100
    y[2:12:2, 2:12:2, 18] = 30
    assert from_profiles(y[k | s], k, s)["largest"] == 1


def test_fraction_and_irregular_masks():
    s = np.zeros((25, 21), dtype=bool)
    s[2:22, 2:17] = True
    k = ~s
    k[0] = False
    y = np.full(s.shape + (37,), 10.0)
    y[..., 18] = 80
    y[3:8, 3:8, 18] = 15
    assert not from_profiles(y[k | s], k, s)["flagged"]
    y[3:8, 8, 18] = 15
    assert from_profiles(y[k | s], k, s)["largest"] == 30
    assert from_profiles(y[k | s], k, s)["flagged"]


def test_missing_flat_and_invalid():
    k, s, y = scene()
    y[4, 5] = 0
    assert from_profiles(y[k | s], k, s)["reason"] == "missing"
    y[:] = 12
    assert from_profiles(y[k | s], k, s)["reason"] == "flat"
    with pytest.raises(ValueError):
        from_profiles(y[k | s][:, :-1], k, s)
    with pytest.raises(ValueError):
        from_profiles(y[k | s], k, k)
    y[0, 1, 18] = np.nan
    with pytest.raises(ValueError):
        from_profiles(y[k | s], k, s)


def test_normal_sampling_and_origin():
    k, s, _ = scene()
    r, c = np.indices(s.shape)
    q = np.stack((c + 100, r + 200, np.full_like(r, 320)), axis=-1).astype(float)
    old = q.copy()
    ct = np.full((41, 14, 16), 20, dtype="u1")
    ct[20] = 100
    ct[20, 2:7, 2:7] = 30
    result = support(q, k, s, ct, (100, 200, 300))
    assert result["largest"] == 25
    np.testing.assert_array_equal(q, old)
