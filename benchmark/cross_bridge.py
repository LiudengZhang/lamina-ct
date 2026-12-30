"""Paired replay of transverse refinement on complete two-strip bridges."""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

from lamina import sections, transverse
from lamina.bends import cells
from lamina.support import _sample

from . import bridge_drift as bd
from . import side_transfer as transfer
from .edge_fit import EdgeVolume
from .edge_prior import strip_cases
from .review_budget import largest

ROOT = bd.ROOT
OLD = bd.OLD + bd.NEW
NEW = json.loads(Path(__file__).with_suffix(".json").read_text())
TABLE = ROOT / "results/cross_bridge.csv"
EXAMPLES = ROOT / "examples"


def earlier():
    """Read the same saved surfaces scored in bridge_drift."""
    with (
        np.load(EXAMPLES / "bridge_dev.npz") as dev,
        np.load(EXAMPLES / "bridge_next.npz") as new,
        np.load(EXAMPLES / "bridge_phase.npz") as phase,
        np.load(bd.span.BUNDLE) as clean,
        np.load(bd.stress.BUNDLE) as noisy,
    ):
        for group, case, p, n, k, s, args in bd.panels(new):
            for d in bd.SHIFTS:
                prefix = case["name"] + f"_{d}_"
                data, key = (new if group == "next" else dev), prefix
                if group == "dev" and not d:
                    data, key = clean, case["name"] + "_opp8_"
                elif case in bd.span.TEST:
                    data = noisy
                a, b, t = bd.inputs(args, d)
                a[t] = data[key + "V1"]
                yield (
                    case,
                    d,
                    prefix,
                    (a, b, t),
                    phase[prefix + "g"],
                    (p, n, k, s),
                    float(data[key + "cpu_s"]),
                )


def geometry(mesh):
    cases = []
    for seed in (2026123001, 2026123002, 2026123003):
        cases.extend(transfer.draw(mesh, seed, OLD + cases, width=128))
    if cases != NEW:
        raise ValueError("Different window draw")
    for source in transfer.SOURCES:
        xyz = transfer.get_mesh(mesh, source)
        for case in NEW:
            if case["mesh"] != source["mesh"]:
                continue
            p, k, s = transfer.geometry(case, mesh)
            r, c = case["origin"]
            scale = 2 ** int(case["ct"].split("/")[-1])
            far = (xyz[r : r + 80, c + 120 : c + 128] - (scale - 1) / 2) / scale
            yield case, {"strip": p[k], "far": far, "reference": p[s]}


def measure(samples):
    start = time.process_time()
    step = transverse.correction(samples)
    return {"extra": step, "seconds": round(time.process_time() - start, 6)}


def profiles(case, cache, a, b, t):
    volume = EdgeVolume(cache, key=case["ct"])
    _, raw = _sample(a, b, t, volume, (0, 0, 0))
    return sections.lines(raw, b, t, "right")


def save(dest, old, new):
    for name, arrays in [("dev", old), ("1447", new), ("1667", new)]:
        with (dest / f"cross_{name}.npz").open("xb") as f:
            np.savez_compressed(
                f,
                **{
                    k: v
                    for k, v in arrays.items()
                    if name == "dev" or k.startswith("pherc" + name + "_")
                },
            )


def build(mesh, cache, dest):
    dest.mkdir(exist_ok=False, parents=True)
    old, new = {}, {}
    for case, _, prefix, args, g, _, _ in earlier():
        samples = profiles(case, cache, *args)
        np.testing.assert_allclose(sections.phase_paths(samples), g, atol=1e-5)
        old.update({prefix + k: v for k, v in measure(samples).items()})
    for case, geo in geometry(mesh):
        key = case["name"] + "_"
        new.update({key + k: v for k, v in geo.items()})
        args = bd.span.inputs(geo["strip"], geo["far"])
        for d in bd.SHIFTS:
            prefix = key + str(d) + "_"
            a, b, t = bd.inputs(args, d)
            fit = bd.solve(cache, case, (a, b, t))
            a[t] = fit["V1"]
            samples = profiles(case, cache, a, b, t)
            fit["g"] = sections.phase_paths(samples).astype("f4")
            fit.update(measure(samples))
            new.update({prefix + k: v for k, v in fit.items()})
    save(dest, old, new)


def additional(folder):
    for case in NEW:
        scan = case["name"].split("_")[0][5:]
        key = case["name"] + "_"
        with np.load(folder / f"cross_{scan}.npz") as data:
            geo = {key + k: data[key + k] for k in ("strip", "reference")}
            geo[key + "V1"] = data[key + "0_V1"]
            _, _, p, n, k, s, _, _ = next(strip_cases(geo, [case], "new"))
            args = bd.span.inputs(geo[key + "strip"], data[key + "far"])
            for d in bd.SHIFTS:
                prefix = key + str(d) + "_"
                a, b, t = bd.inputs(args, d)
                a[t] = data[prefix + "V1"]
                yield (
                    (
                        case,
                        d,
                        prefix,
                        (a, b, t),
                        data[prefix + "g"],
                        (p, n, k, s),
                        float(data[prefix + "cpu_s"]),
                    ),
                    data,
                )


def trials(folder, group):
    if group == "dev":
        with np.load(folder / "cross_dev.npz") as old:
            for record in earlier():
                yield record, old
    else:
        yield from additional(folder)


def pair(args, g, extra):
    a, b, t = args
    for step in (None, extra):
        proposal = sections.balance(a, b, t, g, "right", extra=step)
        proposal[t] = proposal[t].astype("f4")
        yield proposal


def replay(folder, group, maps=None):
    for (case, d, prefix, args, g, ref, cpu), data in trials(folder, group):
        _, b, t = args
        s = ref[-1]
        row = {
            "group": group,
            "case": case["name"],
            "shift": d,
            "fit_s": cpu,
            "extra_s": float(data[prefix + "seconds"]),
        }
        errors = []
        for label, proposal in zip(
            ("balance", "cross"), pair(args, g, data[prefix + "extra"]), strict=True
        ):
            bad, quality, miss = bd.score(*ref, case, proposal[t])
            errors.append(bad[s].reshape(80, 80))
            for k, v in [
                ("bad", int(bad.sum())),
                ("failed", int(10 * bad.sum() > s.sum())),
                ("missing", miss),
                ("score", quality),
                ("largest", largest(bad)),
                ("bends", len(cells(proposal, b | t, t))),
            ]:
                row[label + "_" + k] = v
        old, new = errors
        if maps is not None and d == 0:
            maps.append((case["name"], old, new))
        row["fixed"] = int((old & ~new).sum())
        row["added"] = int((new & ~old).sum())
        yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=EXAMPLES)
    parser.add_argument("--build", type=Path, nargs=2, metavar=("MESH", "CACHE"))
    parser.add_argument("--group", choices=("dev", "new"))
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    if args.build:
        build(*args.build, args.folder)
    groups = [args.group] if args.group else ["dev", "new"]
    rows = [r for group in groups for r in replay(args.folder, group)]
    if args.csv:
        with args.csv.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    else:
        with TABLE.open() as f:
            saved = [r for r in csv.DictReader(f) if r["group"] in groups]
        for r, z in zip(rows, saved, strict=True):
            if any(
                str(v) != z[k] for k, v in r.items() if k not in ("fit_s", "extra_s")
            ):
                raise ValueError(f"Changed result {r['case']} {r['shift']}")
    for group in groups:
        for d in bd.SHIFTS:
            selected = [r for r in rows if r["group"] == group and r["shift"] == d]
            print(
                group,
                d,
                {
                    key: sum(r[key] for r in selected)
                    for key in ("balance_failed", "cross_failed", "fixed", "added")
                },
            )


if __name__ == "__main__":
    main()
