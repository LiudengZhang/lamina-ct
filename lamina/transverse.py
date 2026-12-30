"""Small normal corrections from CT variation across and along a bridge."""

import numpy as np
from scipy.fft import dct, dst, idct, idst
from scipy.ndimage import gaussian_filter

from .flow import phase_shift


def integrate(x, y):
    """Least-squares fit to edge shifts with fixed ends and free lateral edges.

    Rows run from near to far. Unknowns are the m by n interior offsets.
    Horizontal differences include the two edges at fixed zero offsets.
    Diagonalize the row path Laplacian by cosine transform and the fixed
    column Laplacian by sine transform. The fixed ends remove the zero mode.
    """
    m, n = x.shape[0], x.shape[1] - 1
    if m < 2 or n < 1 or y.shape != (m - 1, n):
        raise ValueError("Incompatible bridge edge arrays")
    rhs = x[:, :-1] - x[:, 1:]
    rhs[1:] += y
    rhs[:-1] -= y
    spectrum = dst(dct(rhs, axis=0, type=2, norm="ortho"), axis=1, type=1, norm="ortho")
    eigenvalues = (
        4
        - 2 * np.cos(np.pi * np.arange(m) / m)[:, None]
        - 2 * np.cos(np.pi * np.arange(1, n + 1) / (n + 1))[None, :]
    )
    return idct(
        idst(spectrum / eigenvalues, axis=1, type=1, norm="ortho"),
        axis=0,
        type=2,
        norm="ortho",
    )


def _phase(rays):
    h, w, l = rays.shape
    ids = np.arange(h * w).reshape(h, w)
    step, _ = phase_shift(
        rays.reshape(-1, l), ids[:, :-1].ravel(), ids[:, 1:].ravel(), 12, (5, 6, 7)
    )
    return step.reshape(h, w - 1)


def correction(samples):
    """Estimate an additional step in travel coordinates from the original rays."""
    if samples.shape != (80, 96, 37) or not np.isfinite(samples).all():
        raise ValueError("Expected 80 x 96 finite 37-sample profiles")
    return _offsets(samples).astype("f4")


def _offsets(samples):
    """Expect eight fixed columns at each end of the travel axis."""
    phase = integrate(
        _phase(samples[:, 7:-7]), _phase(samples[:, 8:-8].transpose(1, 0, 2)).T
    )
    # Estimate the apparent shift independently by linearizing brightness
    # constancy. Use disagreement to damp the short-period phase estimate.
    dy, dx, dz = np.gradient(gaussian_filter(samples.astype(float), (0.5, 0.5, 1)))
    w = np.exp(-0.5 * (np.arange(-18, 19) / 12) ** 2)
    den = (dz * dz * w).sum(2) + 1
    x = -(dx * dz * w).sum(2) / den
    y = -(dy * dz * w).sum(2) / den
    slope = integrate((x[:, 7:-8] + x[:, 8:-7]) / 2, (y[:-1, 8:-8] + y[1:, 8:-8]) / 2)
    gain = 0.5 * np.exp(-0.5 * gaussian_filter((phase - slope) ** 2, 8) / 4)
    return np.clip(gain * phase, -1.5, 1.5)
