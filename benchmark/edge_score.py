"""Score small side extensions and reproduce the paired comparisons without CT."""

import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from .edge_cases import load, masks
from .harness import evaluate
from .match_cases import check_control
from .match_reference import load as holes
from .match_score import PUBLISHED, export, transition

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "examples/edges.npz"
TABLE = ROOT / "results/edges.csv"


def center(case):
    return (case["surface"], *(v + case["extent"] // 2 for v in case["origin"]))


def build(mesh, predictions, bundle):
    pack = {}
    for name, row in load().items():
        case = row["case"]
        k, s = masks(case)
        if json.loads((mesh / name / "case.json").read_text()) != case:
            raise ValueError("Wrong upstream task")
        with (
            np.load(mesh / name / "arrays.npz") as z,
            np.load(predictions / (name + ".npz")) as pred,
        ):
            np.testing.assert_array_equal(z["K"], k)
            np.testing.assert_array_equal(z["S"], s)
            pack[name + "_P"] = z["P"][k | s]
            pack[name + "_N"] = z["N"][s]
            pack[name + "_E"] = z["E"][s]
            for key in ("V1", "ct_sha256", "cpu_s", "blocks"):
                pack[name + "_" + key] = pred[key]
    with bundle.open("xb") as f:
        np.savez_compressed(f, **pack)


def unpack(data, case):
    name = case["name"]
    k, s = masks(case)
    p = np.full((*s.shape, 3), -1, dtype="f4")
    n = np.zeros_like(p)
    p[k | s] = data[name + "_P"]
    n[s] = data[name + "_N"]
    methods = {}
    for key in ("E", "V1"):
        xyz = data[name + "_" + key]
        if xyz.shape != (s.sum(), 3) or not np.isfinite(xyz).all():
            raise ValueError("Invalid target coordinates")
        q = np.full_like(p, -1)
        q[k], q[s] = p[k], xyz
        methods[key] = q
    return p, n, k, s, methods


def replay(bundle=BUNDLE, out=None):
    if out:
        out.mkdir(parents=True, exist_ok=False)
        (out / "CREDITS.txt").write_text(
            "PHerc0139 t2, L0, 9.362 um. G. Angelotti et al., Vesuvius Challenge, 2026. "
            "CC BY-NC 4.0. Cases and thin plate by nestorvfx. Local crops only.\n"
            "https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\n"
        )
    earlier = {center(row["case"]) for row in holes().values()}
    with np.load(bundle) as z, TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name, row in load().items():
            case = row["case"]
            p, n, k, s, methods = unpack(z, case)
            if out:
                export(out, case, p, k, s, methods)
                for filename, mask in (("known.png", k), ("solve.png", s)):
                    Image.fromarray(mask.astype("u1") * 255).save(out / name / filename)
            (folder / "case.json").write_text(json.dumps(case))
            np.savez(folder / "arrays.npz", P=p, N=n, K=k, S=s)
            check_control(evaluate(folder, methods["E"]), row["E"])
            for key in (*PUBLISHED, "V1"):
                live = key == "V1"
                metrics = evaluate(folder, methods[key]) if live else row[key].copy()
                source = metrics.pop("source", "local")
                yield {
                    "case": name,
                    "center": "_".join(map(str, center(case))),
                    "prior_hole_center": int(center(case) in earlier),
                    "method": key,
                    **metrics,
                    **{
                        "vs_" + base: transition(row[base], metrics)
                        for base in ("G", "S5", "GF4CmedK")
                    },
                    "source": source,
                    "published_s": row["published_seconds"].get(key, ""),
                    **{
                        v: z[name + "_" + v].item() if live else ""
                        for v in ("cpu_s", "blocks", "ct_sha256")
                    },
                }


def summary(rows):
    for group in ("all", "prior", "other"):
        panel = [
            r
            for r in rows
            if group == "all" or bool(r["prior_hole_center"]) == (group == "prior")
        ]
        print(group, len(panel) // 6, "cases")
        for method in (*PUBLISHED, "V1"):
            sub = [r for r in panel if r["method"] == method]
            score, coverage, bad = (
                100 * np.mean([r[key] for r in sub])
                for key in ("score", "coverage", "wrong_sheet")
            )
            worst = 100 * max(r["wrong_sheet"] for r in sub)
            failures = sum(r["wrong_sheet"] > 0.1 for r in sub)
            print(
                method,
                f"score {score:.3f} coverage {coverage:.3f} mean bad {bad:.3f} worst {worst:.3f} failed {failures}",
            )
        local = [r for r in panel if r["method"] == "V1"]
        for base in ("G", "S5", "GF4CmedK"):
            states = [r["vs_" + base] for r in local]
            print(
                base,
                "rescued",
                states.count("rescued"),
                "of",
                states.count("rescued") + states.count("both_fail"),
                "regressed",
                states.count("regressed"),
                "of",
                states.count("regressed") + states.count("both_pass"),
            )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build", type=Path, nargs=2, metavar=("MESH", "PREDICTIONS"))
    ap.add_argument("--bundle", type=Path, default=BUNDLE)
    ap.add_argument(
        "--csv",
        type=Path,
        help="Write a new table instead of checking the archived rows",
    )
    ap.add_argument(
        "--out", type=Path, help="New directory for 52 local inspection meshes"
    )
    args = ap.parse_args()
    if args.build:
        build(*args.build, args.bundle)
    rows = list(replay(args.bundle, args.out))
    if args.csv:
        with args.csv.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with TABLE.open() as f:
            for r, old in zip(rows, csv.DictReader(f), strict=True):
                if any(
                    str(value) != old[key] for key, value in r.items() if key != "cpu_s"
                ):
                    raise ValueError("Edge replay changed for " + r["case"])
        print(len(rows), "verified rows")
    summary(rows)


if __name__ == "__main__":
    main()
