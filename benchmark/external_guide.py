"""Apply the frozen plate update to saved Papyrus Fill CT proposals.

Exploratory after inspecting earlier results. The reference geometry simulates
depth responses. It is unavailable for proposal generation or site selection.
No operator, annotation timing or ink evaluation is involved.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from guided_test import intersect, measure

from lamina.guidance import LIMIT, plan


def select(f, work):
    """Read only masks, Papyrus Fill output and provenance for planning."""
    name = f.parent.name
    path = work / "baseline" / "ct" / (name + ".npy")
    info = json.loads(path.with_suffix(".json").read_text())
    if info["name"] != name or info["mode"] != "ct":
        raise ValueError(f"Unexpected Papyrus Fill metadata for {name}")
    q = np.load(path).astype("f4")
    with np.load(f) as z:
        k, s = z["K"], z["S"]
    expected = np.zeros((70, 70), bool)
    expected[15:55, 15:55] = True
    if not np.array_equal(expected, s) or not np.array_equal(k, ~s):
        raise ValueError(f"Expected a complete collar for {name}")
    model = plan(q, k, s, count=5)
    grid = s.copy()
    grid[tuple(model.sites.T)] = False
    if grid.sum() != 1595:
        raise ValueError(f"Expected five distinct interior sites for {name}")
    return q, model, k, s, grid, len(info["flags"])


def run(f, work):
    name = f.parent.name
    q, model, k, s, grid, flags = select(f, work)
    # The planning step and exclusion mask are final. Only the simulated
    # responses, rim validation and scoring have access to reference geometry.
    meta = json.loads(f.with_name("case.json").read_text())
    scroll = meta["ct"].split("/")[0]
    panel = "ATLAS" if name.startswith("atlas_") else scroll
    with np.load(f) as z:
        p, n = z["P"], z["N"]
    h = np.array(
        [intersect(p, k | s, q[r, c], model.normal[r, c]) for r, c in model.sites]
    )
    h = np.round(h * 2) / 2
    seed = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)
    noise = np.random.default_rng(seed).choice([-1.0, 1.0], len(h))

    def record(method, a, moves):
        a = a.astype("f4")
        if not np.array_equal(a[k], p[k]) or not np.isfinite(a[s]).all():
            raise ValueError(f"Invalid geometry for {name}/{method}")
        return dict(
            case=name,
            method=method,
            queries=len(moves),
            accepted=int(np.isfinite(moves).sum()),
            scored=int(grid.sum()),
            **measure(p, n, a, k, s, grid, meta["spacing_vox"]),
            panel=panel,
            scroll=scroll,
            pf_flags=flags,
            excluded_rc=" ".join(f"{r}/{c}" for r, c in model.sites),
            moves_vox=" ".join(f"{d:g}" if np.isfinite(d) else "skip" for d in moves),
        )

    rows = [record("PF_CT", q, [])]
    for method, moves in [
        ("Guide1", h[:1]),
        ("Guide3", h[:3]),
        ("Guide5", h),
        ("Jitter5", np.clip(h + noise, -LIMIT, LIMIT)),
    ]:
        take = np.flatnonzero(np.isfinite(moves))
        out = model.apply(q, take, moves[take])
        rows.append(record(method, out, moves))
    for r in rows:
        r["delta_pf"] = round(r["score"] - rows[0]["score"], 5)
    return rows


def report(rows, csv_name):
    def points(x):
        return f"{x:+.2f}" if abs(x) >= 0.005 else "0.00"

    lines = [
        "# Can five simulated checks improve a Papyrus Fill proposal?",
        "",
        (
            "**Exploratory follow-up.** We chose this comparison after seeing the original "
            "test results. The correction and scoring code stayed frozen. These are reused "
            "cases with simulated responses from the published surface. An operator may "
            "struggle to identify the correct layer in CT, even where the oracle returns "
            "an answer. No human timing, usability or ink recovery was measured."
        ),
        "",
        (
            "The starting mesh is Papyrus Fill v0.5.0 in CT mode. The planner receives "
            "only that proposal and the rim and target masks. It selects five ordered "
            "vertices before the simulator reads the withheld geometry. Each simulated "
            "response is the nearest reference intersection along the proposed normal "
            "within ±16 voxels, rounded to half a voxel. A miss spends a query without "
            "moving the surface. Guide1 and Guide3 use prefixes of the same plan. Jitter5 "
            "perturbs each returned depth by a seeded ±1 voxel, clipped to the same range."
        ),
        "",
        (
            "All five methods share the same 1,595 scored vertices per case. We exclude "
            "all five PF-selected sites even for the unedited proposal. The main Lamina "
            "experiment uses a different proposal and exclusion mask. Compare rows within "
            "this table. A higher score means closer agreement with the published geometry. "
            "A normal-direction absolute error up to two voxels earns full credit, "
            "falling linearly to zero at half the assumed layer spacing. Uncovered "
            "vertices earn zero. Scores are mean credits on a 0–100 scale."
        ),
        "",
        "| Panel | Cases | Method | Mean score | Mean Δ | Median Δ | Wins / ties / losses | Returned / asked |",
        "|---|---:|---|---:|---:|---:|---:|---:|",
    ]
    for panel in ["All", *dict.fromkeys(r["panel"] for r in rows)]:
        group = [r for r in rows if panel == "All" or r["panel"] == panel]
        for key in dict.fromkeys(r["method"] for r in group):
            a = [r for r in group if r["method"] == key]
            d = np.array([r["delta_pf"] for r in a])
            score = np.mean([r["score"] for r in a])
            wtl = f"{sum(d > 0)} / {sum(d == 0)} / {sum(d < 0)}"
            checks = f"{sum(r['accepted'] for r in a)} / {sum(r['queries'] for r in a)}"
            stats = (
                f"{points(d.mean())} | {points(np.median(d))} | {wtl} | {checks}"
                if key != "PF_CT"
                else "— | — | — | —"
            )
            lines.append(f"| {panel} | {len(a)} | {key} | {score:.2f} | {stats} |")
    a = [r for r in rows if r["method"] == "Guide5"]
    worst = min(a, key=lambda r: r["delta_pf"])
    best = max(a, key=lambda r: r["delta_pf"])
    lines += [
        "",
        (
            f"Every case has equal weight. The {len(a)} patches span "
            f"{len({r['scroll'] for r in a})} scan labels, with correlated cases per scan. "
            "Differences are paired score points versus the unedited PF_CT row, "
            "calculated before rounding the displayed means. "
            f"The smallest Guide5 change was {worst['delta_pf']:+.2f} on `{worst['case']}` "
            f"and the largest was {best['delta_pf']:+.2f} on `{best['case']}`."
        ),
        "",
        (
            f"[Per-case data]({csv_name}) include the ordered exclusions as zero-based "
            "row/column pairs and the simulated moves in voxels. Every output preserves "
            "the rim exactly. Export requires separate review."
        ),
        "",
        "## Reproduce",
        "",
        (
            "Use the same masked cases and saved Papyrus Fill CT proposals as in the main "
            "experiment. Each work directory needs `cases2/CASE/{arrays.npz,case.json}` and "
            "`baseline/ct/CASE.{npy,json}`. From the repository root, with the three work "
            "directories next to the checkout, run"
        ),
        "",
        "```sh",
        "sha256sum -c results/guided_frozen.sha256",
        "OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmark/external_guide.py ../freshA ../freshB ../atlas --out results/external.csv",
        "```",
        "",
        (
            "The script rewrites the CSV and this Markdown report. Jitter uses the first "
            "eight hexadecimal digits of the SHA-256 digest of each case name as the NumPy seed."
        ),
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, default=Path("results/external.csv"))
    args = parser.parse_args()
    rows, seen = [], set()
    for work in args.work:
        cases = sorted((work / "cases2").glob("*/arrays.npz"))
        if not cases:
            raise ValueError(f"No cases under {work}")
        for f in cases:
            name = f.parent.name
            if name in seen:
                raise ValueError(f"Duplicate case {name}")
            seen.add(name)
            rows.extend(run(f, work))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    args.out.with_suffix(".md").write_text(report(rows, args.out.name))
    print(f"Scored {len(seen)} cases, {len(rows)} rows in {args.out}")


if __name__ == "__main__":
    main()
