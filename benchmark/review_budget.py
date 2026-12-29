"""Replay the simulated 3-or-5 depth rule. No human timing or CT access."""

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import label

from lamina.guidance import LIMIT, plan

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from guided_test import intersect
from harness import _signed_error

PANELS = {"freshA": 16, "freshB": 15, "atlas": 26, "prospective": 22, "eight": 8}
METHODS = ("Adaptive", "Guide1", "Guide3", "Guide5", "Jitter1", "Jitter3", "Jitter5")
ARCHIVE = ROOT / "results/review_budget.csv"


def stop_after(depths):
    """No decision can look past the first three requested responses."""
    return 3 if len(depths) >= 3 and all(abs(z) <= 2 for z in depths[:3]) else 5


def largest(mask):
    """Size in scored vertices, with four-neighbor connectivity."""
    return int(np.bincount(label(mask)[0].ravel())[1:].max(initial=0))


def evaluate(p, n, q, known, target, grid, spacing):
    """Keep the per-vertex mask under the same forward metric as guided_test.measure."""
    if not np.array_equal(p[known], q[known]) or not np.isfinite(q[target]).all():
        raise ValueError("Changed rim or invalid proposal")
    domain = known | target
    lo, hi = p[domain].min(0) - 100, p[domain].max(0) + 100
    valid = domain & np.all((q >= np.maximum(lo, 0)) & (q <= hi), axis=2)
    err = abs(
        _signed_error(
            p[grid].astype(float), n[grid].astype(float), q.astype(float), valid
        )
    )
    bad = np.zeros_like(grid)
    bad[grid] = ~(err < spacing / 2)
    credit = np.nan_to_num(np.clip((spacing / 2 - err) / (spacing / 2 - 2), 0, 1))
    return bad, round(100 * float(credit.mean()), 5), int((~np.isfinite(err)).sum())


def simulate(panel, name, q, p, n, k, s, spacing):
    model = plan(q, k, s)
    grid = s.copy()
    grid[tuple(model.sites.T)] = False
    # Fix all sites before simulating any response. A miss still costs a request.
    h = [intersect(p, k | s, q[r, c], model.normal[r, c]) for r, c in model.sites]
    h = np.round(np.array(h) * 2) / 2
    seed = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)
    shifted = np.clip(
        h + np.random.default_rng(seed).choice([-1.0, 1.0], 5), -LIMIT, LIMIT
    )
    for method in METHODS:
        count = 0 if method == "Adaptive" else int(method[-1])
        z = (shifted if method.startswith("Jitter") else h)[:count]
        use = np.flatnonzero(np.isfinite(z))
        fit = model.apply(q, use, z[use]).astype("f4")
        bad, score, missing = evaluate(p, n, fit, k, s, grid, spacing)
        if count == 0:
            base = bad
        added = bad & ~base
        yield {
            "case": name,
            "panel": panel,
            "method": method,
            "requests": count,
            "depths_vox": " ".join(f"{x:g}" if np.isfinite(x) else "NA" for x in z),
            "scored": int(grid.sum()),
            "score": score,
            "missing": missing,
            "bad": int(bad.sum()),
            "corrected": int((base & ~bad).sum()),
            "added": int(added.sum()),
            "largest_bad": largest(bad),
            "largest_added": largest(added),
        }


def irregular():
    manifest = json.loads((HERE / "eight.json").read_text())
    with np.load(ROOT / "examples/eight.npz") as data:
        s = data["target"]
        if (
            hashlib.sha256(s.astype("u1").tobytes()).hexdigest()
            != manifest["mask_sha256"]
        ):
            raise ValueError("Unexpected target mask")
        for case in manifest["cases"]:
            key = case["name"]
            q = np.empty((*s.shape, 3), dtype="f4")
            q[~s], q[s] = data[key + "_rim"], data[key + "_Adaptive"]
            p = q.copy()
            p[s] = data[key + "_reference"]
            if (
                hashlib.sha256(p.astype("<f4").tobytes()).hexdigest()
                != case["xyz_sha256"]
            ):
                raise ValueError(f"Wrong reference for {key}")
            dy, dx = np.gradient(p, axis=(0, 1))
            n = np.cross(dx, dy)
            n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
            yield "eight", key, q, p, n, ~s, s, 122.2 / case["pitch_um"]


def cases(parent):
    for panel in ("freshA", "freshB", "atlas", "prospective"):
        root = parent / panel
        for path in sorted((root / "cases2").glob("*/arrays.npz")):
            name = path.parent.name
            step = json.loads(path.with_name("case.json").read_text())["spacing_vox"]
            src = root / "auto" / (name + "_Adaptive.npy")
            if panel != "prospective" and not src.exists():
                src = root / "guided" / src.name
            with np.load(path) as data:
                yield (
                    panel,
                    name,
                    np.load(src),
                    data["P"],
                    data["N"],
                    data["K"],
                    data["S"],
                    step,
                )
    yield from irregular()


def depths(row):
    return [float(x) if x != "NA" else math.nan for x in row["depths_vox"].split()]


def validate(rows):
    """Check the 87-case ledger, including prefix identity and point accounting."""
    groups = {}
    for raw in rows:
        row = dict(raw)
        name, panel, method = row["case"], row["panel"], row["method"]
        group = groups.setdefault(name, {})
        if method in group or method not in METHODS or panel not in PANELS:
            raise ValueError(f"Duplicate or unknown record for {name}")
        for key in (
            "requests",
            "scored",
            "missing",
            "bad",
            "corrected",
            "added",
            "largest_bad",
            "largest_added",
        ):
            row[key] = int(row[key])
        row["score"] = float(row["score"])
        group[method] = row
    counts = dict.fromkeys(PANELS, 0)
    for name, group in groups.items():
        if set(group) != set(METHODS):
            raise ValueError(f"Incomplete records for {name}")
        base = group["Adaptive"]
        panel = base["panel"]
        counts[panel] += 1
        for method, r in group.items():
            count = 0 if method == "Adaptive" else int(method[-1])
            z = depths(r)
            b, a, c = r["bad"], r["added"], r["corrected"]
            if not (
                r["panel"] == panel
                and len(z) == r["requests"] == count
                and r["scored"] == (1153 if panel == "eight" else 1595)
                and 0 <= r["score"] <= 100
                and 0 <= r["missing"] <= b <= r["scored"]
                and int(b > 0) <= r["largest_bad"] <= b
                and int(a > 0) <= r["largest_added"] <= min(a, r["largest_bad"])
                and 0 <= a <= min(b, r["scored"] - base["bad"])
                and 0 <= c <= base["bad"]
                and base["bad"] - c + a == b
                and (count or a == c == 0)
                and all(
                    x == "NA" or abs(float(x)) <= LIMIT for x in r["depths_vox"].split()
                )
                and (
                    not count
                    or np.array_equal(
                        z, depths(group[method[:-1] + "5"])[:count], equal_nan=True
                    )
                )
            ):
                raise ValueError(f"Inconsistent {name} {method}")
    if counts != PANELS:
        raise ValueError(f"Unexpected panel sizes {counts}")
    return list(groups.values())


def read(path=ARCHIVE):
    with path.open(newline="") as f:
        return validate(csv.DictReader(f))


def summarize(groups, mode, policy):
    chosen = []
    gained = lost = 0
    for g in groups:
        count = stop_after(depths(g[mode + "3"])) if policy == "stop" else policy
        r = g[mode + str(count)] if count else g["Adaptive"]
        five = g[mode + "5"]
        gained += int(r["bad"] == 0 < five["bad"])
        lost += int(five["bad"] == 0 < r["bad"])
        chosen.append(r)
    result = {
        k: sum(r[k] for r in chosen)
        for k in ("requests", "bad", "missing", "corrected", "added")
    }
    return dict(
        mode=mode,
        policy=policy,
        cases=len(chosen),
        **result,
        zero_bad=sum(r["bad"] == 0 for r in chosen),
        max_cluster=max(r["largest_bad"] for r in chosen),
        max_new_cluster=max(r["largest_added"] for r in chosen),
        gained_vs5=gained,
        lost_vs5=lost,
        score=round(sum(r["score"] for r in chosen) / len(chosen), 4),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--csv",
        type=Path,
        default=ARCHIVE,
        help="Input ledger, or a new output path with --build",
    )
    parser.add_argument(
        "--build",
        type=Path,
        metavar="PARENT",
        help="Regenerate from prepared case and proposal directories",
    )
    parser.add_argument(
        "--panel",
        choices=["57", "22", "8"],
        help="Restrict printed totals to one panel",
    )
    args = parser.parse_args()
    if args.build:
        if args.csv.exists():
            parser.error("Specify an unused --csv path when rebuilding")
        rows = [row for case in cases(args.build) for row in simulate(*case)]
        validate(rows)
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    groups = read(args.csv)
    if args.panel:
        panels = {
            "57": ("freshA", "freshB", "atlas"),
            "22": ("prospective",),
            "8": ("eight",),
        }
        groups = [g for g in groups if g["Adaptive"]["panel"] in panels[args.panel]]
    rows = [
        summarize(groups, mode, policy)
        for mode in ("Guide", "Jitter")
        for policy in (0, 1, 3, 5, "stop")
    ]
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
