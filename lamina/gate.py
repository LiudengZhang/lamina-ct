"""Conservatively damp drift in a polished patch using the fixed collar."""

import numpy as np
from scipy.ndimage import binary_fill_holes, label

from lamina.blend import _bend
from lamina.flow import axes, init


def _weights(a, k, s, plate):
    domain = k | s

    def normal(q):
        n = np.zeros_like(q)
        n[domain] = axes(np.where(domain[..., None], q, -1.0), domain)
        return n

    n = normal(plate)
    coarse, medium, short = [_bend(plate, n, k, d) ** 0.5 for d in (6, 3, 1)]
    interior = _bend(a, normal(a), s, 1) ** 0.5
    # Low growth in long-interval bending is consistent with limited broad curvature.
    drift = np.clip(4 * (np.sqrt(2) - coarse / medium), 0, 0.6)
    # If most energy already appears at a single step, downweight that inference.
    noise = np.clip(4 * (short / medium - 0.5), 0, 1)
    # Resist pulling an already rough CT fit toward the minimum-bending prior.
    smooth = np.clip(4 * (0.75 - interior / short), 0, 1)
    return float(drift * (1 - noise) * smooth), float(
        0.5 * np.clip(4 * (short / medium - 0.6), 0, 1)
    )


def gate(adaptive, polished, known, target, papyrus=None):
    """Return (proposal, plate weight, optional alternative weight before plate).

    Use Adaptive and its Polish result from one enclosed patch. All input
    surfaces must be registered to the same chart and share an identical rim.
    The first input supplies all non-target coordinates.
    """
    a, p = np.asarray(adaptive, float), np.asarray(polished, float)
    b = None if papyrus is None else np.asarray(papyrus, float)
    k, s = np.asarray(known, bool), np.asarray(target, bool)
    if (
        k.ndim != 2
        or s.shape != k.shape
        or min(k.shape) < 13
        or max(k.shape) > 260
        or not s.any()
        or s.sum() > 6400
        or (k & s).any()
        or label(s)[1] != 1
        or label(k | s)[1] != 1
        or not binary_fill_holes(k)[s].all()
    ):
        raise ValueError("Expected one enclosed target with a wide fixed collar")
    for q in [a, p] if b is None else [a, p, b]:
        if (
            q.shape != k.shape + (3,)
            or not np.isfinite(q[k | s]).all()
            or not np.array_equal(q[k], a[k])
        ):
            raise ValueError("Expected finite registered surfaces with identical rims")
    plate = init(np.where(k[..., None], a, -1.0), k, s)
    w, u = _weights(a, k, s, plate)
    out = a.copy()
    out[s] = p[s]
    if b is not None:
        out[s] += u * (b[s] - out[s])
    else:
        u = 0.0
    out[s] += w * (plate[s] - out[s])
    if not np.isfinite(out[s]).all():
        raise ValueError("Nonfinite gated proposal")
    return out, w, u
