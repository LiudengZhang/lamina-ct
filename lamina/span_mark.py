"""Inspect one CT site on a completed two-strip span and optionally adjust its depth."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter

from . import bridge_mark, cli, flow, span, tiles
from .repair import classify

BORDER = np.minimum(np.arange(1, 161), np.arange(160, 0, -1))[None, :]
WIDTHS = {"round": (12, 12), "along": (8, 24), "small": (6, 6)}


def sample(q, k, s, volume, origin, vertical):
    """Keep the native normal sign. Only reorder rays for display and selection."""
    a = k | s
    ns = flow.axes(q, a)
    rays = tiles.profiles(volume, np.asarray(origin), q[a], ns, np.arange(-18, 19))
    if not np.isfinite(rays).all():
        raise ValueError("Non-finite CT at this span")
    if vertical:
        samples = rays.reshape(200, 160, 37).transpose(1, 0, 2)
    else:
        samples = rays.reshape(160, 200, 37)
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
    weight = np.where(d <= 16, np.exp(-0.5 * d), 0) * np.minimum(1, BORDER / 14)
    if not obs["visible"].all():
        margin = distance_transform_edt(obs["visible"])
        weight *= np.minimum(1, margin / min(4, margin[i, j]))
    return depth * weight


def adjust(points, normals, field, vertical):
    delta = field.T if vertical else field
    return points + normals * delta.reshape(-1, 1)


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
    samples, normals = sample(q, k, s, ct, origin, vertical)
    obs = observe(samples)
    i, j = map(int, obs["sites"][2])
    if i < 0:
        raise ValueError("No nearby contrast. Keep the original span under review.")
    r, c = args.at
    location = [r + j, c + i] if vertical else [r + i, c + j]
    direction = "down" if vertical else "right"
    key = hashlib.sha256(
        str(("span-v1", args.at, direction, args.level, args.origin, location)).encode()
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
    field = move(obs, 2, depth)
    updated = adjust(q[s], normals, field, vertical)
    cli._check_xyz(updated, origin, ct.shape, "Adjusted span")
    changed = s.copy()
    changed[s] = (updated != q[s]).any(axis=1)
    xyz[roi][changed] = updated[changed[s]] * factor + offset
    meta["lamina_span_mark"] = {
        "view": token,
        "row": location[0],
        "col": location[1],
        "depth": depth,
        "level": args.level,
        "at": args.at,
        "direction": direction,
        "width": choose_width(obs, 2, depth),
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
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--view", type=Path, help="New two-plane PNG")
    mode.add_argument("--apply", nargs=2, metavar=("VIEW_ID", "DEPTH"))
    ap.add_argument("--out", type=Path)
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
