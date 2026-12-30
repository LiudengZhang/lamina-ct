"""One simulated correction on a full bridge. Keep all skipped cases."""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

from lamina import bridge_mark as mark
from lamina import flow, sections, transverse

from . import cross_bridge as cb
from .review_budget import evaluate, intersect, largest

NEW = json.loads(Path(__file__).with_suffix(".json").read_text())
OLD = cb.OLD + cb.NEW
BUNDLE = cb.EXAMPLES / "bridge_mark.npz"
TABLE = cb.ROOT / "results/bridge_mark.csv"
FEATURES = ("sites", "drift", "visible", "rays", "floor", "seconds")
METHODS = ("center", "drift", "near", "bounded")


def reopen(case, points):
    """One float32 level-zero tifxyz export followed by selected-level import."""
    factor = 2 ** int(case["ct"].split("/")[-1])
    off = (factor - 1) / 2
    return ((points * factor + off).astype("f4").astype(float) - off) / factor


def previous():
    for group in ("dev", "new"):
        for (case, d, key, args, g, ref, cpu), data in cb.trials(cb.EXAMPLES, group):
            if not d:
                q = sections.balance(*args, g, "right", extra=data[key + "extra"])
                t = args[2]
                q[t] = reopen(case, q[t])
                yield case, q, *args[1:], ref


def additional(mesh, cache):
    cases = []
    for seed in (2026123004, 2026123005, 2026123006):
        cases.extend(cb.transfer.draw(mesh, seed, OLD + cases, width=128))
    if cases != NEW:
        raise ValueError("Changed window draw")
    for case in NEW:
        p, k, s = cb.transfer.geometry(case, mesh)
        source = next(x for x in cb.transfer.SOURCES if x["mesh"] == case["mesh"])
        xyz = cb.transfer.get_mesh(mesh, source)
        r, c = case["origin"]
        factor = 2 ** int(case["ct"].split("/")[-1])
        far = (xyz[r : r + 80, c + 120 : c + 128] - (factor - 1) / 2) / factor
        a, b, t = cb.bd.span.inputs(p[k], far)
        fit = cb.bd.solve(cache, case, (a, b, t))
        a[t] = fit["V1"]
        samples = cb.profiles(case, cache, a, b, t)
        cross = sections.balance(
            a,
            b,
            t,
            sections.phase_paths(samples),
            "right",
            extra=transverse.correction(samples),
        )
        yield (
            case,
            {
                "strip": p[k],
                "far": far,
                "reference": p[s],
                "V1": reopen(case, cross[t]).astype("f4"),
                "cpu_s": fit["cpu_s"],
                "ct_sha256": fit["ct_sha256"],
            },
        )


def later(data):
    for case in NEW:
        key = case["name"] + "_"
        _, _, p, n, k, s, _, _ = next(cb.strip_cases(data, [case], "new"))
        q, b, t = cb.bd.span.inputs(data[key + "strip"], data[key + "far"])
        q[t] = data[key + "V1"]
        yield case, q, b, t, (p, n, k, s)


def freeze(data, cache):
    for source in (previous(), later(data)):
        for case, q, b, t, _ in source:
            samples = cb.profiles(case, cache, q, b, t)
            start = time.process_time()
            obs = mark.observe(samples)
            obs["seconds"] = round(time.process_time() - start, 6)
            data.update({case["name"] + "_" + k: v for k, v in obs.items()})
    return data


def simulate(case, q, b, t, ref, obs):
    p, n, k, s = ref
    grid = s.copy()
    norm = flow.axes(q, b | t)[t[b | t]].reshape(80, 80, 3)
    points = q[t].reshape(80, 80, 3)
    answers = []
    for i, j in obs["sites"]:
        if i < 0:
            answers.append(np.nan)
            continue
        grid[8 + i, 48 + j] = False
        answers.append(np.rint(intersect(p, k | s, points[i, j], norm[i, j])))

    def score(y):
        v = np.where(k[..., None], p, -1.0).astype("f4")
        v[s] = reopen(case, y[t])
        return evaluate(p, n, v, k, s, grid, case["spacing_vox"])

    base, _, missing = score(q)
    total = int(grid.sum())
    for method, idx in zip(METHODS, [0, 1, 2, 2], strict=True):
        i, j = obs["sites"][idx]
        answer = answers[idx]
        for err in cb.bd.SHIFTS:
            z = answer + err
            if i < 0 or not obs["visible"][i, j]:
                status = "no_site"
            elif not np.isfinite(answer):
                status = "no_hit"
            elif err == 0 and not mark.permitted(obs, idx, answer):
                status = "dark_answer"
            elif abs(z) > mark.LIMIT:
                status = "outside"
            elif not mark.permitted(obs, idx, z):
                status = "dark_shift"
            else:
                status = "applied"
            if status == "applied":
                start = time.process_time()
                field = mark.move(obs, idx, z, bounded=method == "bounded")
                y = mark.apply(q, b, t, "right", field)
                seconds = round(time.process_time() - start, 6)
                np.testing.assert_array_equal(q[~t], y[~t])
                bad, _, miss = score(y)
            else:
                bad, miss, seconds = base, missing, 0.0
            yield {
                "group": "next" if case in NEW else "dev",
                "case": case["name"],
                "method": method,
                "error": err,
                "row": i,
                "col": j,
                "answer": answer,
                "status": status,
                "total": total,
                "base": int(base.sum()),
                "bad": int(bad.sum()),
                "missing": missing,
                "after_missing": miss,
                "cluster": largest(base),
                "after_cluster": largest(bad),
                "fixed": int((base & ~bad).sum()),
                "added": int((bad & ~base).sum()),
                "select_s": float(obs["seconds"]),
                "move_s": seconds,
            }


def replay(path):
    with np.load(path) as data:
        for source in (previous(), later(data)):
            for case, q, b, t, ref in source:
                obs = {k: data[case["name"] + "_" + k] for k in FEATURES}
                yield from simulate(case, q, b, t, ref, obs)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bundle", type=Path, default=BUNDLE)
    ap.add_argument("--build", type=Path, nargs=2, metavar=("MESH", "CACHE"))
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()
    if args.build:
        data = {
            case["name"] + "_" + k: v
            for case, fit in additional(*args.build)
            for k, v in fit.items()
        }
        with args.bundle.open("xb") as f:
            np.savez_compressed(f, **freeze(data, args.build[1]))
    rows = list(replay(args.bundle))
    if args.csv:
        with args.csv.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    else:
        with TABLE.open() as f:
            for r, z in zip(rows, csv.DictReader(f), strict=True):
                if any(str(v) != z[k] for k, v in r.items() if not k.endswith("_s")):
                    raise ValueError(f"Result changed {r}")
        print(len(rows), "paired trials verified")


if __name__ == "__main__":
    main()
