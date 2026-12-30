"""Paired tests of CT-dependent spread with one fixed depth on a completed span."""

import argparse
import csv
import time
from pathlib import Path

import numpy as np

from lamina import bends, bridge_mark, cli
from lamina import span_mark as sm

from . import span_guard as guard
from . import span_wide as wide
from .context_other import other
from .review_budget import evaluate, intersect, largest

DRAW = "e67637e36504462e7c622bfc93cef329e2589e36814afb1cc05622d292bda7c3"
TABLE = guard.TABLE.with_name("span_spread.csv")
SITES = TABLE.with_name("span_spread_sites.csv")


def inputs(mesh, group):
    if group == "old":
        yield from guard.inputs(mesh, "old")
        yield from guard.inputs(mesh, "new")
        return
    [(case, p, n, k, s, _)] = other(mesh, spread_pair=True)
    if case["xyz_sha256"] != DRAW:
        raise ValueError("Changed draw")
    for axis in wide.PLAN["axes"]:
        yield case, axis, p, n, k if axis == "horizontal" else k.T, s, None


def replay(case, axis, p, n, k, s, q, ns, raw, obs):
    v = axis == "vertical"
    factor = 2 ** int(case.get("ct", "0").split("/")[-1])
    pts = q[s]
    grid, sites = wide.previous.common_grid(s, obs["sites"], v)
    site = sites[2]
    edits = {}
    times = []
    # Predict all accepted spreads before obtaining the simulated reading.
    for z in range(-24, 25):
        if site < 0:
            break
        if abs(z) <= 16:
            if not bridge_mark.permitted(obs, 2, z):
                continue
            field = sm.move(obs, 2, z)
        else:
            try:
                field, _ = sm.wide_field(raw, obs, z)
            except ValueError:
                continue
        old, count = sm.bend_guard(q, k, s, ns, obs, z, field, v, factor)
        start = time.process_time()
        new, radius = (
            (old, None)
            if count
            else sm.rescale(q, k, s, ns, obs, raw, z, field, v, factor)
        )
        times.append(time.process_time() - start)
        if old[tuple(obs["sites"][2])] != z or new[tuple(obs["sites"][2])] != z:
            raise ValueError("Changed depth")
        edits[z] = old, new, radius
    print(
        case["name"],
        axis,
        len(edits),
        "additional CPU ms per allowed request",
        round(1000 * np.mean(times), 3) if times else None,
        flush=True,
    )
    hit = 1.5 * intersect(p, k | s, pts[site], 1.5 * ns[site]) if site >= 0 else np.nan
    ref = p.astype("f4")
    cache = {}

    def score(field):
        key = field.tobytes()
        if key not in cache:
            m = np.full_like(ref, -1)
            m[k] = ref[k]
            m[s] = wide.previous.reopen(sm.adjust(pts, ns, field, v), factor)
            bad, _, missing = evaluate(ref, n, m, k, s, grid, case["spacing_vox"])
            cache[key] = (
                bad,
                missing,
                largest(bad),
                len(bends.cells(m, k | s, s)),
                int((abs(field) >= 1).sum()),
            )
        return cache[key]

    base = score(np.zeros((160, 160)))
    trials = [
        ("offset", wide.PLAN["offsets"]),
        ("absolute", wide.PLAN["absolute_stress"]),
    ]
    # Additional diagnostic when a hidden crossing is unavailable. Apply the
    # identical sweep to both orientations, regardless of crossing or score.
    if "__spread_" in case["name"]:
        trials.append(("sweep", [z for z in range(-24, 25) if z]))
    for trial, shifts in trials:
        for shift in shifts:
            z = np.rint(hit) + shift if trial == "offset" else shift
            status = "used"
            if site < 0:
                status = "no_site"
            elif trial == "offset" and (not np.isfinite(hit) or abs(hit) > 24):
                status = "no_hit"
            elif abs(z) > 24:
                status = "range"
            elif z not in edits:
                status = "dark" if abs(z) <= 16 else "blocked"
            before = after = base
            radius = None
            if status == "used":
                a, b, radius = edits[z]
                before, after = score(a), score(b)
            row = {
                "case": case["name"],
                "axis": axis,
                "trial": trial,
                "shift": shift,
                "status": status,
                "radius_override": radius or 0,
                "total": int(grid.sum()),
                "base": int(base[0].sum()),
                "base_missing": base[1],
                "base_bends": base[3],
            }
            for prefix, (bad, missing, cluster, sharp, moved) in (
                ("guard_", before),
                ("", after),
            ):
                for key, value in {
                    "bad": bad.sum(),
                    "missing": missing,
                    "largest": cluster,
                    "bends": sharp,
                    "moved": moved,
                    "fixed": (base[0] & ~bad).sum(),
                    "added": (~base[0] & bad).sum(),
                }.items():
                    row[prefix + key] = int(value)
            row.update(
                recovered=int((before[0] & ~after[0]).sum()),
                lost=int((~before[0] & after[0]).sum()),
            )
            yield row


def verify(rows):
    with guard.TABLE.open() as f:
        archived = [r for r in csv.DictReader(f) if r["trial"] != "sweep"]
    old = [r for r in rows if "__spread_" not in r["case"]]
    for a, b in zip(archived, old, strict=True):
        for key in (
            "case",
            "axis",
            "trial",
            "shift",
            "total",
            "base",
            "base_missing",
            "base_bends",
            "status",
            "bad",
            "missing",
            "largest",
            "bends",
            "moved",
            "fixed",
            "added",
        ):
            if a[key] != str(b.get("guard_" + key, b[key])):
                raise ValueError((key, a, b))


def example(mesh, cache, out):
    """Rebuild the vertical PHerc1667 stress example with no hidden surface in the export."""
    if out.exists() or out.is_symlink():
        raise ValueError("Use a new example directory")
    for case, axis, p, _, k, s, _ in guard.inputs(mesh, "new"):
        if axis != "vertical":
            continue
        fit = wide.previous.fit(case, p[k], k, s, cache)
        q, _, _, _ = wide.inspect(case, axis, p[k], k, s, fit, cache)
        xyz = np.full(q.shape, -1, dtype="f4")
        factor = 2 ** int(case["ct"].split("/")[-1])
        xyz[k | s] = q[k | s] * factor + (factor - 1) / 2
        meta = {
            "scale": [float(np.float32(0.05))] * 2,
            "example": case["name"],
            "source": case["mesh"],
            "license": "Vesuvius Challenge, G. Angelotti et al., CC BY-NC 4.0. Simulated gap.",
        }
        cli._write(out, xyz, meta, (k | s).astype("u1") * 255)
        print(
            "Span saved. Use --level",
            int(np.log2(factor)),
            "--volume",
            cache / case["ct"],
        )
        return
    raise ValueError("Missing vertical span")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mesh", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument(
        "--group", choices=("old", "new", "sites", "example"), required=True
    )
    ap.add_argument("--csv", type=Path)
    ap.add_argument("--out", type=Path, help="New tifxyz directory for --group example")
    args = ap.parse_args()
    if args.group == "example":
        if not args.out or args.csv:
            ap.error("Use --out without --csv to rebuild the example")
        example(args.mesh, args.cache, args.out)
        return
    if args.out:
        ap.error("Use --out only with --group example")
    rows = []
    for case, axis, p, n, k, s, prior in inputs(args.mesh, args.group):
        if prior is None:
            prior = wide.previous.fit(case, p[k], k, s, args.cache)
        obs = wide.inspect(case, axis, p[k], k, s, prior, args.cache)
        run = wide.replay if args.group == "sites" else replay
        rows.extend(run(case, axis, p, n, k, s, *obs))
    if args.group == "old":
        verify(rows)
    if args.csv:
        with args.csv.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    else:
        with (SITES if args.group == "sites" else TABLE).open() as f:
            expected = [
                r
                for r in csv.DictReader(f)
                if ("__spread_" in r["case"]) == (args.group != "old")
            ]
        if [{k: str(v) for k, v in r.items()} for r in rows] != expected:
            raise ValueError("Changed replay")
        print(len(rows), "rows match")


if __name__ == "__main__":
    main()
