"""Fixed comparison on complete collars. Simulation only, no real annotation time."""

import argparse
import csv
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from harness import _signed_error
from replay import trace

from lamina.alternative import trace as adaptive
from lamina.guidance import LIMIT, plan


def load_case(f, work):
    name = f.parent.name
    if name.startswith("pherc1447_w062"):
        from new_a import load_crop
    elif name.startswith("pherc0814_46527"):
        from new_b import load_crop
    elif name.startswith("atlas_"):
        from atlas_panel import load_crop
    else:
        from build_holdouts import load_crop
    return load_crop(f, work / "cache")


def intersect(reference, domain, point, normal):
    """Nearest line/triangle crossing within the permitted display range."""
    r, c = np.where(
        domain[:-1, :-1] & domain[1:, :-1] & domain[:-1, 1:] & domain[1:, 1:]
    )
    a, b, t, d = (
        reference[r + i, c + j].astype(float)
        for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))
    )
    x = np.concatenate((a, a))
    e = np.concatenate((b, t)) - x
    g = np.concatenate((t, d)) - x
    # x + u e + v g = point + normal * h.
    M = np.stack([e, g, -np.broadcast_to(normal, x.shape)], axis=2)
    ok = np.abs(np.linalg.det(M)) > 1e-7
    if not np.any(ok):
        return np.nan
    u, v, h = np.linalg.solve(M[ok], (point - x[ok])[..., None])[..., 0].T
    good = (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (abs(h) <= LIMIT)
    if not good.any():
        return np.nan
    return h[good][abs(h[good]).argmin()]


def measure(p, n, q, known, target, grid, spacing):
    domain = known | target
    inside = np.all(
        (q >= np.maximum(0, p[domain].min(0) - 100)) & (q <= p[domain].max(0) + 100),
        axis=2,
    )
    err = abs(
        _signed_error(
            p[grid].astype(float),
            n[grid].astype(float),
            q.astype(float),
            inside & domain,
        )
    )
    credit = np.nan_to_num(np.clip((spacing / 2 - err) / (spacing / 2 - 2), 0, 1))
    return {
        "score": round(100 * float(credit.mean()), 5),
        "bad_pct": round(100 * (1 - float((err < spacing / 2).mean())), 5),
        "coverage_pct": round(100 * float(np.isfinite(err).mean()), 5),
    }


def runone(f, work, hard=True):
    name = f.parent.name
    meta = json.loads((f.parent / "case.json").read_text())
    with np.load(f) as z:
        k = z["K"]
        s = z["S"]
        seed = np.full((*k.shape, 3), -1.0)
        seed[k] = z["P"][k]
        thin = z["E"]
    ct, o = load_case(f, work)
    t = time.perf_counter()
    base = trace(seed, k, s, ct, o).astype("f4")
    t1 = time.perf_counter()
    q = adaptive(seed, k, s, ct, o).astype("f4")
    t2 = time.perf_counter()
    model = plan(q, k, s)
    t3 = time.perf_counter()
    # All sites are fixed before reading full reference positions.
    sites = tuple(model.sites.T)
    grid = s.copy()
    grid[sites] = False
    with np.load(f) as z:
        p = z["P"]
        n = z["N"]
    h = np.array(
        [intersect(p, k | s, q[r, c], model.normal[r, c]) for r, c in model.sites]
    )
    h = np.round(h * 2) / 2
    jitter = np.random.default_rng(
        int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)
    ).choice([-1.0, 1.0], len(h))
    dest = work / "guided"
    dest.mkdir(exist_ok=True)
    details = {
        "name": name,
        "sites": model.sites.tolist(),
        "depths": [float(x) if np.isfinite(x) else None for x in h],
        "ct_hash": hashlib.sha256(ct).hexdigest(),
        "timings_sec": [t1 - t, t2 - t1, t3 - t2],
    }
    (dest / (name + ".json")).write_text(json.dumps(details, indent=2) + "\n")
    out = []

    def record(method, g, queries=0, accepted=0):
        a = g.astype("f4")
        if not np.array_equal(a[k], seed[k]) or not np.all(np.isfinite(a[s])):
            raise ValueError(
                f"{method} altered a fixed position or proposed invalid coordinates"
            )
        out.append(
            dict(
                case=name,
                method=method,
                queries=queries,
                accepted=accepted,
                scored=int(grid.sum()),
                **measure(p, n, a, k, s, grid, meta["spacing_vox"]),
            )
        )
        np.save(dest / (name + "_" + method + ".npy"), a)

    record("V1", base)
    record("Adaptive", q)
    record("ThinPlate", thin)
    baseline = work / "baseline" / "ct" / (name + ".npy")
    if baseline.exists():
        record("PF_CT", np.load(baseline))
    for ix in (1, 3, 5):
        selected = np.flatnonzero(np.isfinite(h[:ix]))
        depths = h[selected]
        record(f"Guide{ix}", model.apply(q, selected, depths), ix, len(selected))
        shifted = np.clip(depths + jitter[selected], -LIMIT, LIMIT)
        record(f"Jitter{ix}", model.apply(q, selected, shifted), ix, len(selected))
        if hard and ix in (1, 5):
            fixed = k.copy()
            rest = s.copy()
            pins = tuple(model.sites[selected].T)
            given = seed.copy()
            given[pins] = q[pins] + depths[:, None] * model.normal[pins]
            fixed[pins] = True
            rest[pins] = False
            record(f"Refit{ix}", trace(given, fixed, rest, ct, o), ix, len(selected))
    print(
        name, " ".join(f"{row['method']}={row['score']:.2f}" for row in out), flush=True
    )
    return out


def task(args):
    return runone(*args)


if __name__ == "__main__":
    from multiprocessing import Pool

    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("work", type=Path)
    a.add_argument("output", type=Path)
    a.add_argument("--workers", type=int, default=1)
    a.add_argument("--skip-refit", action="store_true")
    args = a.parse_args()
    jobs = [
        (f, args.work, not args.skip_refit)
        for f in sorted((args.work / "cases2").glob("*/arrays.npz"))
    ]
    if not jobs:
        raise ValueError("Missing inputs")
    with Pool(args.workers) as pool:
        rows = [r for batch in pool.map(task, jobs, chunksize=1) for r in batch]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
