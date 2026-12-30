"""Find a large, contiguous stretch of little CT signal under a proposed fill.

The test highlights candidates for manual review. It cannot distinguish a tear
from low contrast, missing CT or a bad trace and does not check sheet identity.
"""

import numpy as np
from scipy import ndimage

from lamina.flow import axes, sample


def from_profiles(rays, known, target):
    """Inspect raw CT samples at offsets −18 to +18, in (known | target) order."""
    k, s = np.asarray(known, bool), np.asarray(target, bool)
    if k.ndim != 2 or k.shape != s.shape or (k & s).any() or not (k.any() and s.any()):
        raise ValueError("Use disjoint, nonempty rim and target masks")
    domain = k | s
    y = np.asarray(rays, dtype=float)
    if y.shape != (domain.sum(), 37) or not np.isfinite(y).all():
        raise ValueError("Expected 37 finite CT samples per vertex")
    fixed = k[domain]
    # Allow a ±2 voxel error before calling a trace dark. Normalize to the
    # observed rim rather than to the scanner's absolute intensity scale.
    peak = y[:, 16:21].max(axis=1)
    floor = float(np.percentile(y[fixed], 5))
    signal = float(np.median(peak[fixed]))
    threshold = floor + 0.25 * (signal - floor)
    total = int(s.sum())
    out = {
        "flagged": True,
        "reason": "flat",
        "largest": 0,
        "target": total,
        "focus": None,
        "largest_component": [],
        "threshold": threshold,
    }
    if signal <= floor:
        return out
    missing = np.any((y[~fixed] == 0).all(axis=1))
    low = np.zeros_like(s)
    low[s] = peak[~fixed] < threshold
    labels, n = ndimage.label(low)
    count = 0
    if n:
        sizes = np.bincount(labels.ravel())[1:]
        idx = int(sizes.argmax())
        count = int(sizes[idx])
        rc = np.argwhere(labels == idx + 1)
        out["largest_component"] = np.flatnonzero(labels == idx + 1).tolist()
        center = np.square(rc - rc.mean(axis=0)).sum(axis=1).argmin()
        out["focus"] = rc[center].tolist()
    # Require both a substantial connected region and a sizeable fraction of
    # the patch. Isolated dark vertices are common even on good traces.
    flag = count >= 25 and count * 10 >= total
    if missing:
        out.update(reason="missing", largest=count)
    else:
        out.update(flagged=flag, reason="weak" if flag else "none", largest=count)
    return out


def _sample(proposal, known, target, ct, offset):
    """Inspect one proposal in selected-level XYZ. The input mesh is untouched."""
    k, s = np.asarray(known, bool), np.asarray(target, bool)
    q = np.asarray(proposal, dtype=float)
    if k.ndim != 2 or k.shape != s.shape or q.shape != k.shape + (3,):
        raise ValueError("Incompatible masks and mesh")
    domain = k | s
    if (k & s).any() or not (k.any() and s.any()) or not np.isfinite(q[domain]).all():
        raise ValueError("Use disjoint, nonempty rim and target with finite XYZ")
    p = np.where(domain[..., None], q, -1.0)
    normals = axes(p, domain)
    origin = np.asarray(offset, dtype=float)
    if origin.shape != (3,) or not np.isfinite(origin).all() or len(ct.shape) != 3:
        raise ValueError("Use a finite XYZ origin and ZYX volume")
    y = sample(ct, origin, p[domain], normals, np.arange(-18, 19))
    result = from_profiles(y, k, s)
    empty = (y[s[domain]] == 0).all(axis=1)
    result["black"] = int(empty.sum())
    if empty.any():
        result["first_black"] = np.argwhere(s)[np.argmax(empty)].tolist()
    return result, y


def support(proposal, known, target, ct, offset=(0, 0, 0)):
    """Inspect one proposal without retaining the sampled profiles."""
    return _sample(proposal, known, target, ct, offset)[0]


def warn_bridge(
    proposal,
    known,
    target,
    ct,
    offset,
    grid_origin,
    *,
    direction=None,
    sections=None,
    sampled=None,
):
    """Report CT risks and return signed phase shifts on complete bridges."""
    report, rays = (
        _sample(proposal, known, target, ct, offset) if sampled is None else sampled
    )
    edges = None
    if direction is not None:
        from .sections import inspect

        edges = inspect(rays, known, target, direction, grid_origin, sections)
    if not report["flagged"]:
        return edges
    print(
        f"Check bridge in CT. {report['black']}/{report['target']} all-zero profiles. "
        f"Largest weak region {report['largest']} vertices. No cells excluded."
    )
    point = report.get("first_black", report["focus"])
    if point is not None:
        r, c = np.asarray(point) + grid_origin
        label = "First all-zero profile" if report["black"] else "Weak region"
        print(f"{label} at row {r}, column {c}.")
    else:
        print("Flat signal at the approved strips. Check the CT crop and level.")
    return edges
