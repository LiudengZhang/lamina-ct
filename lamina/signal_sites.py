"""Move review sites away from low-signal CT intervals without changing the fit."""

import numpy as np
from scipy.sparse.linalg import splu

from .flow import differences, init
from .guidance import Plan


def support_mask(known, target, peaks):
    """A permissive signal check, not a sheet classifier. Peaks use offsets -2..2."""
    k, s = np.asarray(known, bool), np.asarray(target, bool)
    peaks = np.asarray(peaks)
    if k.ndim != 2 or k.shape != s.shape or peaks.shape != s.shape or (k & s).any():
        raise ValueError("Expected disjoint masks and one peak per grid cell")
    if not k.any() or not s.any() or not np.isfinite(peaks[k | s]).all():
        raise ValueError("Incomplete mask or CT samples")
    # A black rim cannot calibrate the cutoff. Keep the ordinary layout.
    rim = float(np.median(peaks[k]))
    return (s & (peaks > 0.35 * rim)) if rim > 0 else np.zeros_like(s)


def relocate(model, mesh, known, target, eligible):
    """Keep supported sites and find separated replacements for the others.

    Reserve all old sites until the replacements have been allocated so a
    failed relocation always has its own fallback. Rank the new list by
    disagreement with the rim only if the first point needed replacement.
    """
    k, s = np.asarray(known, bool), np.asarray(target, bool)
    usable = np.asarray(eligible, bool)
    if usable.shape != s.shape or (usable & ~s).any() or (k & s).any():
        raise ValueError("Eligible sites must be inside the hole")
    sites = model.sites.copy()
    ok = usable[tuple(sites.T)]
    if ok.all() or not usable.any():
        return model
    radius = max(2, int(np.ceil(np.sqrt(s.sum()) / 10)))
    pool = np.argwhere(usable)
    for i in np.flatnonzero(~ok):
        distances = ((pool[:, None, :] - sites[None, :, :]) ** 2).sum(-1)
        choices = np.flatnonzero(
            np.all(np.delete(distances, i, axis=1) >= radius**2, axis=1)
        )
        if len(choices):
            sites[i] = pool[choices[np.argmin(distances[choices, i])]]
    if not ok[0]:
        plate = init(np.where(k[..., None], mesh, -1.0), k, s)
        key = tuple(sites.T)
        dev = abs(np.sum((plate[key] - mesh[key]) * model.normal[key], axis=-1))
        sites = sites[np.argsort(-np.where(usable[key], dev, -1.0), kind="stable")]
    if np.array_equal(model.sites, sites):
        return model

    # Recompute the columns for the actual locations. The renderer and the
    # merger consume this same matrix and do not need access to the scan.
    domain = k | s
    d, h = differences(domain)
    g, b = d[:, s[domain]], h[:, s[domain]]
    solver = splu((b.T @ b + 0.003 * (g.T @ g)).tocsc())
    columns = np.zeros((*s.shape, len(sites)))
    columns[(*sites.T, np.arange(len(sites)))] = 1
    columns[s] = solver.solve(columns[s])
    return Plan(
        sites, model.normal, columns, columns[tuple(sites.T)], np.zeros(len(sites))
    )
