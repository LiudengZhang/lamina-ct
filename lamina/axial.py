"""Embed a small stack of real XY planes for visual review of a local proposal."""

import base64

import numpy as np


def encode(arr, dtype):
    return base64.b64encode(np.ascontiguousarray(arr, dtype=dtype)).decode("ascii")


def stack(ct, origin, proposal, target, prior=None, factor=1):
    """XYZ in selected-level voxels. Image [j,i] is the voxel at (x+i,y+j,z)."""
    origin = np.asarray(origin, dtype=np.int64)
    after = np.asarray(proposal[target], float)
    if prior is None:
        anchor = np.median(after, 0)
        # Choose a target vertex even if the mask has a large concavity.
        idx = np.argmin(np.linalg.norm(after - anchor, axis=1))
    else:
        idx = np.argmax(np.linalg.norm(after - prior[target], axis=1))
    center = after[idx]
    if not np.isfinite(center).all():
        raise ValueError("Invalid focus for axial comparison")
    size = np.asarray(ct.shape[::-1])
    extent = np.minimum(size, [272, 190, 17])
    start = np.clip(
        np.rint(center - origin).astype(int) - extent // 2, 0, size - extent
    )
    x, y, z = start
    w, h, count = extent
    raw = np.asarray(ct[z : z + count, y : y + h, x : x + w])
    if not np.isfinite(raw).all():
        raise ValueError("Nonfinite values in axial review")
    nonzero = raw[raw != 0]
    lo, hi = np.percentile(nonzero, [0.5, 99.8]) if nonzero.size else (0, 255)
    pixels = np.clip((raw.astype(float) - lo) * (255 / max(hi - lo, 1)), 0, 255)
    info = {
        "start": (start + origin).tolist(),
        "size": extent.tolist(),
        "frame": int(np.clip(np.rint(center[2]) - z - origin[2], 0, count - 1)),
        "pixel": encode(pixels, "u1"),
        "zero": round(100 * (1 - nonzero.size / raw.size), 2),
        "rc": np.argwhere(target)[idx].tolist(),
    }
    if prior is not None:
        info["prior"] = encode(
            np.where(
                (prior[..., 2] > 0)[..., None], prior * factor + (factor - 1) / 2, -1
            ),
            "<f8",
        )
    return info
