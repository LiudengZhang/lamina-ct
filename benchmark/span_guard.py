"""Replay the same wide readings and sweep all nonzero depths for induced bends."""

import argparse
import csv
import time
from pathlib import Path

import numpy as np

from lamina import bends, bridge_mark
from lamina import span_mark as sm

from . import span_wide as wide
from .context_other import other
from .review_budget import evaluate, intersect, largest

DRAW = "0d83833a9b9d6a6c74113120662260ca1f65d00f4c46df1241a1f2641b50aa8f"
TABLE = wide.TABLE.with_name("span_guard.csv")
SITES = TABLE.with_name("span_guard_sites.csv")


def inputs(mesh, group):
    if group == "new":
        [(case, p, n, k, s, _)] = other(mesh, guard_pair=True)
        if case["xyz_sha256"] != DRAW:
            raise ValueError("Changed guard draw")
        for axis in wide.PLAN["axes"]:
            yield case, axis, p, n, k if axis == "horizontal" else k.T, s, None
    else:
        yield from wide.previous.cases(mesh)
        yield from wide.fresh(mesh)
        yield from wide.fresh(mesh, True)


def replay(case, axis, p, n, k, s, q, ns, raw, obs):
    vertical = axis == "vertical"
    factor = 2 ** int(case.get("ct", "0").split("/")[-1])
    pts = q[s]
    grid, sites = wide.previous.common_grid(s, obs["sites"], vertical)
    site = sites[2]
    # Run every feasible nonzero edit before consulting the reference.
    edits = {}
    times = []
    for z in range(-24, 25):
        if site < 0:
            continue
        if abs(z) <= 16:
            if not bridge_mark.permitted(obs, 2, z):
                continue
            field = sm.move(obs, 2, z)
        else:
            try:
                field, _ = sm.wide_field(raw, obs, z)
            except ValueError:
                continue
        start = time.process_time()
        guarded, count = sm.bend_guard(q, k, s, ns, obs, z, field, vertical, factor)
        times.append(time.process_time() - start)
        if field[tuple(obs["sites"][2])] != z or guarded[tuple(obs["sites"][2])] != z:
            raise ValueError("Changed mark")
        edits[z] = field, guarded, count
    allowed = [z for z in edits if z]
    changed = [z for z in allowed if edits[z][0] is not edits[z][1]]
    risky = [z for z in allowed if edits[z][2]]
    print(
        case["name"],
        axis,
        len(allowed),
        len(risky),
        len(changed),
        "guard CPU ms",
        round(1000 * np.median(times), 3) if times else None,
        flush=True,
    )
    ref = p.astype("f4")

    def score(x):
        m = np.full_like(ref, -1)
        m[k] = ref[k]
        m[s] = wide.previous.reopen(x, factor)
        bad, _, missing = evaluate(ref, n, m, k, s, grid, case["spacing_vox"])
        return bad, missing, largest(bad), len(bends.cells(m, k | s, s))

    base = score(pts)
    hit = 1.5 * intersect(p, k | s, pts[site], 1.5 * ns[site]) if site >= 0 else np.nan
    cache = {}

    def measure(field):
        key = field.tobytes()
        if key not in cache:
            cache[key] = score(sm.adjust(pts, ns, field, vertical))
        return cache[key]

    # Separate the effect of the smaller radius from that of partial rays.
    # Diagnostic only, after choosing both edits without reference access.
    z0 = np.rint(hit)
    if abs(z0) <= 16 and z0 in changed:
        relaxed = {**obs, "visible": sm.partial_visibility(obs)}
        for label, field in (
            ("Local radius only", sm.move(obs, 2, int(z0), mode="small")),
            ("Partial profiles only", sm.move(relaxed, 2, int(z0))),
        ):
            bad, missing, _, sharp = measure(field)
            print(
                label,
                "at the rounded depth. Bad, missing, sharp, fixed, added, moved",
                bad.sum(),
                missing,
                sharp,
                (base[0] & ~bad).sum(),
                (~base[0] & bad).sum(),
                (abs(field) >= 1).sum(),
                flush=True,
            )

    for trial, shifts in (
        ("offset", wide.PLAN["offsets"]),
        ("absolute", wide.PLAN["absolute_stress"]),
        ("sweep", risky),
    ):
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
            old = new = base
            added = retry = moved = partial = old_moved = 0
            if status == "used":
                field, guarded, added = edits[z]
                retry = int(field is not guarded)
                old, new = measure(field), measure(guarded)
                old_moved = int((abs(field) >= 1).sum())
                moved = int((abs(guarded) >= 1).sum())
                partial = int(((abs(guarded) >= 1) & ~obs["visible"]).sum())
            row = {
                "case": case["name"],
                "axis": axis,
                "trial": trial,
                "shift": shift,
                "status": status,
                "total": int(grid.sum()),
                "allowed": len(allowed),
                "risky": len(risky),
                "retries": len(changed),
                "new_quads": added,
                "retry": retry,
                "base": int(base[0].sum()),
                "base_missing": base[1],
                "base_bends": base[3],
                "old_moved": old_moved,
                "moved": moved,
                "partial": partial,
            }
            for prefix, (bad, missing, cluster, sharp) in (("old_", old), ("", new)):
                for key, value in {
                    "bad": bad.sum(),
                    "missing": missing,
                    "largest": cluster,
                    "bends": sharp,
                    "fixed": (base[0] & ~bad).sum(),
                    "added": (~base[0] & bad).sum(),
                }.items():
                    row[prefix + key] = int(value)
            row.update(
                recovered=int((old[0] & ~new[0]).sum()),
                lost=int((~old[0] & new[0]).sum()),
            )
            yield row


def verify(rows):
    with wide.TABLE.open() as f:
        previous = {
            (r["case"], r["axis"], r["trial"], r["shift"]): r
            for r in csv.DictReader(f)
            if r["method"] == "checked"
        }
    for row in rows:
        if row["trial"] == "sweep" or "__guard_" in row["case"]:
            continue
        before = previous.pop(
            (row["case"], row["axis"], row["trial"], str(row["shift"]))
        )
        for key in (
            "status",
            "total",
            "base",
            "base_missing",
            "base_bends",
            "bad",
            "missing",
            "largest",
            "bends",
            "fixed",
            "added",
        ):
            if before[key] != str(row.get("old_" + key, row[key])):
                raise ValueError((key, before, row))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mesh", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--group", choices=("old", "new", "sites"), required=True)
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()
    rows = []
    comparison = args.group == "sites"
    group = "new" if comparison else args.group
    for case, axis, p, n, k, s, prior in inputs(args.mesh, group):
        if prior is None:
            prior = wide.previous.fit(case, p[k], k, s, args.cache)
        obs = wide.inspect(case, axis, p[k], k, s, prior, args.cache)
        run = wide.replay if comparison else replay
        rows.extend(run(case, axis, p, n, k, s, *obs))
    if not comparison:
        verify(rows)
    if args.csv:
        with args.csv.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    else:
        with (SITES if comparison else TABLE).open() as f:
            expected = [
                r
                for r in csv.DictReader(f)
                if ("__guard_" in r["case"]) == (group == "new")
            ]
        if [{k: str(v) for k, v in r.items()} for r in rows] != expected:
            raise ValueError("Changed replay")
        print(len(rows), "rows match")


if __name__ == "__main__":
    main()
