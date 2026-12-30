"""Sample long CT profiles in bounded spatial tiles for large closed repairs."""

import numpy as np

from .flow import sample


def groups(points, size=128):
    cells = np.floor(points / size).astype(np.int64)
    order = np.lexsort(cells.T)
    cuts = np.flatnonzero(np.any(np.diff(cells[order], axis=0), axis=1)) + 1
    return np.split(order, cuts)


def profiles(ct, offset, p, n, steps):
    if isinstance(ct, np.ndarray):
        return sample(ct, offset, p, n, steps)
    values = np.empty((len(p), len(steps)), dtype="f4")
    for idx in groups(p - offset):
        values[idx] = sample(ct, offset, p[idx], n[idx], steps)
    return values


def phase_support(rays, known, target):
    """Use the inner 37 samples of the existing V1 profiles, before refinement."""
    from .support import from_profiles

    inner = rays[:, 10:-10]
    report = from_profiles(inner, known, target)
    report["black"] = int(np.all(inner[target[known | target]] == 0, axis=1).sum())
    return report


def fit(seed, known, target, ct, origin=(0, 0, 0), *, checks=None):
    """Separate the phase fit and full residual for paired replay."""
    from . import fast

    base = fast.trace(seed, known, target, ct, origin, sampler=profiles)
    return _refine(base, known, target, ct, origin, checks, target)


def _refine(base, known, target, ct, origin, checks, report_target):
    from .flow import axes
    from .polish import _displacement

    # Use the exact same float32 handoff as the small-gap solver.
    base[target] = base[target].astype("f4")
    mask = known | target
    normals = axes(base, mask)
    rays = profiles(ct, np.asarray(origin), base[mask], normals, np.arange(-28, 29))
    if not np.isfinite(rays).all():
        raise ValueError("Nonfinite CT profiles")
    if checks is not None:
        checks.update(
            phase_support(rays[(known | report_target)[mask]], known, report_target)
        )
    step = _displacement(base[mask], normals, rays, mask, target)
    if not np.isfinite(step).all():
        raise ValueError("Unstable displacement")
    refined = base.copy()
    refined[target] += normals[target[mask]] * step[:, None]
    return base, refined


def trace(seed, known, target, ct, origin=(0, 0, 0), *, checks=None):
    """V1 plus one half registration step. Only target cells can move."""
    from .halfstep import midpoint

    base, refined = fit(seed, known, target, ct, origin, checks=checks)
    base[target] = midpoint(base[target], refined[target])
    return base
