"""Make a second offline review with shorter influence around every mark."""

import argparse
import base64
import json
from pathlib import Path

import numpy as np

from .panel import b64, fingerprint, save

SIGMA = 8.0


def localized(columns, sites, sigma=SIGMA):
    """Taper the covariance before solving, so every pinned depth is retained."""
    cols = np.asarray(columns, float)
    rc = np.asarray(sites)
    if (
        cols.ndim != 3
        or cols.shape[-1] == 0
        or rc.shape != (cols.shape[-1], 2)
        or rc.dtype.kind not in "iu"
        or (rc < 0).any()
        or (rc >= cols.shape[:2]).any()
        or len(np.unique(rc, axis=0)) != len(rc)
        or not np.isfinite(cols).all()
        or not np.isfinite(sigma)
        or sigma <= 0
    ):
        raise ValueError("Invalid columns, sites or reach")
    y, x = np.ogrid[: cols.shape[0], : cols.shape[1]]
    r, c = rc.astype(float).T
    d2 = (y[..., None] - r) ** 2 + (x[..., None] - c) ** 2
    updated = cols * np.exp(-0.5 * d2 / sigma**2)
    gram = updated[tuple(rc.T)]
    if not np.allclose(gram, gram.T) or np.linalg.eigvalsh(gram).min() <= 0:
        raise ValueError("Expected independent marks on a symmetric plate")
    return updated, gram


def convert(page, out):
    """Read the embedded panel as data. Never execute or copy the source scripts."""
    if page.stat().st_size > 64_000_000:
        raise ValueError("Unexpected review size")
    _, marker, tail = page.read_text(encoding="utf8").partition("const data=")
    if not marker:
        raise ValueError("Expected a Lamina review")
    data = json.JSONDecoder().raw_decode(tail)[0]
    if not isinstance(data, dict) or data.get("id") != fingerprint(data):
        raise ValueError("Panel geometry or parameters changed")
    if "compactSigma" in data:
        raise ValueError("Use the original review, this one is already compact")
    sites = np.asarray(data["sites"])
    h, w = data["h"], data["w"]
    if not (1 <= h <= 260 and 1 <= w <= 260 and h * w <= 30000 and len(sites) == 5):
        raise ValueError("Expected a five-site local review")
    kernel = np.frombuffer(
        base64.b64decode(data["kernel"], validate=True), "<f8"
    ).reshape(h, w, len(sites))
    cols, gram = localized(kernel, sites)
    if not np.array_equal(kernel[tuple(sites.T)], data["gram"]):
        raise ValueError("Site matrix differs from the kernel")
    data.pop("demo", None)
    data.update(
        kernel=b64(cols, "<f8"),
        gram=gram.tolist(),
        compactSigma=SIGMA,
        title="Short reach (8 cells) · " + data["title"],
    )
    save(out, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--review", type=Path, required=True, help="Original HTML panel"
    )
    parser.add_argument(
        "--out", type=Path, required=True, help="New HTML, also needed for merge"
    )
    args = parser.parse_args()
    try:
        convert(args.review, args.out)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
