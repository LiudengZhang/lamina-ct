"""Choose edits before observing corrections, then propagate normal shifts.

The posterior update below is the Green function of a regularized plate,
restricted to the editable part of a surface. All units are CT voxels.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage
from scipy.sparse.linalg import splu

from .flow import axes, differences, init

LIMIT = 16.0


@dataclass
class Plan:
    sites: np.ndarray
    normal: np.ndarray
    columns: np.ndarray
    gram: np.ndarray
    priorities: np.ndarray

    def response(self, positions, moves):
        """Return a scalar field. Positions index the proposed sites, not pixels."""
        ids = np.asarray(positions, dtype=int)
        values = np.asarray(moves, dtype=float)
        if (
            ids.ndim != 1
            or ids.shape != values.shape
            or len(np.unique(ids)) != len(ids)
        ):
            raise ValueError("Specify each site once, with one shift per site")
        if (
            np.any(ids < 0)
            or np.any(ids >= len(self.sites))
            or not np.isfinite(values).all()
            or (abs(values) > LIMIT).any()
        ):
            raise ValueError("Invalid site or shift outside the review interval")
        if ids.size == 0:
            return np.zeros(self.normal.shape[:2])
        coef = np.linalg.solve(self.gram[np.ix_(ids, ids)], values)
        return self.columns[..., ids] @ coef

    def apply(self, mesh, positions, moves):
        out = np.array(mesh, dtype=float, copy=True)
        field = self.response(positions, moves)
        mask = field != 0
        out[mask] += field[mask, None] * self.normal[mask]
        return out


def plan(mesh, known, target, count=5):
    """Select a small ordered set of sites by integrated variance reduction.

    Prior uncertainty is higher where the CT trace and a minimum bending
    surface disagree. Conditioning the plate covariance at every selected
    location discourages repeated checks of the same region.
    """
    k, s = np.asarray(known, bool), np.asarray(target, bool)
    m = k | s
    q = np.array(mesh, dtype=float, copy=True)
    if (
        q.shape != k.shape + (3,)
        or k.shape != s.shape
        or (k & s).any()
        or not np.isfinite(q[m]).all()
    ):
        raise ValueError("Expected finite disjoint rim and target coordinates")
    if not 1 <= count <= 12 or not count <= s.sum() <= 6400 or k.sum() < 4:
        raise ValueError(
            "Use 1–12 sites on a local patch of up to 6400 target vertices"
        )
    if not ndimage.binary_fill_holes(k)[s].all():
        raise ValueError(
            "Interactive edits require an enclosed target with an approved rim"
        )
    q[~m] = -1
    normal = np.zeros_like(q)
    normal[m] = axes(q, m)
    if (np.linalg.norm(normal[s], axis=-1) < 0.99).any():
        raise ValueError("Degenerate local surface normal")
    ref = init(np.where(k[..., None], q, -1), k, s)
    diff = abs(np.sum((q - ref) * normal, axis=-1))
    weight = 1 + np.minimum(ndimage.gaussian_filter(diff, 3)[s] / 6, 2)
    d, h = differences(m)
    g, b = d[:, s[m]], h[:, s[m]]
    a = splu((b.T @ b + 0.003 * (g.T @ g)).tocsc())
    rc = np.argwhere(s)
    stride = max(1, int(np.ceil(np.sqrt(len(rc) / 230))))
    # Shift the regularly spaced candidate set to include the middle cell.
    centre = np.floor(rc.mean(0) + 0.5).astype(int)
    cand = np.where(((rc - centre) % stride == 0).all(1))[0]
    if len(cand) < count:
        cand = np.linspace(0, len(rc) - 1, min(len(rc), 230), dtype=int)
    rhs = np.zeros((len(rc), len(cand)))
    rhs[cand, np.arange(len(cand))] = 1
    base = a.solve(rhs)
    residual = base.copy()
    ids, gains = [], []
    for _ in range(count):
        variances = residual[cand, np.arange(len(cand))]
        gain = np.einsum("ij,ij,i->j", residual, residual, weight) / np.maximum(
            variances, 1e-9
        )
        gain[variances <= 1e-9] = -1
        ix = int(np.argmax(gain))
        if gain[ix] <= 0:
            raise ValueError("No additional independent review positions")
        ids.append(ix)
        gains.append(gain[ix])
        vec = residual[:, ix].copy()
        residual -= np.outer(vec, vec[cand]) / variances[ix]
    sites = rc[cand[ids]]
    columns = np.zeros(k.shape + (count,))
    columns[s] = base[:, ids]
    gram = columns[tuple(sites.T)]
    return Plan(sites, normal, columns, gram, np.array(gains))
