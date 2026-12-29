"""Restrict depth corrections to the retained pieces of a cut proposal."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from . import opposed


def components(visible):
    """Number target pieces by first row-major vertex, ignoring fixed paths.

    Make a bipartite graph with a node for each target and each complete
    quad. An edge joins a target to an incident quad. Two diagonal targets
    on a complete quad therefore connect, even if both other corners are fixed.
    A fixed corner shared by different quads never connects their targets.
    """
    grid = np.asarray(visible)
    if grid.ndim != 2 or grid.dtype.kind not in "iu" or np.any((grid < 0) | (grid > 2)):
        raise ValueError("Expected a 2D grid of omitted, fixed or target vertices")
    result = np.zeros(grid.shape, dtype=np.int32)
    target = np.flatnonzero(grid == 2)
    count = len(target)
    if not count:
        return result
    width = grid.shape[1]
    valid = grid != 0
    quads = valid[:-1, :-1] & valid[1:, :-1] & valid[:-1, 1:] & valid[1:, 1:]
    y, x = np.where(quads)
    corner = (y * width + x)[:, None] + np.array([0, 1, width, width + 1])
    face, side = np.where(grid.ravel()[corner] == 2)
    vertex = np.searchsorted(target, corner[face, side])
    nodes = count + len(y)
    graph = coo_matrix(
        (np.ones(len(face), dtype="u1"), (vertex, count + face)), shape=(nodes, nodes)
    )
    _, ids = connected_components(graph, directed=False)
    _, first, inverse = np.unique(ids[:count], return_index=True, return_inverse=True)
    result.flat[target] = np.argsort(np.argsort(first))[inverse] + 1
    return result


def response(model, ids, moves, visible, offsets=None):
    """Propagate each piece's own marks over the original plan, then mask.

    With no marks on a piece the displacement is exactly zero. The starting
    CT fit and plan remain those of the original gap.
    """
    labels = components(visible)
    if labels.shape != model.normal.shape[:2] or labels.max(initial=0) < 2:
        raise ValueError("Isolation requires at least two retained pieces")
    pins = np.asarray(ids)
    values = np.asarray(moves, dtype=float)
    if (
        pins.ndim != 1
        or pins.shape != values.shape
        or (pins.size and pins.dtype.kind not in "iu")
        or np.any(pins < 0)
        or np.any(pins >= len(model.sites))
        or np.unique(pins).size != pins.size
    ):
        raise ValueError("Expected distinct valid site IDs with one move each")
    pins = pins.astype(int)
    piece = labels[tuple(model.sites[pins].T)]
    if np.any(piece == 0):
        raise ValueError("Cannot pin a missing or fixed vertex")
    if not pins.size and offsets is not None:
        return opposed.response(model, pins, values, offsets)
    out = np.zeros(labels.shape, dtype=float)
    for i in np.unique(piece):
        here = piece == i
        if offsets is None:
            field = model.response(pins[here], values[here])
        else:
            field = opposed.response(model, pins[here], values[here], offsets)
        keep = labels == i
        out[keep] = field[keep]
    return out
