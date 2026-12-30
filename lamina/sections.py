"""Inspect a complete 80-cell bridge along its direction of travel."""

import numpy as np
from scipy.ndimage import gaussian_filter1d

from .flow import phase_shift


def lines(rays, known, target, direction):
    """Return the 80 traces in increasing sheet row (or column) order.

    Include the last eight approved near samples and all eight far samples.
    The two innermost anchors bound the 81 measured edges.
    """
    from .extend import DIRECTIONS, outward

    if direction not in DIRECTIONS:
        raise ValueError("Unknown bridge direction")
    domain = known | target
    ids = np.full(domain.shape, -1, int)
    ids[domain] = np.arange(domain.sum())
    idx = np.argwhere(outward(target, direction))
    if len(idx) != 6400 or tuple(np.ptp(idx, axis=0)) != (79, 79):
        raise ValueError("Use a complete 80 x 80 bridge without pins")
    y, x = idx.min(0)
    a = outward(ids, direction)[y : y + 80, x - 8 : x + 88]
    if a.shape != (80, 96) or (a < 0).any():
        raise ValueError("Expected eight approved cells on both sides")
    return rays[a]


def phase_paths(samples):
    """Measure signed phase shifts from the last near to the first far anchor."""
    if samples.shape != (80, 96, 37) or not np.isfinite(samples).all():
        raise ValueError("Expected 80 x 96 finite 37-sample profiles")
    ids = np.arange(80 * 96).reshape(80, 96)[:, 7:89]
    g, _ = phase_shift(
        samples.reshape(-1, 37), ids[:, :-1].ravel(), ids[:, 1:].ravel(), 6, (9, 12, 16)
    )
    return g.reshape(80, 81)


def drift(paths):
    """Smooth signed paths across neighboring lines before taking magnitudes."""
    if paths.shape != (80,) or not np.isfinite(paths).all():
        raise ValueError("Expected one finite sum for each of 80 bridge lines")
    values = np.abs(gaussian_filter1d(paths.astype(float), 5))
    return float(np.median(values)), values


def inspect(rays, known, target, direction, grid_origin, dest=None):
    samples = lines(rays, known, target, direction)
    edges = phase_paths(samples)
    score, values = drift(edges.sum(1))
    r, c = np.argwhere(target).min(0) + grid_origin
    horizontal = direction in ("left", "right")
    label, start = ("row", r) if horizontal else ("column", c)
    if score >= 8:
        print(
            f"Check both approved strips in CT. Median phase drift {score:.2f} voxels. "
            f"Inspect {label} {start + values.argmax()} first. This does not identify a layer."
        )
    if dest is not None:
        image = render(samples, values, (r, c), direction)
        with dest.open("xb") as f:
            image.save(f, format="PNG")
        print(f"Wrote CT sections to {dest}")
    return edges


def render(samples, values, at, direction):
    """Show unannotated CT at depth zero, with margin ticks for the proposed sheet."""
    from PIL import Image, ImageDraw, ImageFont

    r, c = at
    horiz = direction in ("right", "left")
    label, start, travel, base = (
        ("Row", r, "column", c) if horiz else ("Column", c, "row", r)
    )
    first, last = base, base + 79
    if direction in ("left", "up"):
        first, last = last, first
    paper = "#101d29"
    white = "#eef4f5"
    teal = "#63e1c6"
    gold = "#ffcc7b"
    pale = "#b9cdd9"
    im = Image.new("RGB", (1080, 842), paper)
    draw = ImageDraw.Draw(im)

    def text(x, y, t, size=18, color=white):
        draw.text((x, y), t, fill=color, font=ImageFont.load_default(size=size))

    text(60, 19, "Bridge  /  CT along the proposed sheet", 28)
    text(
        60,
        60,
        f"Travel {direction}     |     {travel} {first} to {last}     |     strongest drift in each third",
        18,
        pale,
    )
    text(60, 95, "Near", 17, gold)
    text(150, 95, "Proposed surface at depth 0", 17, teal)
    text(969, 95, "Far", 17, gold)
    for a, b, color in [(60, 140, gold), (140, 940, teal), (940, 1020, gold)]:
        draw.rectangle((a, 121, b - 1, 125), color)
    lo, hi = np.percentile(samples, [1, 99.5])
    for i, part in enumerate(np.array_split(np.arange(80), 3)):
        row = part[np.argmax(values[part])]
        top = 167 + i * 211
        text(60, top - 31, f"{label} {start + row}", 19)
        text(762, top - 31, f"Local phase drift    {values[row]:.1f} voxels", 17, pale)
        plane = np.clip((samples[row].T - lo) * 255 / max(hi - lo, 1e-9), 0, 255)
        image = Image.fromarray(plane.astype("u1")).resize(
            (960, 148), Image.Resampling.BILINEAR
        )
        im.paste(image, (60, top))
        for x in (140, 940):
            draw.line((x, top - 5, x, top + 152), gold, 1)
        for j, val in enumerate(("-18", "0", "+18")):
            y = top + 2 + j * 72
            text(14, y - 11, val, 16, teal if val == "0" else pale)
        for x, sign in ((60, -1), (1019, 1)):
            draw.polygon(
                [(x, top + 74), (x + sign * 13, top + 68), (x + sign * 13, top + 80)],
                teal,
            )
    text(
        60,
        769,
        "Depth is in CT voxels along each local normal. Gold lines bound the new trace.",
        18,
    )
    text(
        60,
        800,
        "Inspect adjacent sections before accepting. Phase drift cannot confirm sheet identity.",
        17,
        pale,
    )
    return im


def balance(proposal, known, target, edges, direction, *, extra=None):
    """Return a new bridge with a bounded normal step supported by both ends."""
    from scipy.ndimage import gaussian_filter

    from .extend import outward
    from .flow import axes

    if edges.shape != (80, 81) or not np.isfinite(edges).all():
        raise ValueError("Expected 81 finite edge shifts on each bridge line")
    # Use the same float32 phase handoff as the offline experiment.
    g = edges.astype("f4").astype(float)
    forward = np.cumsum(g, axis=1)[:, :-1]
    backward = forward - g.sum(1)[:, None]
    a, b = (gaussian_filter(x, (4, 2)) for x in (forward, backward))
    common = np.maximum(np.minimum(a, b), 0) + np.minimum(np.maximum(a, b), 0)
    j = np.arange(1, 81)
    taper = np.minimum(1, np.minimum(j, 81 - j) / 6)
    step = np.clip(0.5 * common, -5, 5) * taper
    if extra is not None:
        if (
            extra.shape != (80, 80)
            or not np.isfinite(extra).all()
            or np.max(abs(extra)) > 1.5
        ):
            raise ValueError("Expected bounded 80 x 80 transverse corrections")
        step += extra
    delta = np.zeros(target.shape)
    outward(delta, direction)[outward(target, direction)] = step.ravel()
    out = np.array(proposal, dtype=float, copy=True)
    domain = known | target
    normals = axes(np.where(domain[..., None], out, -1.0), domain)[target[domain]]
    out[target] += delta[target, None] * normals
    return out
