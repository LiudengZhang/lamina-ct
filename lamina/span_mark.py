"""Inspect one CT site on a completed two-strip span and optionally adjust its depth."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter

from . import bends, bridge_mark, cli, flow, span, tiles
from .chunks import add_chunk_option
from .repair import classify
from .support import support, warn_support

BORDER = np.minimum(np.arange(1, 161), np.arange(160, 0, -1))[None, :]
WIDTHS = {"round": (12, 12), "along": (8, 24), "small": (6, 6)}


def sample(q, k, s, volume, origin, vertical, *, wide=False):
    """Keep the native normal sign. Only reorder rays for display and selection."""
    a = k | s
    ns = flow.axes(q, a)
    radius = 34 if wide else 18
    rays = tiles.profiles(
        volume, np.asarray(origin), q[a], ns, np.arange(-radius, radius + 1)
    )
    if not np.isfinite(rays).all():
        raise ValueError("Non-finite CT at this span")
    if vertical:
        samples = rays.reshape(200, 160, -1).transpose(1, 0, 2)
    else:
        samples = rays.reshape(160, 200, -1)
    return samples, ns[s[a]]


def observe(samples):
    """Find weak agreement with the two approved strips, then seek nearby contrast."""
    if samples.shape != (160, 200, 37):
        raise ValueError("Expected two 20-cell strips and one 160-cell span")
    anchors = np.concatenate((samples[:, :20], samples[:, -20:]), axis=1)
    z = anchors.reshape(-1, 37).mean(0)[10:27]
    x = samples[:, 20:-20]
    y = x[:, :, 10:27].astype(float)
    agreement = ((y - y.mean(-1, keepdims=True)) @ (z - z.mean())) / (1 + y.std(-1))
    v = -gaussian_filter(agreement, 8)
    risk = (v - v.min()) * np.minimum(1, BORDER / 18)
    i, j = np.unravel_index(risk.argmax(), risk.shape)
    lo, hi = np.percentile(samples, [5, 95])
    rays = x[:, :, 2:-2]
    visible = (np.ptp(rays, axis=2) > 0.2 * (hi - lo)) & (
        np.count_nonzero(rays, axis=2) >= 17
    )
    r, c = np.indices(risk.shape)
    dist = (r - i) ** 2 + (c - j) ** 2
    ok = visible & (dist <= 12**2) & (BORDER >= 14)
    near = (
        np.unravel_index(np.where(ok, dist, 100000).argmin(), dist.shape)
        if ok.any() and risk.max() > 0
        else (-1, -1)
    )
    sites = np.array([(80, 80), (i, j), near])
    return {
        "agreement": agreement,
        "sites": sites,
        "visible": visible,
        "rays": rays[sites[:, 0], sites[:, 1]],
        "floor": float(lo + 0.15 * (hi - lo)),
        "contrast": float(hi - lo),
        "target": x,
    }


def choose_width(obs, idx, depth, *, gain_only=False):
    """Keep small edits local. Expand only from a dim layer toward stronger CT."""
    i, j = obs["sites"][idx]
    box = obs["target"][max(i - 4, 0) : i + 5, max(j - 4, 0) : j + 5]
    center = box[:, :, 16:21].mean()
    if not gain_only and (abs(depth) < 8 or center > obs["floor"]):
        return "small"
    gain = box[:, :, 16 + depth : 21 + depth].mean() - center
    return "along" if gain >= 0.20 * obs["contrast"] else "small"


def move(obs, idx, depth, mode="guarded"):
    if not isinstance(depth, (int, np.integer)) or not bridge_mark.permitted(
        obs, idx, depth
    ):
        raise ValueError(
            "Unsupported depth or insufficient CT signal. Keep the original."
        )
    width = (
        choose_width(obs, idx, depth, gain_only=mode == "gain")
        if mode in ("guarded", "gain")
        else mode
    )
    h, w = WIDTHS[width]
    i, j = obs["sites"][idx]
    r, c = np.indices((160, 160))
    d = ((r - i) / h) ** 2 + ((c - j) / w) ** 2
    return falloff(obs, i, j, d, depth)


def falloff(obs, i, j, d, depth):
    weight = np.where(d <= 16, np.exp(-0.5 * d), 0) * np.minimum(1, BORDER / 14)
    if not obs["visible"].all():
        margin = distance_transform_edt(obs["visible"])
        weight *= np.minimum(1, margin / min(4, margin[i, j]))
    return depth * weight


def supports_spread(samples, obs, field):
    """Compare the requested shift with no shift and its mirror along the same rays."""
    ref = (
        np.concatenate((samples[:, :20], samples[:, -20:]), axis=1)
        .reshape(-1, 69)
        .mean(0)[26:43]
    )
    x = samples[:, 20:-20]
    r, c = np.nonzero(field)
    w = np.abs(field[r, c])
    step = np.rint(field[r, c]).astype(int)

    def shifted(offset):
        y = x[r[:, None], c[:, None], 34 + offset[:, None] + np.arange(-8, 9)].astype(
            float
        )
        return ((y - y.mean(-1, keepdims=True)) @ (ref - ref.mean())) / (1 + y.std(-1))

    proposed = shifted(step)
    original = obs["agreement"][r, c]
    return bool(
        np.average(proposed > original, weights=w) >= 0.60
        and np.average(proposed, weights=w)
        > max(np.average(original, weights=w), np.average(shifted(-step), weights=w))
    )


def wide_field(samples, obs, depth, *, mode="checked"):
    """For a distant mark, follow the slope of the band of weak CT agreement."""
    if (
        samples.shape != (160, 200, 69)
        or not isinstance(depth, (int, np.integer))
        or not 16 < abs(depth) <= 24
    ):
        raise ValueError(
            "Expected a wide view and a depth of 17 to 24 voxels on either side"
        )
    i, j = obs["sites"][2]
    if i < 0 or not obs["visible"][i, j]:
        raise ValueError("No site with sufficient CT contrast")
    ray = samples[i, j + 20]
    if ray[33 + depth : 36 + depth].max() <= obs["floor"]:
        raise ValueError("No CT signal within one voxel of the requested depth")
    r, c = np.indices((160, 160))
    r -= i
    c -= j
    g = gaussian_filter(obs["agreement"], 4)
    kernel = np.exp(-0.5 * ((r / 16) ** 2 + (c / 30) ** 2))
    if mode != "open" and (
        i < 10 or i >= 150 or kernel[g < 0].sum() <= 0.5 * kernel.sum()
    ):
        raise ValueError(
            "Insufficient surrounding disagreement to justify a distant correction"
        )
    weights = kernel * np.maximum(0, -g)
    slope = np.clip(
        (weights * r * c).sum() / max(1, (weights * c * c).sum()), -0.5, 0.5
    )
    if mode == "straight":
        slope = 0.0
    d = ((r - slope * c) / 10) ** 2 + (c / 30) ** 2
    field = falloff(obs, i, j, d, depth)
    # A single bright voxel on an otherwise flat set of rays is not enough
    # to propagate a distant response across a large patch.
    patch = samples[max(0, i - 4) : i + 5, j + 16 : j + 25, 32 + depth : 37 + depth]
    flat = np.median(np.ptp(patch, axis=2)) <= 0.05 * obs["contrast"]
    if mode == "checked" and (flat or not supports_spread(samples, obs, field)):
        return falloff(obs, i, j, (r * r + c * c) / 36, depth), None
    return field, float(slope)


def adjust(points, normals, field, vertical):
    delta = field.T if vertical else field
    return points + normals * delta.reshape(-1, 1)


def partial_visibility(obs):
    # A probe needs 17/33 samples. Neighbors can end partway through
    # the scan mask. Allow a quarter profile only for local propagation.
    rays = obs["target"][:, :, 2:-2]
    return (np.count_nonzero(rays, axis=2) >= 9) & (
        np.ptp(rays, axis=2) > 0.2 * obs["contrast"]
    )


def bend_guard(q, k, s, normals, obs, depth, field, vertical, factor):
    """Retry a creased edit locally, preserving the reviewed site and depth."""
    offset = (factor - 1) / 2

    def sharp(points):
        # Test both diagonals on the actual level-zero float32 storage grid.
        saved = (q * factor + offset).astype("f4")
        saved[s] = points * factor + offset
        return set(map(tuple, bends.cells(saved, k | s, s)))

    pts = q[s]
    original = sharp(pts)
    added = sharp(adjust(pts, normals, field, vertical)) - original
    if not added:
        return field, 0

    partial = partial_visibility(obs)
    i, j = obs["sites"][2]
    r, c = np.indices(partial.shape)
    d = ((r - i) ** 2 + (c - j) ** 2) / 36
    local = falloff({"visible": partial}, i, j, d, depth)
    if (
        local[i, j] != field[i, j]
        or sharp(adjust(pts, normals, local, vertical)) - original
    ):
        return field, len(added)
    return local, len(added)


def spread_radius(samples, obs, depth):
    """Select a radius only for a previously accepted six-cell round edit."""
    if depth == 0 or abs(depth) > 12:
        return 6
    i, j = obs["sites"][2]
    r, c = np.indices(obs["visible"].shape)
    d = (r - i) ** 2 + (c - j) ** 2
    y = obs["target"][(d <= 12**2) & obs["visible"]]

    def level(z):
        return y[:, 16 + z : 21 + z].mean(dtype=float)

    brighter = level(depth) - level(0) >= 0.05 * obs["contrast"]
    if abs(depth) <= 6:
        return 6 if brighter and level(depth) > level(-depth) else 3
    if not brighter:
        return 6

    # Check the proposed taper against the measured profile of the two strips.
    field = falloff(obs, i, j, d / 144, depth)
    ref = (
        np.concatenate((samples[:, :20], samples[:, -20:]), axis=1)
        .reshape(-1, 69)
        .mean(0)[26:43]
    )
    ref = ref - ref.mean()
    r, c = np.nonzero(field)
    w = abs(field[r, c])
    center = 34 + np.rint(field[r, c]).astype(int)
    trace = samples[
        r[:, None], c[:, None] + 20, center[:, None] + np.arange(-8, 9)
    ].astype(float)
    post = ((trace - trace.mean(-1, keepdims=True)) @ ref) / (1 + trace.std(-1))
    gain = post - obs["agreement"][r, c]
    scale = np.linalg.norm(ref) * np.sqrt(17)
    if (
        np.average(gain > 0, weights=w) > 0.5
        and np.average(gain, weights=w) > 0.10 * scale
    ):
        return 12
    return 6


def rescale(q, k, s, normals, obs, raw, depth, field, vertical, factor):
    """Preserve the original spread whenever the new one could introduce bends."""
    if abs(depth) > 12 or choose_width(obs, 2, depth) != "small":
        return field, None
    radius = spread_radius(raw, obs, depth)
    if radius == 6:
        return field, None
    i, j = obs["sites"][2]
    r, c = np.indices(obs["visible"].shape)
    candidate = falloff(obs, i, j, ((r - i) ** 2 + (c - j) ** 2) / radius**2, depth)
    _, count = bend_guard(q, k, s, normals, obs, depth, candidate, vertical, factor)
    if count or candidate[i, j] != depth:
        return field, None
    return candidate, radius


def select(xyz, mask, at):
    r, c = at
    if min(r, c) < 20 or r + 180 > xyz.shape[0] or c + 180 > xyz.shape[1]:
        raise ValueError("Need a full 20-cell band around the completed span")
    roi = np.s_[r - 20 : r + 180, c - 20 : c + 180]
    local = xyz[roi].copy()
    flag = None if mask is None else mask[roi].copy()
    area = np.s_[20:-20, 20:-20]
    if not classify(local, flag)[0][area].all():
        raise ValueError("Target must be fully populated")
    local[area] = -1
    if flag is not None:
        flag[area] = 0
    k, s = span.select(local, flag, (20, 20))
    if k.sum() != 6400:
        raise ValueError("Expected exactly two opposing 20 x 160 strips")
    return roi, k, s, bool(k[0, 20])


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
    roi, k, s, vertical = select(xyz, mask, args.at)
    a = k | s
    ct, origin, factor, offset, points = cli._approved_ct(args, xyz[roi][a])
    q = np.full((200, 200, 3), -1.0)
    q[a] = points
    samples, normals = sample(q, k, s, ct, origin, vertical, wide=args.wide)
    # The outer planes must never influence site selection or old depth edits.
    obs = observe(samples[:, :, 16:-16] if args.wide else samples)
    i, j = map(int, obs["sites"][2])
    if i < 0:
        raise ValueError("No nearby contrast. Keep the original span under review.")
    r, c = args.at
    location = [r + j, c + i] if vertical else [r + i, c + j]
    direction = "down" if vertical else "right"
    key = hashlib.sha256(
        str(
            (
                "span-wide-v1" if args.wide else "span-v1",
                args.at,
                direction,
                args.level,
                args.origin,
                location,
            )
        ).encode()
    )
    key.update(points.astype("<f8").tobytes())
    key.update(samples.astype("<f4").tobytes())
    token = key.hexdigest()[:16]
    print(
        f"Review row {location[0]} column {location[1]}. View ID {token}. Check both views."
    )
    if args.view:
        im = bridge_mark.render(samples[:, 12:-12], (i, j), location, direction, token)
        with dest.open("xb") as f:
            im.save(f, format="PNG")
        return
    if args.apply[0] != token:
        raise ValueError("View ID mismatch. Inspect a fresh view.")
    depth = int(args.apply[1])
    slope = None
    if args.wide and abs(depth) > 16:
        field, slope = wide_field(samples, obs, depth)
        if slope is None:
            print(
                "Weak directional evidence. Kept the correction local. Check the intended layer."
            )
    else:
        field = move(obs, 2, depth)
    count = 0
    if args.bend_guard:
        candidate, count = bend_guard(
            q, k, s, normals, obs, depth, field, vertical, factor
        )
        retry = candidate is not field
        if retry:
            field = candidate
            partial = int(((abs(field) >= 1) & ~obs["visible"]).sum())
            print(
                f"Local spread avoided {count} new sharp quads. "
                f"{partial} partially visible points moved at least one voxel. Check in CT."
            )
        elif count:
            print(
                f"Local retry unsafe. Original spread retained with {count} new sharp quads. Inspect before use."
            )
    radius = None
    if args.adaptive_spread:
        guard_moves = int((abs(field) >= 1).sum())
    if args.adaptive_spread and not count:
        field, radius = rescale(
            q, k, s, normals, obs, samples, depth, field, vertical, factor
        )
        if radius is not None:
            print(
                f"Adjusted spread to a {radius}-cell Gaussian. Inspect both CT views before using the copy."
            )
    updated = adjust(q[s], normals, field, vertical)
    cli._check_xyz(updated, origin, ct.shape, "Adjusted span")
    changed = s.copy()
    changed[s] = (updated != q[s]).any(axis=1)
    xyz[roi][changed] = updated[changed[s]] * factor + offset
    final = q.copy()
    final[s] = updated
    warn_support(
        support(final, k, s, ct, origin), np.asarray(args.at) - 20, "adjusted span"
    )
    bends.warn(xyz[roi], a, np.asarray(args.at) - 20, touching=s)
    meta["lamina_span_mark"] = {
        "view": token,
        "row": location[0],
        "col": location[1],
        "depth": depth,
        "level": args.level,
        "at": args.at,
        "direction": direction,
        "width": ("tilted" if slope is not None else "small")
        if abs(depth) > 16
        else choose_width(obs, 2, depth),
    }
    if args.wide:
        meta["lamina_span_mark"].update(limit=24, slope=slope)
    if args.bend_guard:
        meta["lamina_span_mark"].update(
            bend_guard=True, initial_new_quads=count, local_retry=retry
        )
        if retry:
            meta["lamina_span_mark"].update(
                width="small", slope=None, partial_ge_one=partial
            )
    if args.adaptive_spread:
        moves = int((abs(field) >= 1).sum())
        print(
            f"Points displaced by at least one voxel before rounding: {moves} "
            f"({guard_moves} with bend protection alone)."
        )
        meta["lamina_span_mark"].update(
            adaptive_spread=True,
            radius_override=radius,
            guard_moves_ge_one=guard_moves,
            moves_ge_one=moves,
        )
        if radius is not None:
            meta["lamina_span_mark"].update(width="round" if radius == 12 else "tight")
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
    ap.add_argument(
        "--wide",
        action="store_true",
        help="Show ±32 voxels. Allow edits up to ±24 with supporting CT.",
    )
    ap.add_argument(
        "--bend-guard",
        action="store_true",
        help="On apply, retry new sharp bends locally using partial CT profiles.",
    )
    ap.add_argument(
        "--adaptive-spread",
        action="store_true",
        help="With --wide --apply, adapt local spread to CT evidence. Includes --bend-guard.",
    )
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--view", type=Path, help="New two-plane PNG")
    mode.add_argument("--apply", nargs=2, metavar=("VIEW_ID", "DEPTH"))
    ap.add_argument("--out", type=Path)
    add_chunk_option(ap)
    add_ink_option(ap)
    args = ap.parse_args(argv)
    if args.adaptive_spread:
        if not args.wide or not args.apply:
            ap.error("Use --adaptive-spread with --wide --apply")
        args.bend_guard = True
    if args.bend_guard and args.view:
        ap.error("Use --bend-guard with --apply")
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
