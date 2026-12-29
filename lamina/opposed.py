"""Experimental local correction for marks pulling in opposite directions.

Depths and rim offsets are in selected-level CT voxels. The Gaussian distance
uses chart cells. The rim shape supplies a geometric prior only. It cannot
identify the correct winding or verify that the papyrus is continuous.
"""

import numpy as np
from scipy.ndimage import binary_fill_holes, distance_transform_edt

from .flow import init


def rim_offsets(model, mesh, known, target):
    """Project the rim-only continuation onto the proposal's unit normals.

    Use the original plan and mesh before conversion to level-zero coordinates.
    Return a scalar array on the same grid, exactly zero outside the target.
    """
    k = np.asarray(known, bool)
    s = np.asarray(target, bool)
    q = np.asarray(mesh, float)
    if (
        k.ndim != 2
        or k.shape != s.shape
        or q.shape != k.shape + (3,)
        or model.normal.shape != q.shape
        or model.columns.shape != s.shape + (len(model.sites),)
        or (k & s).any()
        or not s.any()
        or not binary_fill_holes(k)[s].all()
        or not np.isfinite(q[k | s]).all()
        or not np.allclose(np.linalg.norm(model.normal[s], axis=1), 1.0)
        or np.any(model.columns[~s] != 0)
    ):
        raise ValueError("Expected an enclosed target and matching proposal and plan")
    ref = init(np.where(k[..., None], q, -1.0), k, s)
    u = np.zeros(k.shape, float)
    u[s] = np.einsum("ij,ij->i", ref[s] - q[s], model.normal[s])
    if not np.isfinite(u).all():
        raise ValueError("Non-finite rim offsets")
    return u


def response(model, positions, moves, offsets):
    """Compute a scalar displacement with the same pin constraints as Plan.

    No opposing shifts gives the standard field exactly. Otherwise, blend
    toward a six-cell local correction plus a bounded rim residual. The
    smaller of the strongest positive and negative shifts determines the
    weight. Both directions must reach eight voxels to use full weight.
    """
    ids = np.asarray(positions)
    v = np.asarray(moves, float)
    u = np.asarray(offsets, float)
    if ids.ndim != 1 or (ids.size and ids.dtype.kind not in "iu"):
        raise ValueError("Expected integer site IDs")
    if (
        u.ndim != 2
        or u.shape != model.normal.shape[:2]
        or model.columns.shape != u.shape + (len(model.sites),)
        or not np.isfinite(u).all()
        or np.any((u != 0) & ~np.any(model.columns != 0, axis=-1))
    ):
        raise ValueError("Expected finite rim offsets on the editable grid only")
    try:
        field = model.response(ids, v)
        if not np.isfinite(field).all():
            raise ValueError("Non-finite correction")
        if not ids.size:
            return field
        w = np.clip(min(v.max(), -v.min()) / 8.0, 0.0, 1.0)
        if not w:
            return field

        sites = tuple(model.sites[ids].T)
        # Subtract the plate interpolation of the rim offsets so the residual
        # vanishes at every pin. Offsets may exceed the operator's mark range.
        coef = np.linalg.solve(model.gram[np.ix_(ids, ids)], u[sites])
    except np.linalg.LinAlgError as exc:
        raise ValueError("Singular correction plan") from exc
    residual = u - model.columns[..., ids] @ coef
    if not np.isfinite(residual).all():
        raise ValueError("Non-finite rim residual")
    free = np.ones(field.shape, dtype=bool)
    free[sites] = False
    d = distance_transform_edt(free)
    scale = 1 - w * (1 - np.exp(-0.5 * (d / 6.0) ** 2))
    return field * scale + w * np.clip(residual, -8.0, 8.0)


def apply(model, mesh, known, target, positions, moves):
    """Return a corrected copy of the original selected-level proposal."""
    u = rim_offsets(model, mesh, known, target)
    field = response(model, positions, moves, u)
    out = np.array(mesh, dtype=float, copy=True)
    changed = field != 0
    out[changed] += field[changed, None] * model.normal[changed]
    return out
