"""Replay both locked review panels from compact CPU predictions and CT peaks."""

import argparse
import csv
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from benchmark.review_budget import evaluate, intersect, largest
from benchmark.visible_sites import MANIFEST
from lamina.guidance import LIMIT, plan
from lamina.halfstep import midpoint
from lamina.signal_sites import relocate, support_mask

ROOT = MANIFEST.parents[1]
BUNDLE = ROOT / "examples/visible.npz"
SHADOW = MANIFEST.with_name("visible_shadow.bin")
METHODS = ("Adaptive", "Polish", "HalfStep", "PF_CT")


def target():
    s = np.zeros((110, 110), bool)
    s[15:-15, 15:-15] = True
    return s


def build(mesh, estimates, bundle):
    """Separate the rim and the hidden reference. Never store simulated answers."""
    data = {}
    s = target()
    for info in json.loads(MANIFEST.read_text())["cases"]:
        name = info["name"]
        with (
            np.load(mesh / name / "arrays.npz") as z,
            np.load(estimates / (name + ".npz")) as pred,
        ):
            np.testing.assert_array_equal(z["S"], s)
            np.testing.assert_array_equal(z["K"], ~s)
            data[name + "_rim"] = z["P"][~s]
            data[name + "_reference"] = z["P"][s]
            data[name + "_peaks"] = pred["rays"][:, :, 16:21].max(-1)
            data[name + "_ct_sha256"] = pred["ct_sha256"]
            for key in METHODS:
                if key == "PF_CT" and key not in pred:
                    continue
                if key != "HalfStep":
                    data[name + "_" + key] = pred[key]
                data[name + "_" + key + "_seconds"] = pred[key + "_seconds"]
            if "PF_CT" in pred:
                data[name + "_pf_warnings"] = pred["pf_warnings"]
    bundle.parent.mkdir(parents=True, exist_ok=True)
    with bundle.open("xb") as f:
        np.savez_compressed(f, **data)


def choose(mesh, k, s, peaks):
    """Freeze both layouts before opening the reference or collecting answers."""
    regular = plan(mesh, k, s)
    real = support_mask(k, s, peaks)
    stress = real.copy()
    block = np.unpackbits(np.frombuffer(SHADOW.read_bytes(), dtype="u1")).astype(bool)
    if len(block) != s.sum() or block.sum() != 2256:
        raise ValueError("Unexpected shadow mask")
    stress[s] &= ~block
    layouts = {}
    for panel, eligible in [("raw", real), ("shadow", stress)]:
        routed = relocate(regular, mesh, k, s, eligible)
        grid = s.copy()
        for model in (regular, routed):
            grid[tuple(model.sites.T)] = False
        layouts[panel] = eligible, grid, {"usual": regular, "signal": routed}
    return layouts


def noisy_pairs(answers, name):
    """Compare both methods on exactly the same feasible signed trials."""
    seed = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], 5)
    yield "reference", answers
    yield "jitter", {k: np.clip(v + signs, -LIMIT, LIMIT) for k, v in answers.items()}
    for shift in [-8, 8]:
        if any(abs(v[0] + shift) > LIMIT for v in answers.values()):
            continue
        yield (
            f"{shift:+}",
            {k: v + np.array([shift, 0, 0, 0, 0]) for k, v in answers.items()},
        )


def describe(bad, score, missing, grid):
    return {
        "scored": int(grid.sum()),
        "score": score,
        "missing": missing,
        "bad": int(bad.sum()),
        "largest_bad": largest(bad),
        "failed": int(10 * bad.sum() > grid.sum()),
    }


def run_case(job):
    bundle, info = job
    name = info["name"]
    s = target()
    k = ~s
    surface = {}
    seconds = {}
    with np.load(bundle) as z:

        def get(key):
            return z[name + "_" + key]

        rim = get("rim")
        for method in METHODS:
            if method == "PF_CT" and name + "_PF_CT" not in z:
                continue
            q = np.empty(s.shape + (3,), dtype="f4")
            q[k] = rim
            q[s] = (
                midpoint(surface["Adaptive"][s], surface["Polish"][s])
                if method == "HalfStep"
                else get(method)
            )
            surface[method] = q
            seconds[method] = round(float(get(method + "_seconds")), 5)
        mid = surface["HalfStep"]
        layouts = choose(mid, k, s, get("peaks"))
        digest = str(get("ct_sha256"))
        warnings = int(get("pf_warnings")) if "PF_CT" in surface else None
        p = mid.copy()
        p[s] = get("reference")
    if hashlib.sha256(p.astype("<f4").tobytes()).hexdigest() != info["xyz_sha256"]:
        raise ValueError("Reference differs from the fixed mesh")
    dy, dx = np.gradient(p, axis=(0, 1))
    n = np.cross(dx, dy)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)

    def score(q, grid):
        bad, credit, missing = evaluate(p, n, q, k, s, grid, info["spacing_vox"])
        return bad, describe(bad, credit, missing, grid)

    auto, review = [], []
    for method, q in surface.items():
        auto.append(
            dict(
                case=name,
                method=method,
                **score(q, s)[1],
                cpu_s=seconds[method],
                warnings=warnings if method == "PF_CT" else "",
                ct_sha256=digest,
            )
        )
    crossings = {}
    for panel, (eligible, grid, models) in layouts.items():
        base, base_stats = score(mid, grid)
        answers = {}
        for policy, model in models.items():
            z = np.full(len(model.sites), np.nan)
            for i, (r, c) in enumerate(model.sites):
                if eligible[r, c]:
                    if (r, c) not in crossings:
                        crossings[r, c] = (
                            np.round(
                                2 * intersect(p, k | s, mid[r, c], model.normal[r, c])
                            )
                            / 2
                        )
                    z[i] = crossings[r, c]
            answers[policy] = z
        seen = {(): (base, base_stats)}
        for noise, pair in noisy_pairs(answers, name):
            for count in (1, 2, 5):
                for policy, model in models.items():
                    values = pair[policy][:count]
                    ids = np.flatnonzero(np.isfinite(values))
                    # Use identical cached evaluations for duplicate queries, including all skips.
                    key = tuple((tuple(model.sites[i]), values[i]) for i in ids)
                    if key not in seen:
                        fit = model.apply(mid, ids, values[ids]).astype("f4")
                        seen[key] = score(fit, grid)
                    bad, stats = seen[key]
                    sites = model.sites[:count]
                    review.append(
                        dict(
                            case=name,
                            panel=panel,
                            policy=policy,
                            noise=noise,
                            requests=count,
                            sites=" ".join(f"{r},{c}" for r, c in sites),
                            supported=int(eligible[tuple(sites.T)].sum()),
                            used=len(ids),
                            depths=" ".join(
                                f"{v:g}" if np.isfinite(v) else "NA" for v in values
                            ),
                            before=base_stats["bad"],
                            before_missing=base_stats["missing"],
                            before_score=base_stats["score"],
                            corrected=int((base & ~bad).sum()),
                            added=int((bad & ~base).sum()),
                            **stats,
                        )
                    )
    return auto, review


def report(rows, path, write):
    if write:
        with path.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with path.open() as f:
            for row, archived in zip(rows, csv.DictReader(f), strict=True):
                if {key: str(v) for key, v in row.items() if key != "cpu_s"} != {
                    key: v for key, v in archived.items() if key != "cpu_s"
                }:
                    raise ValueError(f"Mismatch on {row['case']} in {path.name}")
    print(path.name, len(rows), "written" if write else "verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=BUNDLE)
    parser.add_argument("--build", type=Path, nargs=2, metavar=("MESH", "ESTIMATES"))
    parser.add_argument(
        "--out",
        type=Path,
        help="Write two CSV files in a new directory instead of verifying",
    )
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if args.build:
        build(*args.build, args.bundle)
    out = args.out or ROOT / "results"
    if args.out:
        out.mkdir(parents=True, exist_ok=False)
    jobs = [(args.bundle, info) for info in json.loads(MANIFEST.read_text())["cases"]]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        auto, review = zip(*pool.map(run_case, jobs))
    report([r for case in auto for r in case], out / "visible_auto.csv", bool(args.out))
    rows = [r for case in review for r in case]
    report(rows, out / "visible_review.csv", bool(args.out))
    for panel in ("raw", "shadow"):
        for policy in ("usual", "signal"):
            trial = [
                r
                for r in rows
                if r["panel"] == panel
                and r["policy"] == policy
                and r["noise"] == "reference"
                and r["requests"] == 2
            ]
            print(
                panel,
                policy,
                {
                    key: sum(r[key] for r in trial)
                    for key in ("supported", "used", "bad", "added", "failed")
                },
            )


if __name__ == "__main__":
    main()
