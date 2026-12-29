"""Flag one inconsistent depth for review without changing the operator's edits."""

import numpy as np

from .guidance import LIMIT

THRESHOLD = 8.0


def suspect(gram, positions, moves):
    """Return a zero-based plan ID for rechecking, or None.

    Pass the full Plan.gram and only the IDs and normal shifts of accepted
    marks. Predict each shift from the other marks under the same plate
    model. Flag only a largest absolute residual strictly above eight voxels.
    Ties go to the lowest plan ID. Fewer than three marks give no warning.
    """
    g = np.asarray(gram, dtype=float)
    ids = np.asarray(positions)
    values = np.asarray(moves, dtype=float)
    if (
        g.ndim != 2
        or g.shape[0] != g.shape[1]
        or not np.isfinite(g).all()
        or not np.allclose(g, g.T)
    ):
        raise ValueError("Expected a finite symmetric plan Gram matrix")
    if (
        ids.ndim != 1
        or ids.shape != values.shape
        or (ids.size and ids.dtype.kind not in "iu")
        or np.any(ids < 0)
        or np.any(ids >= len(g))
        or len(np.unique(ids)) != ids.size
        or not np.isfinite(values).all()
        or np.any(np.abs(values) > LIMIT)
    ):
        raise ValueError(
            "Expected unique, valid site IDs and one in-range depth per ID"
        )
    if ids.size < 3:
        return None
    order = np.argsort(ids)
    ids, values = ids[order], values[order]
    best, flag = THRESHOLD, None
    for site, actual in zip(ids, values, strict=True):
        other = ids != site
        keep = ids[other]
        coef = np.linalg.solve(g[np.ix_(keep, keep)], values[other])
        discrepancy = abs(actual - g[site, keep] @ coef)
        if discrepancy > best:
            best, flag = discrepancy, int(site)
    return flag


def advice(gram, positions, moves):
    """Return only an additional optional review site, or None.

    Keep the original warning for larger disagreements. When exactly five
    marks are present, offer a second look if a single discrepancy exceeds
    seven voxels and leads the runner-up by at least three. No edits change.
    """
    if suspect(gram, positions, moves) is not None or len(positions) != 5:
        return None
    g = np.asarray(gram, dtype=float)
    ids = np.asarray(positions)
    values = np.asarray(moves, dtype=float)
    order = np.argsort(ids)
    ids, values = ids[order], values[order]
    top, peak, runner = None, 0.0, 0.0
    for site, actual in zip(ids, values, strict=True):
        other = ids != site
        keep = ids[other]
        coef = np.linalg.solve(g[np.ix_(keep, keep)], values[other])
        discrepancy = abs(actual - g[site, keep] @ coef)
        if discrepancy > peak:
            top, peak, runner = int(site), discrepancy, peak
        elif discrepancy > runner:
            runner = discrepancy
    return top if peak > 7 and peak - runner >= 3 else None
