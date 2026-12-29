"""Suggest a read-only section at peak disagreement with the rim-only fit."""

import numpy as np
from scipy.ndimage import gaussian_filter


def focus(offsets, target):
    """Peak smoothed absolute normal difference, in selected-level CT voxels.

    Smooth over the chart with a two-cell Gaussian, assigning zero difference
    to the fixed rim. Ties go to the first row-major vertex. No error labels,
    thresholds, or automatic changes to the proposal.
    """
    values = np.asarray(offsets, dtype=float)
    active = np.asarray(target, dtype=bool)
    if (
        values.ndim != 2
        or values.shape != active.shape
        or not active.any()
        or not np.isfinite(values[active]).all()
    ):
        raise ValueError("Expected finite offsets and an editable target")
    score = gaussian_filter(
        np.where(active, abs(values), 0.0), sigma=2.0, mode="constant"
    )
    peak = np.argmax(np.where(active, score, -np.inf))
    r, c = map(int, np.unravel_index(peak, active.shape))
    if score[r, c] == 0:
        return None
    return (r, c), float(score[r, c])
