"""Damp the residual CT update to limit overshoot in a local hole."""

import numpy as np


def midpoint(adaptive, polished):
    """Midpoint of two exported level-zero or selected-level coordinate arrays."""
    a, b = (np.asarray(q, dtype=np.float32) for q in (adaptive, polished))
    if a.shape != b.shape or a.ndim < 2 or a.shape[-1] != 3:
        raise ValueError("Expected matching XYZ arrays")
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise ValueError("Expected finite XYZ positions")
    return (0.5 * (a.astype(np.float64) + b)).astype(np.float32)
