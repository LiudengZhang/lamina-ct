"""Locate sustained local expansion on a proposed 160-square span."""

import numpy as np
from scipy.ndimage import uniform_filter


def peak(points):
    """Return peak area ratio and square-relative row and column."""
    xyz = np.asarray(points, dtype=float).reshape(160, 160, 3)
    dy, dx = np.gradient(xyz, axis=(0, 1))
    area = np.linalg.norm(np.cross(dx, dy), axis=-1)
    typical = np.median(area)
    if not np.isfinite(area).all() or typical <= 0:
        raise ValueError("Invalid span area")
    ratios = uniform_filter(area / typical, size=11, mode="reflect")
    r, c = np.unravel_index(ratios.argmax(), ratios.shape)
    return float(ratios[r, c]), int(r), int(c)


def warning(points, at):
    ratio, r, c = peak(points)
    if ratio >= 1.5:
        return (
            f"Inspect span in CT near row {at[0] + r}, column {at[1] + c}. "
            f"Local surface area is {ratio:.2f} times the median. "
            "Check for a fold or layer jump before using the copy."
        )
    return None
