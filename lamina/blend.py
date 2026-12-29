"""Fuse two registered CT proposals using bending measured on the same mesh."""

import numpy as np
from scipy.ndimage import binary_fill_holes

from lamina.flow import axes, init


def _bend(q, normals, mask, step):
    """Mean squared normal second difference per step on complete lines."""
    energy, count = 0.0, 0
    for axis in (0, 1):
        x, n, m = (a.swapaxes(axis, 0) for a in (q, normals, mask))
        valid = np.logical_and.reduce(
            [m[i : i + len(m) - 2 * step] for i in range(2 * step + 1)]
        )
        delta = x[2 * step :] + x[: -2 * step] - 2 * x[step:-step]
        bend = np.sum(delta[valid] * n[step:-step][valid], axis=-1) / step
        count += bend.size
        energy += bend @ bend
    if count < 16:
        raise ValueError("Use a wider approved collar and a larger enclosed gap")
    return max(1e-10, energy / count)


def blend(adaptive, papyrus, known, target):
    """Return a new XYZ mesh with all non-target Adaptive cells unchanged.

    Both proposals must share the same chart, voxel frame and approved rim.
    Use on local regions with a thick collar around an enclosed gap.
    """
    k, s = np.asarray(known, bool), np.asarray(target, bool)
    a, b = np.asarray(adaptive, float), np.asarray(papyrus, float)
    if (
        k.ndim != 2
        or k.shape != s.shape
        or a.shape != k.shape + (3,)
        or b.shape != a.shape
        or min(k.shape) < 13
        or not s.any()
        or (k & s).any()
        or not binary_fill_holes(k)[s].all()
        or not np.isfinite(a[k | s]).all()
        or not np.isfinite(b[k | s]).all()
        or not np.array_equal(a[k], b[k])
    ):
        raise ValueError("Expected two finite fills on the same fixed rim")
    domain = k | s
    plate = init(np.where(k[..., None], a, -1.0), k, s)

    def normal(q):
        n = np.zeros_like(q)
        n[domain] = axes(np.where(domain[..., None], q, -1.0), domain)
        return n

    rim, left, right = normal(plate), normal(a), normal(b)
    near = _bend(plate, rim, k, 3)
    far = _bend(plate, rim, k, 6)
    # Penalize roughness relative to the alternative at short distances
    # and relative to the collar over three chart intervals.
    ratio = (_bend(b, right, s, 1) / _bend(a, left, s, 1)) * (
        _bend(b, right, s, 3) / near
    )
    w = 1 / (1 + ratio)
    # Where the measured bending grows weakly with distance, allow a
    # minimum-bending prior to damp excursions shared by the two solvers.
    t = (1 - w) ** 2 * np.clip(1 - far / (3 * near), 0, 0.5)
    out = a.copy()
    out[s] = (1 - t) * ((1 - w) * a[s] + w * b[s]) + t * plate[s]
    return out
