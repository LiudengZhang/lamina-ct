"""Single-thread CPU work reduction for the frozen closed-hole traces.

The phase schedule, bending penalty, anchor profiles and six tangent
updates are unchanged. All cached values are local to one solve.
"""

import numpy as np
from scipy import sparse as sp
from scipy.ndimage import binary_fill_holes, maximum_filter
from scipy.sparse.linalg import factorized, spsolve

from .alternative import PERIODS, rim_penalty
from .flow import axes, differences, phase_shift, sample
from .flow import trace as baseline


def _relaxer(mask, free, grad, scale):
    """Factor the tangent system once and solve only for active edge frames."""
    touch = grad[:, free].getnnz(axis=1) > 0
    g = grad[touch][:, free]
    src, dst = grad.indices.reshape(-1, 2).T
    ij = np.column_stack(np.where(mask))
    axis = (ij[dst, 0] == ij[src, 0]).astype(int)
    solve = factorized((g.T @ g + 0.002 * sp.eye(g.shape[1])).tocsc())
    rows, cols, ax = src[touch], dst[touch], axis[touch]
    active = np.zeros(len(ij), bool)
    active[rows] = active[cols] = True

    def move(p):
        # Frames at fixed neighbors still require their fixed-to-fixed edges.
        v = grad @ p
        w = np.zeros((len(p), 2, 3))
        np.add.at(w, (src, axis), v)
        np.add.at(w, (dst, axis), v)
        u, _, vh = np.linalg.svd(w[active], full_matrices=False)
        w[active] = u @ vh
        edge = (w[rows, ax] + w[cols, ax]) * (0.5 * scale)
        step = solve(g.T @ (edge - v[touch]))
        n = np.cross(w[free, 0], w[free, 1])
        step -= n * (step * n).sum(axis=1, keepdims=True)
        return np.clip(step, -3, 3)

    return move


def _lock(rays, free):
    """Only the unshifted column of each approved profile enters the template."""
    t = np.arange(-6, 7)
    shifts = np.arange(-5, 6)
    mid = rays.shape[1] // 2
    w = np.exp(-0.5 * (t / 3.5) ** 2)
    w /= w.sum()

    def normalize(y):
        y = y - (y @ w)[..., None]
        return y / np.sqrt((y**2 @ w) + 100)[..., None]

    ref = normalize(rays[~free, mid - 6 : mid + 7]).mean(axis=0)
    y = normalize(rays[free][:, mid + shifts[:, None] + t[None]])
    score = y @ (ref * w)
    v = np.exp(6 * score - 0.5 * (shifts / 2.4) ** 2)
    return (v @ shifts) / v.sum(axis=1)


def trace(P, K, S, ct, offset=(0, 0, 0), *, adaptive=False, sampler=None):
    """Return a standard or adaptive trace for enclosed targets only.

    Use the original solvers for edge extensions. The volume must stay
    constant during this call. Coordinates are in the selected CT level.
    """
    if sampler is None:
        sampler = sample
    k, s = np.asarray(K, bool), np.asarray(S, bool)
    if k.ndim != 2 or k.shape != s.shape or not binary_fill_holes(k)[s].all():
        raise ValueError("Expected a closed hole with an approved collar")
    return _phase(P, k, s, ct, offset, adaptive, sampler)


def _masked_shift(rays, i, j, sig, periods):
    """Estimate phase only between lit centers. Else favor equal displacement."""
    lit = rays[:, rays.shape[1] // 2] != 0
    take = lit[i] & lit[j]
    grad = np.zeros(len(i))
    weight = np.ones(len(i))
    if take.any():
        grad[take], weight[take] = phase_shift(rays, i[take], j[take], sig, periods)
    return grad, weight


def _masked_lock(rays, free):
    """Exclude zero centers from both the template and its candidate shifts."""
    lit = rays[:, rays.shape[1] // 2] != 0
    result = np.zeros(free.sum())
    if (lit & ~free).any() and (lit & free).any():
        result[lit[free]] = _lock(rays[lit], free[lit])
    return result


def _phase(
    P, k, s, ct, offset, adaptive, sampler, *, reg=6, periods=PERIODS, masked=False
):
    """Internal fit after the caller validates the layout."""
    # This performs the original input checks and uses only approved XYZ.
    q = baseline(P, k, s, ct, offset, use_phase=False)
    dk = differences(k)[0]
    if not dk.shape[0]:
        raise ValueError("Expected adjacent fixed vertices")
    pitch = float(np.median(np.linalg.norm(dk @ q[k], axis=1)))
    if not 2.5 <= pitch <= 8:
        raise ValueError("Expected a fine local mesh (approximately 5 voxels per cell)")
    origin = np.asarray(offset)
    mask = k | s
    outside = q[~mask].copy()
    q[~mask] = -1
    if adaptive:
        reg = rim_penalty(q, k, s, ct, origin)
    d, h = differences(mask)
    free = s[mask]
    move = _relaxer(mask, free, d, pitch)
    d = d[d[:, free].getnnz(axis=1) > 0]
    h = h[h[:, free].getnnz(axis=1) > 0]
    i, j = d.indices.reshape(-1, 2).T
    g = d[:, free]
    b = h[:, free]
    penalty = reg * (b.T @ b)
    edge = np.zeros(len(free), bool)
    edge[i] = edge[j] = True
    # flow.axes uses a first difference followed by a Gaussian of sigma
    # 1.6 and radius 6. At distances >7 both position and normal are fixed.
    fringe = maximum_filter(s, size=15, mode="constant")[mask]
    shift = _masked_shift if masked else phase_shift
    lock = _masked_lock if masked else _lock
    anchor = None
    for sig in (17, 11, 8, 6, 5, 4, 5, 4, 4):
        n = axes(q, mask)
        p = q[mask]
        if sig > 5:
            # No template yet. Phase differences need only the edge endpoints.
            width = int(2.5 * sig)
            rays = np.zeros((len(p), 2 * width + 1), "f4")
            rays[edge] = sampler(
                ct, origin, p[edge], n[edge], np.arange(-width, width + 1)
            )
        else:
            if anchor is None:
                anchor = sampler(ct, origin, p, n, np.arange(-12, 13))
            else:
                anchor[fringe] = sampler(
                    ct, origin, p[fringe], n[fringe], np.arange(-12, 13)
                )
            rays = anchor if sig == 5 else anchor[:, 1:-1]
        grad, weight = shift(rays, i, j, sig, periods)
        curv = np.sum((h @ p) * (abs(h) @ n), axis=-1) / 4
        lhs = g.T @ g.multiply(weight[:, None]) + penalty
        rhs = g.T @ (weight * grad) - reg * b.T @ curv
        if sig <= 5:
            lhs = lhs + 0.6 * sp.eye(lhs.shape[0])
            rhs += 0.6 * lock(rays, free)
        q[s] += n[free] * spsolve(lhs, rhs)[:, None]
        if sig >= 5:
            q[s] += move(q[mask])
    q[~mask] = outside
    if not np.isfinite(q[s]).all():
        raise ValueError("Unstable solve. Provide a wider strip of approved cells.")
    return q
