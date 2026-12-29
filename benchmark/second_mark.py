"""Retrospective second-site policies on the 12 transfer and 87 earlier gaps.

The rankings use only the standard correction operator and the first answer.
They cannot see the CT, reference mesh or unused answers and can request a
black location. The first mark and all ranked alternatives share the same
scoring grid excluding all five possible sites. The 87 existing proposals
use Adaptive. The PHerc0139 transfer set uses the half-step.
"""

import argparse
import csv
import hashlib
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from benchmark.match_fresh import MANIFEST
from benchmark.match_predict import inputs
from benchmark.review_budget import evaluate, intersect
from benchmark.review_inputs import cases
from lamina.guidance import LIMIT, plan
from lamina.halfstep import midpoint

ARCHIVE = MANIFEST.parents[1] / "results" / "second_mark.csv"
POLICIES = ("one", "fixed", "amplitude", "impact")


def transfer(mesh, estimates):
    for item in json.loads(MANIFEST.read_text())["windows"]:
        name = item["name"]
        folder = mesh / name
        seed, known, target = inputs(folder)
        surface = seed.astype("f4")
        with np.load(estimates / (name + ".npz")) as z:
            surface[target] = midpoint(z["Adaptive"], z["Polish"])
        with np.load(folder / "arrays.npz") as z:
            if (
                hashlib.sha256(z["P"].astype("<f4").tobytes()).hexdigest()
                != item["sha256"]
            ):
                raise ValueError("Wrong transfer geometry")
            start = (len(z["S"]) - len(target)) // 2
            stop = start + len(target)
            sl = np.s_[start:stop, start:stop]
            np.testing.assert_array_equal(z["S"][sl], target)
            p, n = z["P"][sl], z["N"][sl]
        yield "transfer", name, surface, p, n, known, target, item["spacing_vox"]


def rank(model, first):
    """Zero-based indices, ties go to the lowest index among sites 2–5.

    Amplitude is the absolute shift inherited from the first pin. Impact is
    the L2 norm of the change if that candidate were pinned at zero while the
    first pin stays fixed. Zero is a sensitivity probe only.
    """
    moves = model.response([0], [first])
    amp, impact = [], []
    for i in range(1, 5):
        amp.append(abs(moves[tuple(model.sites[i])]))
        other = model.response([0, i], [first, 0.0])
        impact.append(np.linalg.norm(other - moves))

    # Symmetric sites can differ at machine precision. Break a near tie by index.
    def pick(values):
        return 1 + next(j for j, v in enumerate(values) if max(values) - v <= 1e-8)

    return (0, 1, pick(amp), pick(impact))


def replay(case):
    panel, name, q, p, n, k, s, spacing = case
    model = plan(q, k, s)
    grid = s.copy()
    grid[tuple(model.sites.T)] = False
    seed = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)
    # Assign noise by site, even if policies query different sites.
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], 5)

    def answer(i):
        r, c = model.sites[i]
        return np.round(2 * intersect(p, k | s, q[r, c], model.normal[r, c])) / 2

    base = evaluate(p, n, q, k, s, grid, spacing)[0]
    first = answer(0)
    for trial, offset in (
        ("exact", 0),
        ("jitter", signs[0]),
        ("minus", -8),
        ("plus", 8),
    ):
        z = first + offset
        if trial == "jitter":
            z = np.clip(z, -LIMIT, LIMIT)
        if not np.isfinite(z) or abs(z) > LIMIT:
            # Skip this sign for every policy. Keep an explicit ledger row.
            yield {
                "panel": panel,
                "case": name,
                "trial": trial,
                "policy": "all",
                "status": "no_first" if not np.isfinite(z) else "out_of_range",
                "scored": int(grid.sum()),
                "before": int(base.sum()),
            }
            continue
        choices = rank(model, z)
        cache = {}
        for policy, i in zip(POLICIES, choices, strict=True):
            if i not in cache:
                ids, moves = [0], [z]
                if i:
                    second = answer(i)
                    if np.isfinite(second):
                        if trial == "jitter":
                            second = np.clip(second + signs[i], -LIMIT, LIMIT)
                        ids.append(i)
                        moves.append(second)
                # An unavailable second depth still costs a request.
                proposed = model.apply(q, ids, moves).astype("f4")
                bad, score, missing = evaluate(p, n, proposed, k, s, grid, spacing)
                cache[i] = {
                    "panel": panel,
                    "case": name,
                    "trial": trial,
                    "status": "no_second" if i and len(ids) == 1 else "ok",
                    "requests": 2 if i else 1,
                    "second_site": i + 1 if i else "",
                    "first_depth": float(z),
                    "second_depth": float(moves[1]) if len(ids) == 2 else "",
                    "scored": int(grid.sum()),
                    "before": int(base.sum()),
                    "bad": int(bad.sum()),
                    "added": int((bad & ~base).sum()),
                    "fixed": int((base & ~bad).sum()),
                    "score": score,
                    "missing": missing,
                    "failed": int(10 * int(bad.sum()) > int(grid.sum())),
                }
            yield dict(policy=policy, **cache[i])


def replay_case(case):
    return list(replay(case))


def report(rows):
    print("Status by policy or skipped case", Counter(r["status"] for r in rows))
    for panel in ("transfer", "earlier"):
        for trial in ("exact", "jitter", "minus", "plus", "both8"):
            for policy in POLICIES:
                data = [
                    r
                    for r in rows
                    if r["policy"] == policy
                    and (r["panel"] == "transfer") == (panel == "transfer")
                    and (
                        r["trial"] == trial
                        or (trial == "both8" and r["trial"] in ("minus", "plus"))
                    )
                ]
                if data:
                    print(
                        panel,
                        trial,
                        policy,
                        len(data),
                        "bad, added, fixed, failures, missing",
                        *(
                            sum(r[key] for r in data)
                            for key in ("bad", "added", "fixed", "failed", "missing")
                        ),
                        "mean score",
                        round(float(np.mean([r["score"] for r in data])), 3),
                    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mesh", type=Path)
    ap.add_argument("estimates", type=Path)
    ap.add_argument(
        "--out", type=Path, help="Write a new CSV instead of checking the bundled one"
    )
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    if not 1 <= args.workers <= 16:
        ap.error("Use 1 to 16 workers")
    rows = []
    jobs = [*transfer(args.mesh, args.estimates), *cases()]
    if args.workers == 1:
        for case in jobs:
            rows.extend(replay(case))
    else:
        with Pool(args.workers) as pool:
            for batch in pool.imap(replay_case, jobs):
                rows.extend(batch)
    if args.out:
        with args.out.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with ARCHIVE.open(newline="") as f:
            reader = csv.DictReader(f)
            expected = list(reader)
        if expected != [
            {key: str(r.get(key, "")) for key in reader.fieldnames} for r in rows
        ]:
            raise ValueError("Second-site replay differs from archive")
    report(rows)


if __name__ == "__main__":
    main()
