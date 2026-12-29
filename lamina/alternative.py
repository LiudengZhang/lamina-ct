"""Estimate a curvature penalty from approved CT profiles on a closed rim."""

import numpy as np
from scipy.ndimage import binary_fill_holes

from lamina.flow import _fit, axes, differences, phase_shift, sample
from lamina.flow import trace as standard_trace

PERIODS = (13, 17, 23)


def rim_penalty(start, known, target, ct, offset):
    """Estimate relative phase noise and normal curvature with approved stencils.

    At an approved edge the desired correction is zero. The residual phase
    shifts measure how strongly following local CT phase would move a verified
    surface. On a smooth rim the same shifts count as weaker evidence of a
    bend. The multiplier and bounds are empirical, with the original fixed
    regularizer as the lower bound. There is no dependency on volume ID.
    """
    domain = known | target
    unknown = target[domain]
    normal = axes(start, domain)
    xyz = start[domain]
    d, h = differences(domain)
    d = d[d[:, unknown].getnnz(axis=1) == 0]
    h = h[h[:, unknown].getnnz(axis=1) == 0]
    if d.shape[0] < 32 or h.shape[0] < 32:
        return 6.0

    # The gradients and bending stencil use _fit's sign and scale conventions.
    i, j = d.indices.reshape(-1, 2).T
    profiles = sample(ct, offset, xyz, normal, np.arange(-42, 43))
    shift, weight = phase_shift(profiles, i, j, radius=17, period=PERIODS)
    curvature = np.sum((h @ xyz) * (abs(h) @ normal), axis=1) / 4
    variance = np.mean(curvature**2)
    noise = np.mean(weight * shift**2)
    return float(np.clip(0.42 * noise / max(variance, 1e-8), 6, 64))


def trace(P, K, S, ct, offset=(0, 0, 0)):
    """Adapt curvature regularization for enclosed holes. Open edges use v1."""
    known = np.asarray(K, dtype=bool)
    target = np.asarray(S, dtype=bool)
    seed = np.asarray(P, dtype=float)
    offset = np.asarray(offset)
    start = standard_trace(seed, known, target, ct, offset, use_phase=False)
    if not binary_fill_holes(known)[target].all():
        return standard_trace(seed, known, target, ct, offset)
    d = differences(known)[0]
    if not d.shape[0]:
        return standard_trace(seed, known, target, ct, offset)
    pitch = float(np.median(np.linalg.norm(d @ seed[known], axis=1)))
    if not 2.5 <= pitch <= 8:
        raise ValueError("Expected a fine local mesh (approximately 5 voxels per cell)")
    start[~(known | target)] = -1.0
    reg = rim_penalty(start, known, target, ct, offset)
    out = _fit(seed, known, target, ct, offset, reg, PERIODS, pitch, start=start)
    out[~target] = seed[~target]
    if not np.isfinite(out[target]).all():
        raise ValueError("Unstable solve. Provide a wider strip of approved cells.")
    return out
