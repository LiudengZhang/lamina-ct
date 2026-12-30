"""Compare the standard and wide single-depth checks at a fixed CT-selected site."""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

from lamina import bends, bridge_mark
from lamina import span_mark as sm

from . import span_mark as previous
from .context_other import other
from .edge_fit import EdgeVolume
from .review_budget import evaluate, intersect, largest

PLAN = json.loads(Path(__file__).with_suffix(".json").read_text())
TABLE = previous.cr.ROOT / "results/span_wide.csv"
METHODS = {
    "center": 0,
    "raw": 1,
    "standard": 2,
    "open": 2,
    "straight": 2,
    "tilted": 2,
    "checked": 2,
}


def fresh(mesh, confirm=False):
    for data, expected in zip(
        other(mesh, wide_pair=not confirm, confirm_pair=confirm),
        PLAN["confirm_sha256" if confirm else "window_sha256"],
        strict=True,
    ):
        case, p, n, k, s, _ = data
        if case["xyz_sha256"] != expected:
            raise ValueError("Changed window")
        for axis in PLAN["axes"]:
            yield case, axis, p, n, k if axis == "horizontal" else k.T, s, None


def inspect(case, axis, anchors, k, s, prior, cache):
    factor = 2 ** int(case.get("ct", "0").split("/")[-1])
    q = np.full((*k.shape, 3), -1.0)
    q[k] = previous.reopen(anchors, factor)
    q[s] = previous.reopen(prior, factor)
    vol = EdgeVolume(cache, key=case.get("ct"))
    start = time.process_time()
    raw, ns = sm.sample(q, k, s, vol, (0, 0, 0), axis == "vertical", wide=True)
    obs = sm.observe(raw[:, :, 16:-16])
    print(
        case["name"],
        axis,
        "inspect CPU",
        round(time.process_time() - start - vol.read_cpu, 4),
        vol.digest.hexdigest(),
        flush=True,
    )
    return q, ns, raw, obs


def replay(case, axis, p, n, k, s, q, ns, raw, obs):
    vertical = axis == "vertical"
    factor = 2 ** int(case.get("ct", "0").split("/")[-1])
    pts = q[s]
    grid, sites = previous.common_grid(s, obs["sites"], vertical)
    total = int(grid.sum())
    # The normal is scaled solely to extend the line parameter from 16 to 24.
    hits = {
        i: 1.5 * intersect(p, k | s, pts[i], 1.5 * ns[i]) for i in set(sites) - {-1}
    }
    ref = p.astype("f4")

    def score(x):
        m = np.full_like(ref, -1)
        m[k] = ref[k]
        m[s] = previous.reopen(x, factor)
        bad, _, missing = evaluate(ref, n, m, k, s, grid, case["spacing_vox"])
        return bad, missing, largest(bad), len(bends.cells(m, k | s, s))

    base = score(pts)
    before = base[0]
    cache = {}
    for method, idx in METHODS.items():
        site = sites[idx]
        hit = hits.get(site, np.nan)
        limit = 16 if method in ("standard", "center", "raw") else 24
        for absolute, shifts in (
            (False, PLAN["offsets"]),
            (True, PLAN["absolute_stress"]),
        ):
            for shift in shifts:
                z = shift if absolute else np.rint(hit) + shift
                result = base
                if site < 0:
                    status = "no_site"
                elif not absolute and (not np.isfinite(hit) or abs(hit) > limit):
                    status = "no_hit"
                elif abs(z) > limit:
                    status = "range"
                elif abs(z) <= 16 and not bridge_mark.permitted(obs, idx, z):
                    status = "dark"
                else:
                    status = "used"
                    if abs(z) > 16:
                        try:
                            field, _ = sm.wide_field(raw, obs, int(z), mode=method)
                        except ValueError:
                            status = "blocked"
                    else:
                        field = sm.move(obs, idx, int(z))
                    if status == "used":
                        key = field.tobytes()
                        if key not in cache:
                            cache[key] = score(sm.adjust(pts, ns, field, vertical))
                        result = cache[key]
                bad, missing, cluster, sharp = result
                yield {
                    "case": case["name"],
                    "axis": axis,
                    "method": method,
                    "trial": "absolute" if absolute else "offset",
                    "shift": shift,
                    "status": status,
                    "total": total,
                    "base": int(before.sum()),
                    "base_missing": base[1],
                    "base_largest": base[2],
                    "base_bends": base[3],
                    "bad": int(bad.sum()),
                    "missing": missing,
                    "largest": cluster,
                    "bends": sharp,
                    "fixed": int((before & ~bad).sum()),
                    "added": int((bad & ~before).sum()),
                    "before": int(10 * before.sum() > total),
                    "after": int(10 * bad.sum() > total),
                }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mesh", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument(
        "--group", choices=["development", "later", "confirm"], required=True
    )
    ap.add_argument("--case")
    ap.add_argument("--csv", type=Path)
    ap.add_argument(
        "--out", type=Path, help="Export unmarked horizontal fits for review"
    )
    args = ap.parse_args()
    later = args.group != "development"

    def selected(name):
        group = (
            "confirm"
            if "__confirm_" in name
            else "later"
            if "__wide_" in name
            else "development"
        )
        return group == args.group and (not args.case or name == args.case)

    rows = []
    inputs_by_case = (
        fresh(args.mesh, confirm=args.group == "confirm")
        if later
        else previous.cases(args.mesh)
    )
    for case, axis, p, n, k, s, prior in inputs_by_case:
        if not selected(case["name"]):
            continue
        if prior is None:
            prior = previous.fit(case, p[k], k, s, args.cache)
        inputs = inspect(case, axis, p[k], k, s, prior, args.cache)
        rows.extend(replay(case, axis, p, n, k, s, *inputs))
        if args.out and axis == "horizontal":
            previous.cr.export(
                args.out / case["name"],
                case,
                {"anchors": p[k], "normal": n[s], "truth": p[s], "Span": prior},
                methods=("Input", "Span"),
            )
    if not rows:
        ap.error("No cases selected")
    if args.csv:
        with args.csv.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    else:
        with TABLE.open() as f:
            expected = [r for r in csv.DictReader(f) if selected(r["case"])]
        if [{k: str(v) for k, v in r.items()} for r in rows] != expected:
            raise ValueError("Changed replay. Use --csv for inspection.")
        print(len(rows), "rows match")


if __name__ == "__main__":
    main()
