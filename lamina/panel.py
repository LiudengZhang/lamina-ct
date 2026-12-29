"""Build a local, standalone CT guide for a small enclosed patch."""

import base64
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

from .axial import stack
from .flow import sample
from .guidance import plan
from .opposed import rim_offsets
from .support import from_profiles


def b64(values, dtype):
    return base64.b64encode(np.ascontiguousarray(values, dtype=dtype)).decode("ascii")


def package(
    mesh,
    known,
    target,
    ct,
    origin,
    scale,
    *,
    level=0,
    grid_origin=(0, 0),
    title="Local repair",
    previous=None,
    signal_sites=False,
):
    """Precompute a small curved stack. No hidden coordinates are needed."""
    domain = known | target
    rows, cols = np.where(domain)
    r, c = int(rows.min()), int(cols.min())
    window = np.s_[r : int(rows.max()) + 1, c : int(cols.max()) + 1]
    k, s = known[window], target[window]
    mask = k | s
    h, w = mask.shape
    if h * w > 30000 or max(h, w) > 260:
        raise ValueError("Use a smaller local rim for review")
    whole = plan(mesh, known, target)
    q = np.where(mask[..., None], np.asarray(mesh, dtype=float)[window], -1.0)
    n = whole.normal[window]
    factor = 2**level
    off = (factor - 1) / 2
    step = min(5, max(2, int(np.floor(np.sqrt(150000 / (h * w))))))
    coords = np.mgrid[: (h - 1) * step + 1, : (w - 1) * step + 1] / step

    def enlarge(a):
        return np.stack(
            [nd.map_coordinates(a[..., j], coords, order=1) for j in range(3)], axis=2
        )

    valid = nd.map_coordinates(mask.astype("f4"), coords, order=1) > 0.99999
    dense = enlarge(q)[valid]
    normal = enlarge(n)[valid]
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-8)
    values = sample(ct, np.asarray(origin), dense, normal, np.arange(-18, 19))
    if not np.isfinite(values).all():
        raise ValueError("CT contains nonfinite values")
    # Select the existing raw, integer-grid profiles before contrast scaling.
    # No second scan read, and no geometry from inside the original gap.
    sample_at = np.zeros_like(valid)
    sample_at[::step, ::step] = mask
    profiles = values[sample_at[valid]]
    support = from_profiles(profiles, k, s)
    if signal_sites:
        from .signal_sites import relocate, support_mask

        peaks = np.zeros_like(known, dtype=float)
        peaks[domain] = profiles[:, 16:21].max(axis=1)
        eligible = support_mask(known, target, peaks)
        whole = relocate(whole, mesh, known, target, eligible)
        count = int(eligible[tuple(whole.sites.T)].sum())
        title = f"{title} · {count}/{len(whole.sites)} sites above CT signal threshold"
    sites = whole.sites - [r, c]
    pool = values[values != 0]
    lo, hi = np.percentile(pool, [0.8, 99.7]) if pool.size else (0, 255)
    texture = np.zeros((*valid.shape, 37), "u1")
    texture[valid] = np.clip((values - lo) * (255 / max(hi - lo, 1)), 0, 255)
    q0 = np.where(mask[..., None], q * factor + off, -1.0)
    prior = None
    if previous is not None:
        prior = np.where(mask[..., None], np.asarray(previous, float)[window], -1.0)
        if not np.isfinite(prior[mask]).all() or not np.array_equal(prior[k], q[k]):
            raise ValueError("Input comparison requires the same approved rim")
    return {
        "support": support,
        "xy": stack(ct, origin, q, s, prior, factor),
        "title": str(title),
        "w": w,
        "h": h,
        "step": step,
        "level": level,
        "offset": [int(grid_origin[0] + r), int(grid_origin[1] + c)],
        "sites": sites.tolist(),
        "gram": whole.gram.tolist(),
        "grid": b64(k.astype("u1") + s.astype("u1") * 2, "u1"),
        "xyz": b64(q0, "<f8"),
        "normal": b64(n * factor, "<f8"),
        "scale": list(scale),
        "zoom": factor,
        "kernel": b64(whole.columns[window], "<f8"),
        "rimOffsets": b64(rim_offsets(whole, mesh, known, target)[window], "<f8"),
        "texture": b64(texture, "u1"),
        "low": (np.asarray(origin) * factor + off).tolist(),
        "high": (
            (np.asarray(origin) + np.asarray(ct.shape[::-1]) - 1) * factor + off
        ).tolist(),
        "missing": round(float((values == 0).mean() * 100), 1),
    }


def fingerprint(data):
    """Identify the source patch and transform, excluding the display texture."""
    binding = {k: v for k, v in data.items() if k not in ("texture", "id")}
    raw = json.dumps(binding, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def render(data):
    """Render the current offline editor without writing or mutating a panel."""
    data = dict(data, id=fingerprint(data))
    here = Path(__file__).resolve().parent
    source = (here / "review.html").read_text(encoding="utf8")
    for marker, filename in (
        ("PATCH_ZIP", "export"),
        ("AXIAL", "axial"),
        ("PARTIAL", "partial"),
        ("OPPOSED", "opposed"),
        ("ADVICE", "advice"),
        ("FOCUS", "focus"),
        ("VISIBILITY", "visibility"),
        ("ISOLATED", "isolated"),
        ("INSPECTION", "inspection"),
    ):
        source = source.replace(
            f"/* {marker} */", (here / f"{filename}.js").read_text(encoding="utf8")
        )
    raw = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    return source.replace("/* CASE_DATA */", raw)


def save(path, data):
    source = render(data)
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("x", encoding="utf8") as stream:
        stream.write(source)
