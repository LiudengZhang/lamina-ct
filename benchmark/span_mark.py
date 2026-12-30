"""Replay a single simulated depth on two-strip spans, including unserved requests."""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

from lamina import bridge_mark, span
from lamina import span_mark as sm

from . import context_replay as cr
from . import span_sparse as sp
from .context_other import other
from .edge_fit import EdgeVolume
from .review_budget import evaluate, intersect, largest

PLAN = json.loads(Path(__file__).with_suffix(".json").read_text())
TABLE = cr.ROOT / "results/span_mark.csv"
METHODS = {
    "center": (0, "round"),
    "raw": (1, "round"),
    "near": (2, "round"),
    "along": (2, "along"),
    "gain": (2, "gain"),
    "guarded": (2, "guarded"),
}


def cases(mesh):
    for group in ("control", "development", "later"):
        for case, d in sp.inputs(group, mesh):
            if "between" not in case["name"]:
                continue
            p, n, k, s, _ = cr.unpack(case, d)
            yield case, "horizontal", p, n, k, s, d.get("Span")
    for data, expected in zip(
        other(mesh, mark_pair=True), PLAN["window_sha256"], strict=True
    ):
        case, p, n, k, s, _ = data
        if case["xyz_sha256"] != expected:
            raise ValueError("Changed draw")
        for axis in PLAN["axes"]:
            yield case, axis, p, n, k if axis == "horizontal" else k.T, s, None


def fit(case, anchors, k, s, cache):
    seed = np.full((*k.shape, 3), -1.0)
    seed[k] = anchors.astype("f4")
    vol = EdgeVolume(cache, key=case.get("ct"))
    start = time.process_time()
    q = span.trace(seed, k, s, vol)
    cpu = time.process_time() - start - vol.read_cpu
    np.testing.assert_array_equal(q[~s], seed[~s])
    print(case["name"], "fit CPU", round(cpu, 3), vol.digest.hexdigest(), flush=True)
    return q[s]


def reopen(x, factor):
    offset = (factor - 1) / 2
    return (
        (x.astype(float) * factor + offset).astype("f4").astype(float) - offset
    ) / factor


def prepare(anchors, proposal, k, s, vertical, factor, vol):
    q = np.full((*k.shape, 3), -1.0)
    q[k] = reopen(anchors, factor)
    q[s] = reopen(proposal, factor)
    samples, normals = sm.sample(q, k, s, vol, (0, 0, 0), vertical)
    obs = sm.observe(samples)
    return q, normals, obs


def diagnose_miss(p, domain, points, normals, site, vol, floor):
    """Post hoc only. Sample the whole extended ray before consulting the reference."""
    from lamina import tiles

    steps = np.arange(-26, 27)
    ray = tiles.profiles(vol, np.zeros(3), points[[site]], normals[[site]], steps)[0]
    # The existing intersection routine bounds the line parameter by 16.
    # Scaling its direction by four checks up to 64 voxels on either side.
    distance = 4 * intersect(p, domain, points[site], 4 * normals[site])
    print("Diagnostic only. Crossing at", round(float(distance), 2), flush=True)
    if abs(distance) <= 24:
        near = ray[np.abs(steps - np.rint(distance)) <= 2]
        print(
            "Peak near rounded crossing",
            round(float(near.max()), 2),
            "floor",
            round(floor, 2),
            flush=True,
        )


def common_grid(s, locations, vertical):
    """Remove every proposed mark exactly once, even if no depth is available."""
    idxs = np.arange(s.sum()).reshape(160, 160)
    if vertical:
        idxs = idxs.T
    sites = [int(idxs[i, j]) if i >= 0 else -1 for i, j in locations]
    grid = s.copy()
    for site in set(sites) - {-1}:
        grid[tuple(np.argwhere(s)[site])] = False
    return grid, sites


def trials(case, axis, p, n, k, s, proposal, cache, diagnose=False):
    vertical = axis == "vertical"
    factor = 2 ** int(case.get("ct", "0").split("/")[-1])
    vol = EdgeVolume(cache, key=case.get("ct"))
    start = time.process_time()
    q, normals, obs = prepare(p[k], proposal, k, s, vertical, factor, vol)
    cpu = time.process_time() - start - vol.read_cpu
    print(
        case["name"],
        axis,
        "inspect CPU",
        round(cpu, 4),
        vol.digest.hexdigest(),
        flush=True,
    )
    # Freeze the union of all requested points before consulting hidden triangles.
    grid, sites = common_grid(s, obs["sites"], vertical)
    total = int(grid.sum())
    pts = q[s]
    hits = {
        site: np.rint(intersect(p, k | s, pts[site], normals[site]))
        for site in set(sites) - {-1}
    }
    if diagnose and sites[2] >= 0 and not np.isfinite(hits[sites[2]]):
        diagnose_miss(p, k | s, pts, normals, sites[2], vol, obs["floor"])
    ref = p.astype("f4")

    def score(x):
        surface = np.full_like(ref, -1)
        surface[k] = ref[k]
        surface[s] = reopen(x, factor)
        return evaluate(ref, n, surface, k, s, grid, case["spacing_vox"])

    base = score(pts)
    bad0 = base[0]
    results = {}
    for method, (idx, mode) in METHODS.items():
        site = sites[idx]
        hit = hits.get(site, np.nan)
        for offset in PLAN["offsets"]:
            result = base
            width = "-"
            z = hit + offset
            if site < 0:
                status = "no_site"
            elif not np.isfinite(hit):
                status = "no_hit"
            elif offset == 0 and not bridge_mark.permitted(obs, idx, hit):
                status = "dark"
            elif abs(z) > 16:
                status = "range"
            elif not bridge_mark.permitted(obs, idx, z):
                status = "dark_shift"
            else:
                status = "used"
                width = (
                    sm.choose_width(obs, idx, int(z), gain_only=mode == "gain")
                    if mode in ("guarded", "gain")
                    else mode
                )
                key = site, int(z), width
                if key not in results:
                    field = sm.move(obs, idx, int(z), mode)
                    results[key] = score(sm.adjust(pts, normals, field, vertical))
                result = results[key]
            bad, credit, missing = result
            yield {
                "case": case["name"],
                "axis": axis,
                "method": method,
                "offset": offset,
                "hit": int(hit) if np.isfinite(hit) else "",
                "status": status,
                "width": width,
                "total": total,
                "base": int(bad0.sum()),
                "base_missing": base[2],
                "base_largest": largest(bad0),
                "bad": int(bad.sum()),
                "missing": missing,
                "largest": largest(bad),
                "score": credit,
                "fixed": int((bad0 & ~bad).sum()),
                "added": int((bad & ~bad0).sum()),
                "before": int(10 * bad0.sum() > total),
                "after": int(10 * bad.sum() > total),
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mesh", required=True, type=Path)
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--case")
    parser.add_argument(
        "--diagnose",
        action="store_true",
        help="Explain out-of-range misses after site selection",
    )
    parser.add_argument(
        "--out",
        type=Path,
        help="Export horizontal inputs and unmarked fits for local review",
    )
    parser.add_argument(
        "--csv", type=Path, help="Save new rows instead of checking the published table"
    )
    args = parser.parse_args()
    rows = []
    for case, axis, p, n, k, s, prior in cases(args.mesh):
        if args.case and args.case != case["name"]:
            continue
        if prior is None:
            prior = fit(case, p[k], k, s, args.cache)
        rows.extend(trials(case, axis, p, n, k, s, prior, args.cache, args.diagnose))
        if args.out and axis == "horizontal":
            cr.export(
                args.out / case["name"],
                case,
                {"anchors": p[k], "normal": n[s], "truth": p[s], "Span": prior},
                methods=("Input", "Span"),
            )
    if not rows:
        parser.error("Unknown case")
    if args.csv:
        with args.csv.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    else:
        with TABLE.open() as f:
            expected = [
                x for x in csv.DictReader(f) if not args.case or x["case"] == args.case
            ]
        if [{k: str(v) for k, v in row.items()} for row in rows] != expected:
            raise ValueError("Changed replay. Use --csv for inspection.")
        print(len(rows), "rows match")


if __name__ == "__main__":
    main()
