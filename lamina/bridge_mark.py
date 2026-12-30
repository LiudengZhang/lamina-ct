"""Inspect a fitted 80-cell bridge and apply one verified normal depth."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt

from . import cli, flow, sections
from .chunks import add_chunk_option, open_ct
from .extend import DIRECTIONS, outward, select
from .guidance import LIMIT
from .repair import classify
from .support import _sample, support, warn_support


def observe(samples):
    """Choose before seeing any answer. Coordinates follow the travel direction."""
    _, drift = sections.drift(sections.phase_paths(samples).sum(1))
    x = samples[:, 8:-8, 2:-2]
    lo, hi = np.percentile(samples, [5, 95])
    # Require local contrast and at least half the samples nonzero.
    visible = (np.ptp(x, axis=2) > 0.2 * (hi - lo)) & (
        np.count_nonzero(x, axis=2) >= 17
    )
    row = int(drift.argmax())
    i, j = np.indices((80, 80))
    dist = (i - row) ** 2 + (j - 40) ** 2
    ok = visible & (dist <= 12**2)
    near = (
        list(
            map(int, np.unravel_index(np.where(ok, dist, 100000).argmin(), dist.shape))
        )
        if ok.any()
        else [-1, -1]
    )
    sites = np.array([[40, 40], [row, 40], near])
    return {
        "sites": sites,
        "drift": drift,
        "visible": visible,
        "rays": x[sites[:, 0], sites[:, 1]],
        "floor": float(lo + 0.15 * (hi - lo)),
    }


def permitted(obs, idx, depth):
    i, j = obs["sites"][idx]
    if (
        i < 0
        or not obs["visible"][i, j]
        or not np.isfinite(depth)
        or abs(depth) > LIMIT
    ):
        return False
    ray = obs["rays"][idx]
    return bool(np.max(ray[np.abs(np.arange(-16, 17) - depth) <= 2]) > obs["floor"])


def move(obs, idx, depth, *, bounded=True):
    """Gaussian falloff with fixed strip boundaries, no shift on black traces."""
    if not permitted(obs, idx, depth):
        raise ValueError(
            "Unsupported depth or no nearby CT signal. Keep the original fit."
        )
    i, j = obs["sites"][idx]
    r, c = np.indices((80, 80))
    sigma = 4 + 5 * min(1, obs["drift"][i] / 16) if bounded else 9
    weight = np.exp(-((r - i) ** 2 + (c - j) ** 2) / (2 * sigma**2))
    weight *= np.minimum(1, np.minimum(c + 1, 80 - c) / 14)
    support = obs["visible"]
    if not support.all():
        margin = distance_transform_edt(support)
        weight *= np.minimum(1, margin / min(4, margin[i, j]))
    return depth * weight


def apply(q, k, t, direction, field):
    delta = np.zeros(t.shape)
    outward(delta, direction)[outward(t, direction)] = field.ravel()
    normals = flow.axes(q, k | t)[t[k | t]]
    out = q.copy()
    out[t] += delta[t, None] * normals
    return out


def render(samples, site, location, direction, token):
    """Two unpainted CT planes with the same depth ticks and shared probe."""
    from PIL import Image, ImageDraw, ImageFont

    i, j = site
    limit = (samples.shape[-1] - 5) // 2
    r, c = location
    height = 7 * (2 * limit + 1)
    extra = height - 231
    im = Image.new("RGB", (1110, 808 + 2 * extra), "#10212c")
    draw = ImageDraw.Draw(im)

    def label(x, y, text, size=18, color="#f8fafc"):
        draw.text((x, y), text, font=ImageFont.load_default(size=size), fill=color)

    gold = "#ffca71"
    mint = "#74e4cd"
    label(70, 18, f"One depth check    /    Row {r}    Column {c}", 27)
    label(
        70,
        61,
        "Gold ticks locate the same point. Edit within ±24 only. Gray depths show context."
        if limit > 24
        else "Gold ticks locate the same point in both views. Read the signed depth at the margin.",
        18,
        mint,
    )
    lo, hi = np.percentile(samples, [1, 99.5])
    for y, plane, col, title in [
        (124, samples[i], j + 8, f"Along the bridge    /    {direction}"),
        (
            470 + extra,
            samples[:, j + 8],
            i,
            "Across the bridge    /    increasing "
            + ("rows" if direction in ("left", "right") else "columns"),
        ),
    ]:
        label(70, y - 33, title)
        xy = np.clip((plane[:, 2:-2].T - lo) * 255 / max(hi - lo, 1e-8), 0, 255)
        im.paste(
            Image.fromarray(xy.astype("u1")).resize(
                (960, height), Image.Resampling.BILINEAR
            ),
            (70, y),
        )
        mid = 70 + int(960 * (col + 0.5) / len(plane))
        for side in [y - 1, y + height]:
            sign = -1 if side < y else 1
            draw.polygon(
                [(mid, side), (mid - 6, side + sign * 10), (mid + 6, side + sign * 10)],
                gold,
            )
        for d in range(-limit, limit + 1, 4):
            top = y + int(height * (limit + d + 0.5) / (2 * limit + 1))
            for x in (26, 1040):
                label(
                    x,
                    top - 9,
                    f"{d:+}" if d else "0",
                    16,
                    "#94a3b8"
                    if abs(d) > 24
                    else mint
                    if d == 0
                    else gold
                    if abs(d) > 16
                    else "#f8fafc",
                )
    label(
        70,
        383 + extra,
        f"View ID    {token}        |        0 is the fitted surface. Positive depth runs down.",
        19,
        gold,
    )
    label(
        70,
        742 + 2 * extra,
        "Only apply a depth if the same sheet is clear in both views. Otherwise keep the original.",
        18,
    )
    label(
        70,
        772 + 2 * extra,
        "Depth in selected-level voxels. Inspect adjacent CT before accepting any copy.",
        17,
        mint,
    )
    return im


def run(args):
    dest = args.view or args.out
    if (
        dest.exists()
        or dest.is_symlink()
        or any(
            root.resolve() in dest.resolve().parents
            for root in (args.sheet, args.volume)
        )
    ):
        raise ValueError("Choose a new output outside the input directories")
    xyz, meta, mask = cli._sheet(args.sheet)
    r, c = args.at
    if min(r, c) < 0 or r + 80 > xyz.shape[0] or c + 80 > xyz.shape[1]:
        raise ValueError("The full 80-cell target must fit")
    top, left = max(0, r - 48), max(0, c - 48)
    roi = np.s_[top : r + 128, left : c + 128]
    area = np.s_[r - top : r - top + 80, c - left : c - left + 80]
    local = xyz[roi].copy()
    flag = None if mask is None else mask[roi].copy()
    if not classify(local, flag)[0][area].all():
        raise ValueError("Supply a completed bridge with all 6400 cells valid")
    local[area] = -1
    if flag is not None:
        flag[area] = 0
    k, t = select(
        local,
        flag,
        (r - top, c - left),
        args.direction,
        80,
        40,
        bridge=True,
        quiet=True,
    )
    scale = 2**args.level
    off = (scale - 1) / 2
    q = np.full(local.shape, -1.0, float)
    q[k | t] = (xyz[roi][k | t].astype(float) - off) / scale
    ct = open_ct(args)
    if ct.ndim != 3 or ct.dtype.kind not in "uif" or min(args.origin) < 0:
        raise ValueError("Expected numeric ZYX CT and nonnegative origin")
    origin = np.array(args.origin)
    cli._check_xyz(q[k | t], origin, ct.shape, "Bridge")
    report, raw = _sample(q, k, t, ct, origin)
    samples = sections.lines(raw, k, t, args.direction)
    obs = observe(samples)
    i, j = obs["sites"][2]
    if i < 0:
        raise ValueError("No nearby CT contrast. Leave this bridge under review.")
    spot = np.zeros_like(t)
    aligned = outward(spot, args.direction)
    idx = np.argwhere(outward(t, args.direction))[80 * i + j]
    aligned[tuple(idx)] = True
    location = list(map(int, np.argwhere(spot)[0] + [top, left]))
    key = hashlib.sha256(
        str((args.at, args.direction, args.level, args.origin, location)).encode()
    )
    key.update(q[k | t].astype("<f8").tobytes())
    key.update(samples.astype("<f4").tobytes())
    token = key.hexdigest()[:16]
    print(
        f"Review row {location[0]} column {location[1]}. View ID {token}. {report['black']} all-zero profiles. Check both strips."
    )
    if args.view:
        im = render(samples, (i, j), location, args.direction, token)
        with dest.open("xb") as f:
            im.save(f, format="PNG")
        return
    if args.apply[0] != token:
        raise ValueError("View ID mismatch. Inspect a fresh view of this bridge.")
    depth = int(args.apply[1])
    field = move(obs, 2, depth)
    updated = apply(q, k, t, args.direction, field)
    cli._check_xyz(updated[t], origin, ct.shape, "Adjusted bridge")
    warn_support(support(updated, k, t, ct, origin), [top, left], "adjusted bridge")
    changed = t & (updated != q).any(axis=2)
    xyz[roi][changed] = updated[changed] * scale + off
    meta["lamina_bridge_mark"] = {
        "view": token,
        "row": location[0],
        "col": location[1],
        "depth": depth,
        "level": args.level,
        "at": args.at,
        "direction": args.direction,
    }
    cli._write(dest, xyz, meta, mask, source=args.sheet, keep_ink=args.keep_ink)
    print("Saved a separate mesh. Check the corrected region before reuse.")


def main(argv=None):
    from .channels import add_ink_option

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sheet", type=Path, required=True)
    ap.add_argument("--volume", type=Path, required=True)
    ap.add_argument("--level", type=int, choices=range(5), default=0)
    ap.add_argument("--origin", type=int, nargs=3, default=[0, 0, 0])
    ap.add_argument("--at", type=int, nargs=2, required=True, metavar=("ROW", "COL"))
    ap.add_argument("--direction", choices=DIRECTIONS, required=True)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--view", type=Path, help="New two-plane PNG")
    mode.add_argument("--apply", nargs=2, metavar=("VIEW_ID", "DEPTH"))
    ap.add_argument("--out", type=Path)
    add_chunk_option(ap)
    add_ink_option(ap)
    args = ap.parse_args(argv)
    if args.view and (args.view.suffix.lower() != ".png" or args.out or args.keep_ink):
        ap.error("For a view, use a new PNG without --out or --keep-ink")
    if args.apply and not args.out:
        ap.error("Use --out with --apply")
    try:
        run(args)
    except (ValueError, OSError, KeyError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
