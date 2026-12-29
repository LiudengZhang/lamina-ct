"""Check that the adaptive bending term respects information boundaries."""

import numpy as np

from lamina.alternative import rim_penalty, trace
from lamina.flow import trace as fixed


def toy():
    r, c = np.mgrid[:18, :18]
    p = np.stack((c * 4 + 4, r * 4 + 4, 56 + 0.05 * c + 1.5 * np.cos(r * 0.4)), -1)
    z = np.arange(120)[:, None, None]
    ct = np.broadcast_to((116 + 44 * np.cos(z * np.pi / 8)), (120, 86, 86)).astype("u1")
    hole = np.zeros((18, 18), bool)
    hole[5:13, 5:13] = True
    return p, ct, hole


def test_change_to_unapproved_vertices():
    p, ct, hole = toy()
    known = ~hole
    known[:2] = False
    q = trace(p, known, hole, ct)
    p[~known] = np.nan
    alt = trace(p, known, hole, ct)
    np.testing.assert_array_equal(q[hole], alt[hole])
    np.testing.assert_array_equal(alt[known], p[known])
    assert np.isnan(alt[:2]).all()
    assert np.isfinite(q[known | hole]).all()
    penalty = rim_penalty(q, known, hole, ct, np.zeros(3))
    assert 6 <= penalty <= 64


def test_open_gaps_defer_to_fixed_solver():
    p, ct, target = toy()
    target[:5, 5:13] = True
    known = ~target
    a = trace(p, known, target, ct)
    b = fixed(p, known, target, ct)
    np.testing.assert_array_equal(a, b)


def test_flat_ct_calibration():
    p, ct, target = toy()
    penalty = rim_penalty(p, ~target, target, np.zeros_like(ct), np.zeros(3))
    assert penalty == 6.0
