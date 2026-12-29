"""One differential CT registration step for closed papyrus gaps."""

import numpy as np
from lamina.alternative import trace as adaptive
from scipy.ndimage import binary_fill_holes, gaussian_filter
from scipy.sparse.linalg import spsolve

from lamina.flow import axes, differences, sample


def _displacement(xyz, normals, rays, domain, moving):
    """Estimate relative normal shifts and integrate them against the fixed rim."""
    grad, bend = differences(domain)
    free = moving[domain]
    i, j = grad.indices.reshape(-1, 2).T
    # Difference of Gaussians suppresses voxel noise and slow density changes.
    stack = np.zeros(domain.shape + (rays.shape[1],), dtype="f4")
    stack[domain] = rays
    band = gaussian_filter(stack, (0.4, 0.4, 0.9)) - gaussian_filter(
        stack, (0.4, 0.4, 5)
    )
    band = band[domain]
    # Symmetric, one-dimensional optical flow. A weakly textured pair provides
    # little information, so shrink its estimate toward zero.
    depth_gradient = np.gradient(0.5 * (band[i] + band[j]), axis=-1)
    z = np.arange(rays.shape[1]) - rays.shape[1] // 2
    weights = np.exp(-0.5 * (z / 16) ** 2).astype("f4")
    energy = (depth_gradient**2) @ weights
    cross = (depth_gradient * (band[i] - band[j])) @ weights
    step = cross / (energy + 0.2 * np.median(energy) + 1e-4)

    # A bending penalty stabilizes the integration of relative measurements.
    g, b = grad[:, free], bend[:, free]
    curvature = ((bend @ xyz) * (abs(bend) @ normals)).sum(axis=1) / 4
    # Trust optical flow when the approved profiles form a coherent average
    # near the expected surface. The ramp is empirically calibrated.
    fixed = rays[~free]
    c = rays.shape[1] // 2
    contrast = np.std(fixed.mean(axis=0)[c - 12 : c + 13])
    coherence = contrast / (np.std(fixed, axis=1).mean() + 1e-4)
    trust = np.clip((coherence - 0.06) / 0.08, 0, 1)
    lhs = g.T @ g + 8.0 * (b.T @ b)
    rhs = trust * (g.T @ step) - 4.0 * (b.T @ curvature)
    return spsolve(lhs, rhs)


def refine(proposal, known, target, ct, offset=(0, 0, 0)):
    """Update a complete proposal in selected-level voxels, leaving its rim fixed."""
    k, s = np.asarray(known, bool), np.asarray(target, bool)
    q = np.array(proposal, dtype=float, copy=True)
    if k.shape != s.shape or q.shape != k.shape + (3,) or (k & s).any():
        raise ValueError("Expected an XYZ proposal and disjoint known and target masks")
    domain = k | s
    if not np.isfinite(q[domain]).all() or not k.any() or not s.any():
        raise ValueError("Missing or nonfinite proposal coordinates")
    if not binary_fill_holes(k)[s].all():
        return q
    xyz = np.where(domain[..., None], q, -1.0)
    normal = axes(xyz, domain)
    origin = np.asarray(offset)
    rays = sample(ct, origin, xyz[domain], normal, np.arange(-28, 29))
    if not np.isfinite(rays).all():
        raise ValueError("Nonfinite CT samples")
    dz = _displacement(xyz[domain], normal, rays, domain, s)
    if not np.isfinite(dz).all():
        raise ValueError("Unstable optical flow integration")
    q[s] += normal[s[domain]] * dz[:, None]
    return q


def trace(P, K, S, ct, offset=(0, 0, 0)):
    """Trace from approved cells only, then refine the enclosed proposal."""
    return refine(adaptive(P, K, S, ct, offset), K, S, ct, offset)
