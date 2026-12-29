"""Optional single-mark taper in chart cells. The pinned displacement stays fixed."""

import numpy as np

SIGMA = 20.0


def taper(field, site):
    """Attenuate a single pin's reach. Apply after any region isolation."""
    if field.ndim != 2:
        raise ValueError("Expected a two-dimensional displacement")
    r, c = site
    if not (0 <= r < field.shape[0] and 0 <= c < field.shape[1]):
        raise ValueError("Site outside the field")
    y, x = np.ogrid[: field.shape[0], : field.shape[1]]
    return field * np.exp(-0.5 * ((y - r) ** 2 + (x - c) ** 2) / SIGMA**2)
