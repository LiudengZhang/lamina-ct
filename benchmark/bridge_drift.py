"""Replay drift warnings and an optional two-sided displacement on 28 CT bridges."""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

from lamina import sections
from lamina.bends import cells
from lamina.support import _sample

from . import edge_prior
from . import edge_span as span
from . import edge_span_stress as stress
from . import side_transfer as transfer
from .edge_fit import EdgeVolume
from .review_budget import evaluate, largest

ROOT = span.ROOT
NEW = json.loads(Path(__file__).with_suffix(".json").read_text())
OLD = span.EARLIER + span.PILOT + span.TEST
SHIFTS = (0, -1, 1, -8, 8)
TABLE = ROOT / "results/bridge_drift.csv"


def geometry(mesh):
    cases = []
    for seed in (2026122921, 2026122922):
        cases.extend(transfer.draw(mesh, seed, OLD + cases, width=128))
    if cases != NEW:
        raise ValueError("Changed positions")
    data = {}
    for source in transfer.SOURCES:
        xyz = transfer.get_mesh(mesh, source)
        for case in NEW:
            if case["mesh"] != source["mesh"]:
                continue
            prefix = case["name"] + "_"
            p, k, s = transfer.geometry(case, mesh)
            r, c = case["origin"]
            factor = 2 ** int(case["ct"].split("/")[-1])
            data[prefix + "far"] = (
                xyz[r : r + 80, c + 120 : c + 128] - (factor - 1) / 2
            ) / factor
            data[prefix + "strip"] = p[k]
            data[prefix + "reference"] = p[s]
    return data


def requests(data):
    """Supply two strips, a case key and optional cached fits. Never supply hidden XYZ."""
    with np.load(stress.BUNDLE) as shifted:
        for row in span.panels():
            group, case = row[:2]
            bundle, seed, known, target = row[-4:]
            for d in SHIFTS:
                name = case["name"]
                if d == 0:
                    old = bundle, name + "_opp8_"
                elif group == "test":
                    old = shifted, f"{name}_{d}_"
                else:
                    old = None
                yield case, d, (seed, known, target), old
    for case in NEW:
        prefix = case["name"] + "_"
        args = span.inputs(data[prefix + "strip"], data[prefix + "far"])
        for d in SHIFTS:
            yield case, d, args, None


def inputs(args, d):
    return stress.shifted(*args[:2], d) if d else (args[0].copy(), *args[1:])


def solve(cache, case, args):
    vol = EdgeVolume(cache, key=case["ct"])
    start = time.process_time()
    result = span.fit("opp8", *args, vol)
    cpu = time.process_time() - start - vol.read_cpu
    return {
        "V1": result[args[2]].astype("<f4"),
        "cpu_s": round(cpu, 5),
        "blocks": len(vol.seen),
        "ct_sha256": vol.digest.hexdigest(),
    }


def observe(raw, k, s):
    start = time.process_time()
    g = sections.phase_paths(sections.lines(raw, k, s, "right"))
    sections.drift(g.sum(1))
    return {"g": g.astype("<f4"), "check_s": round(time.process_time() - start, 6)}


def build(mesh, cache, dest):
    dest.mkdir(parents=True, exist_ok=False)
    data = geometry(mesh)
    phase = {}
    for case, d, args, old in requests(data):
        prefix = f"{case['name']}_{d}_"
        a, k, s = inputs(args, d)
        if old is None:
            fit = solve(cache, case, (a, k, s))
            data.update({prefix + key: v for key, v in fit.items()})
            a[s] = fit["V1"]
        else:
            a[s] = old[0][old[1] + "V1"]
        vol = EdgeVolume(cache, key=case["ct"])
        report, raw = _sample(a, k, s, vol, (0, 0, 0))
        rec = observe(raw, k, s)
        rec.update(
            reason=report["reason"], black=report["black"], weak_area=report["largest"]
        )
        phase.update({prefix + key: v for key, v in rec.items()})
        print(prefix, flush=True)
    save(dest, data, phase)


def save(dest, data, phase):
    for group, cases in (("dev", OLD), ("next", NEW)):
        names = tuple(case["name"] + "_" for case in cases)
        arrays = {k: v for k, v in data.items() if k.startswith(names)}
        with (dest / f"bridge_{group}.npz").open("xb") as f:
            np.savez_compressed(f, **arrays)
    with (dest / "bridge_phase.npz").open("xb") as f:
        np.savez_compressed(f, **phase)


def panels(data):
    for row in span.panels():
        _, case, p, n, k, s, _, _, _, seed, known, target = row
        yield "dev", case, p, n, k, s, (seed, known, target)
    # strip_cases needs a proposal to reconstruct its original one-sided grid.
    geom = {}
    for case in NEW:
        prefix = case["name"] + "_"
        for key in ("strip", "reference"):
            geom[prefix + key] = data[prefix + key]
        geom[prefix + "V1"] = data[prefix + "0_V1"]
    for group, case, p, n, k, s, _, _ in edge_prior.strip_cases(geom, NEW, "next"):
        prefix = case["name"] + "_"
        yield (
            group,
            case,
            p,
            n,
            k,
            s,
            span.inputs(geom[prefix + "strip"], data[prefix + "far"]),
        )


def score(p, n, k, s, case, xyz):
    """Score on the original domain. No extra strip triangles."""
    q = np.where(k[..., None], p, -1.0).astype("f4")
    q[s] = xyz
    return evaluate(p, n, q, k, s, s, case["spacing_vox"])


def replay(folder=ROOT / "examples", maps=None):
    with (
        np.load(folder / "bridge_dev.npz") as dev,
        np.load(folder / "bridge_next.npz") as new,
        np.load(folder / "bridge_phase.npz") as phase,
        np.load(span.BUNDLE) as clean,
        np.load(stress.BUNDLE) as noisy,
    ):
        for group, case, p, n, k, s, args in panels(new):
            name = case["name"]
            for d in SHIFTS:
                prefix = f"{name}_{d}_"
                z, key = (new if group == "next" else dev), prefix
                if group == "dev" and not d:
                    z, key = clean, name + "_opp8_"
                elif case in span.TEST:
                    z = noisy
                full, known, target = inputs(args, d)
                full[target] = z[key + "V1"]
                g = phase[prefix + "g"].astype(float)
                median, values = sections.drift(g.sum(1))
                weak = str(phase[prefix + "reason"])

                bad, quality, missing = score(p, n, k, s, case, full[target])
                start = time.process_time()
                adjusted = sections.balance(full, known, target, g, "right")
                elapsed = time.process_time() - start
                adjusted[target] = adjusted[target].astype("f4")
                attempt, trial_quality, miss = score(p, n, k, s, case, adjusted[target])
                if maps is not None and d == 0 and group == "next":
                    maps.append(
                        (name, bad[s].reshape(80, 80), attempt[s].reshape(80, 80))
                    )
                yield {
                    "group": group,
                    "case": name,
                    "shift": d,
                    "bad": int(bad.sum()),
                    "failed": int(10 * bad.sum() > s.sum()),
                    "score": quality,
                    "missing": missing,
                    "largest": largest(bad),
                    "weak": weak,
                    "black": int(phase[prefix + "black"]),
                    "weak_area": int(phase[prefix + "weak_area"]),
                    "median": round(median, 5),
                    "row": int(values.argmax() + 8),
                    "drift": int(median >= 8),
                    "warn": int(median >= 8 or weak != "none"),
                    "bends": len(cells(full, known | target, target)),
                    "trial_bends": len(cells(adjusted, known | target, target)),
                    "balance_s": round(elapsed, 6),
                    "trial_score": trial_quality,
                    "trial_bad": int(attempt.sum()),
                    "trial_missing": miss,
                    "trial_largest": largest(attempt),
                    "trial_failed": int(10 * attempt.sum() > s.sum()),
                    "fixed": int((bad & ~attempt).sum()),
                    "added": int((~bad & attempt).sum()),
                    "cpu_s": round(float(z[key + "cpu_s"]), 5),
                    "check_s": round(float(phase[prefix + "check_s"]), 6),
                    "blocks": int(z[key + "blocks"]),
                    "ct_sha256": str(z[key + "ct_sha256"]),
                }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build", nargs=2, type=Path, metavar=("MESH", "CT"))
    ap.add_argument("--folder", type=Path, default=ROOT / "examples")
    ap.add_argument("--csv", type=Path)
    ap.add_argument("--figure", type=Path)
    args = ap.parse_args()
    if args.build:
        build(*args.build, args.folder)
    maps = [] if args.figure else None
    rows = list(replay(args.folder, maps))
    if args.figure:
        from .bridge_demo import figure

        figure(maps, args.figure)
    if args.csv:
        with args.csv.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    else:
        with TABLE.open() as f:
            for row, old in zip(rows, csv.DictReader(f), strict=True):
                if any(
                    str(v) != old[k]
                    for k, v in row.items()
                    if k not in ("check_s", "cpu_s", "balance_s")
                ):
                    raise ValueError(f"Changed result {row['case']} {row['shift']}")
    for group in ("dev", "next"):
        for d in SHIFTS:
            a = [r for r in rows if r["group"] == group and r["shift"] == d]
            print(
                group,
                d,
                "failures",
                sum(r["failed"] for r in a),
                "of",
                len(a),
                "flagged failures/passes",
                [(sum(r["failed"] == f and r["warn"] for r in a)) for f in (1, 0)],
                "balance fixes/losses",
                [
                    sum(r["failed"] == f and r["trial_failed"] != f for r in a)
                    for f in (1, 0)
                ],
            )


if __name__ == "__main__":
    main()
