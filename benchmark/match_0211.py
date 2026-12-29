"""Replay the five PHerc0211 development tasks with Adaptive on raw CT."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_fill_holes

from lamina.alternative import trace

from . import harness, scroll_cache

REPORT = Path(__file__).resolve().parents[1] / "results" / "match_0211.csv"
METHODS = ("G", "S5", "GF4CmedK", "S5_ft", "GF4CmedK_ft", "RF")


def inputs(folder):
    """Supply only approved coordinates and masks. Verify original task sizes."""
    meta = json.loads((folder / "case.json").read_text())
    with np.load(folder / "arrays.npz", allow_pickle=False) as z:
        known, target = z["K"], z["S"]
        seed = np.where(known[..., None], z["P"], -1.0)
    if (
        known.sum() != meta["known_cells"]
        or target.sum() != meta["target_cells"]
        or (known & target).any()
        or binary_fill_holes(known)[target].all() != (meta["kind"] == "fill")
    ):
        raise ValueError(f"Inconsistent masks in {folder}")
    return meta, seed, known, target


def replay(root, cache):
    refs = harness.published_references(root)
    if refs != json.loads(
        Path(__file__).with_name("reference_scores.json").read_text()
    ):
        raise ValueError(f"Verify the reference rows at revision {harness.REVISION}")
    paths = harness.case_paths(root)
    names = sorted(name for name in paths if name.startswith("pherc0211__"))
    if len(names) != 5:
        raise ValueError("Expected all five PHerc0211 development cases")
    targets = []
    for name in names:
        folder = paths[name]
        meta, seed, known, target = inputs(folder)
        targets.append(set(map(tuple, np.argwhere(target) + meta["origin"])))
        ct, origin = scroll_cache.load_crop(folder, "ct", cache)
        digest = hashlib.sha256(ct).hexdigest()
        pred = trace(seed, known, target, ct, origin).astype("f4")
        del ct
        if (
            not np.array_equal(pred[~target], seed[~target])
            or not np.isfinite(pred[target]).all()
        ):
            raise ValueError(f"Invalid prediction for {name}")
        rows = {key: refs[name][key] for key in METHODS}
        rows["Adaptive"] = harness.evaluate(folder, pred)
        for method, row in rows.items():
            if row["cells"] != meta["target_cells"]:
                raise ValueError(f"Scoring area mismatch for {name}")
            yield {
                "case": name,
                "task": "hole" if meta["kind"] == "fill" else "open_research",
                "known": meta["known_cells"],
                "target": row["cells"],
                "method": method,
                "score": f"{row['score'] * 100:.2f}",
                "coverage_pct": f"{row['coverage'] * 100:.2f}",
                "bad_pct": f"{row['wrong_sheet'] * 100:.2f}",
                "failed": int(row["wrong_sheet"] > 0.10),
                "reference": row.get("source", ""),
                "ct_sha256": digest if method == "Adaptive" else "",
            }
    if (
        targets[0] != targets[1]
        or len(targets[0] & targets[3]) != 288
        or targets[3] & targets[4]
    ):
        raise ValueError("Unexpected PHerc0211 target overlap")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument(
        "--out", type=Path, help="Write a new CSV instead of checking the archive"
    )
    args = parser.parse_args()
    rows = list(replay(args.upstream, args.cache))
    if args.out:
        with args.out.open("x", newline="") as dst:
            writer = csv.DictWriter(dst, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with REPORT.open(newline="") as src:
            if list(csv.DictReader(src)) != [
                {k: str(v) for k, v in r.items()} for r in rows
            ]:
                raise ValueError(
                    "Replay differs from archive. Use --out to inspect a new copy."
                )
    for r in rows:
        if r["method"] == "Adaptive":
            print(r["case"], r["task"], r["score"], r["bad_pct"], r["failed"])


if __name__ == "__main__":
    main()
