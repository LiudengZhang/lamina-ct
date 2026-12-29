"""Score the PHerc0139 matched panel, including a small offline coordinate replay."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from lamina import cli
from lamina.halfstep import midpoint

from .harness import evaluate
from .match_cases import check_control, masks
from .match_reference import load

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "examples" / "match.npz"
RESULTS = ROOT / "results" / "match.csv"
PUBLISHED = ("G", "S5", "GF4CmedK", "RF", "E")
SOLVERS = ("Adaptive", "V1", "Polish")
SEEN = {("0139_w056", 1), ("0139_w059", 2)}


def previous(case):
    return (case["surface"], case["location"]) in SEEN


def transition(a, b):
    before = a["wrong_sheet"] > 0.10
    after = b["wrong_sheet"] > 0.10
    if before:
        return "both_fail" if after else "rescued"
    return "regressed" if after else "both_pass"


def build(mesh, predictions, dest):
    """Keep just the chart coordinates needed for scoring, no CT samples."""
    pack = {}
    for i, (name, row) in enumerate(load().items()):
        design = row["case"]
        k, s = masks(design)
        p = mesh / name
        meta = json.loads((p / "case.json").read_text())
        if any(meta[key] != value for key, value in design.items()):
            raise ValueError("Different chart or inputs")
        with np.load(p / "arrays.npz") as z:
            for mask, key in ((k, "K"), (s, "S")):
                np.testing.assert_array_equal(mask, z[key])
            data = {"P": z["P"][k | s], "N": z["N"][s], "E": z["E"][s]}
        with np.load(predictions / (name + ".npz")) as z:
            data.update({method: z[method] for method in SOLVERS})
        note = json.loads((predictions / (name + ".json")).read_text())
        data["ct"] = np.array(note["ct_sha256"])
        data["name"] = np.array(name)
        pack.update({f"{i}_{key}": value for key, value in data.items()})
    with dest.open("xb") as f:
        np.savez_compressed(f, **pack)


def unpack(z, i, case):
    def read(key):
        return z[f"{i}_{key}"]

    if read("name").item() != case["name"]:
        raise ValueError("Panel order changed")
    k, s = masks(case)
    shape = (*s.shape, 3)
    p = np.full(shape, -1, "f4")
    n = np.zeros(shape, "f4")
    p[k | s] = read("P")
    n[s] = read("N")
    proposals = {}
    for method in ("E", *SOLVERS):
        q = np.full(shape, -1, "f4")
        q[k] = p[k]
        xyz = read(method)
        if xyz.shape != (int(s.sum()), 3) or not np.isfinite(xyz).all():
            raise ValueError("Invalid target values")
        q[s] = xyz
        proposals[method] = q
    proposals["HalfStep"] = midpoint(proposals["Adaptive"], proposals["Polish"])
    return p, n, k, s, proposals, read("ct").item()


def export(out, case, p, k, s, proposals):
    folder = out / case["name"]
    folder.mkdir()
    meta = {"scale": [case["pitch_um"] / 47.46] * 2}
    data = {"Input": np.where(k[..., None], p, -1), **proposals, "Reference": p}
    for label, xyz in data.items():
        fn = folder / (label + ".tifxyz")
        cli._write(fn, xyz, meta, None)
        np.testing.assert_array_equal(cli._sheet(fn)[0], xyz)
    (folder / "case.json").write_text(json.dumps(case, indent=2) + "\n")


def replay(bundle, out=None):
    if out:
        out.mkdir(parents=True)
        (out / "CREDITS.txt").write_text(
            "PHerc0139, 9.362 um L0. G. Angelotti et al., Vesuvius Challenge, 2026. CC BY-NC 4.0. See https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\nRectoLocalScrollSolvers benchmark and thin plate by nestorvfx. Input has missing targets. Reference is held out for scoring. E is the thin plate. Local crops only.\n"
        )
    rows = []
    with np.load(bundle, allow_pickle=False) as z, TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for i, (name, record) in enumerate(load().items()):
            case = record["case"]
            p, n, k, s, proposals, ct = unpack(z, i, case)
            np.savez(folder / "arrays.npz", P=p, N=n, K=k, S=s)
            (folder / "case.json").write_text(json.dumps(case))
            if out:
                export(out, case, p, k, s, proposals)
            test = evaluate(folder, proposals["E"])
            check_control(test, record["E"])
            for method in (*PUBLISHED, *SOLVERS, "HalfStep"):
                metrics = (
                    record[method].copy()
                    if method in PUBLISHED
                    else evaluate(folder, proposals[method])
                )
                source = metrics.pop("source", "local")
                rows.append(
                    dict(
                        case=name,
                        location=f"{case['surface']}_L{case['location']}",
                        development_overlap=int(previous(case)),
                        method=method,
                        **metrics,
                        vs_G=transition(record["G"], metrics),
                        vs_S5=transition(record["S5"], metrics),
                        vs_GF4CmedK=transition(record["GF4CmedK"], metrics),
                        source=source,
                        ct_sha256=ct if source == "local" else "",
                    )
                )
    return rows


def summary(rows):
    for group in ("all", "other"):
        for method in (*PUBLISHED, *SOLVERS, "HalfStep"):
            subset = [
                r
                for r in rows
                if r["method"] == method
                and (group == "all" or not r["development_overlap"])
            ]
            scores = np.array([r["score"] for r in subset])
            failed = sum(r["wrong_sheet"] > 0.1 for r in subset)
            worst = max(r["wrong_sheet"] for r in subset)
            print(
                f"{group:5} {method:10} n={len(scores):2}  score={100 * scores.mean():6.3f}  failures={failed}  max={worst:.2%}"
            )
            if method == "Adaptive":
                for base in ("G", "S5", "GF4CmedK"):
                    paired = [r["vs_" + base] for r in subset]
                    good = paired.count("rescued")
                    bad = paired.count("regressed")
                    total = good + paired.count("both_fail")
                    rescue = (
                        f"rescued {good} of {total}"
                        if total
                        else "no failures to recover"
                    )
                    print(
                        f"  vs {base:10} {rescue}   new failures {bad} of {bad + paired.count('both_pass')}"
                    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mesh", type=Path)
    ap.add_argument("--predictions", type=Path)
    ap.add_argument("--bundle", type=Path)
    ap.add_argument("--csv", type=Path)
    ap.add_argument(
        "--out", type=Path, help="Export all 12 local comparison sets as tifxyz"
    )
    args = ap.parse_args()
    if args.mesh or args.predictions:
        if not (args.mesh and args.predictions and args.bundle):
            ap.error("To rebuild, supply --mesh, --predictions and a new --bundle")
        build(args.mesh, args.predictions, args.bundle)
    path = args.bundle or BUNDLE
    print("Bundle SHA-256", hashlib.sha256(path.read_bytes()).hexdigest())
    rows = replay(path, args.out)
    if args.csv:
        with args.csv.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with RESULTS.open(newline="") as f:
            expected = list(csv.DictReader(f))
        if expected != [{k: str(v) for k, v in row.items()} for row in rows]:
            raise ValueError(
                "Replayed metrics or CT hashes differ from results/match.csv"
            )
        print("All published and local rows agree with results/match.csv")
    summary(rows)


if __name__ == "__main__":
    main()
