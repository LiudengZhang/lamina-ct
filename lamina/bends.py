"""Flag sharp bends on either triangulation of a complete mesh cell."""

import numpy as np


def cells(xyz, valid, touching=None):
    """Top-left indices of quads with opposing or degenerate triangle normals."""
    ok = valid[:-1, :-1] & valid[:-1, 1:] & valid[1:, 1:] & valid[1:, :-1]
    if touching is not None:
        ok &= (
            touching[:-1, :-1]
            | touching[:-1, 1:]
            | touching[1:, 1:]
            | touching[1:, :-1]
        )
    ids = np.argwhere(ok)
    r, c = ids.T
    a, b, d, e = (
        xyz[i, j].astype(float)
        for i, j in ((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c))
    )

    def steep(u, v):
        return np.einsum("ij,ij->i", u, v) <= 0

    first = steep(np.cross(b - a, d - a), np.cross(d - a, e - a))
    other = steep(np.cross(b - a, e - a), np.cross(d - b, e - b))
    return ids[first | other]


def warn(xyz, valid, offset, touching=None):
    ids = cells(xyz, valid, touching)
    if len(ids):
        part = "fixed rim" if touching is None else "proposed repair"
        r, c = ids[0] + np.asarray(offset)
        print(
            f"Check {part} in CT. {len(ids)} sharply bent or degenerate quads. First at row {r}, column {c} (top left)."
        )
