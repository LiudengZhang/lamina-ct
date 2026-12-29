"""Replay all 24 follow-up holes from the same masks as the original benchmark."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from replay import evaluate, load, trace
from scipy.ndimage import map_coordinates


def replay_holes(work, report):
    manifest = json.loads(Path(__file__).with_name("hole_sites.json").read_text())
    checks = json.loads(Path(__file__).with_name("hole_checks.json").read_text())
    records = []
    outputs = work / "outputs"
    outputs.mkdir(exist_ok=True)
    if len(checks) != 24:
        raise ValueError("Expected 24 pinned validation cases")
    for name, expected in sorted(checks.items()):
        f = work / "cases2" / name / "arrays.npz"
        meta, ct, origin, seed, known, target = load(f, work)
        scroll = name[5:9]
        source = manifest["scrolls"][scroll]
        if meta["origin"] != source["origins"][meta["location"]]:
            raise ValueError(f"{name}: unexpected chart origin")
        if hashlib.sha256(ct.tobytes()).hexdigest() != expected["ct_uint8_sha256"]:
            raise ValueError(f"{name}: CT data do not match the original run")
        pred = trace(seed, known, target, ct, origin).astype("f4")
        baseline_file = work / "baseline" / "ct" / (name + ".npy")
        baseline = np.load(baseline_file)
        flags = json.loads(baseline_file.with_suffix(".json").read_text())["flags"]
        with np.load(f) as arrays:
            draft = arrays["E"]
            for key, mask in [("zero_known", known), ("zero_target", target)]:
                xyz = arrays["P"][mask]
                signal = map_coordinates(
                    ct, (xyz - origin).T[::-1], order=1, output=np.float64
                )
                if int((signal == 0).sum()) != expected[key]:
                    raise ValueError(f"{name}: unexpected masked CT samples")
        for method, q in [("Lamina", pred), ("ThinPlate", draft), ("PF_ct", baseline)]:
            if not np.array_equal(seed[known], q[known]):
                raise ValueError(f"{name}: changes to approved cells")
            metrics = evaluate(f.parent, q)
            record = {
                "scroll": scroll,
                "case": name,
                "split": "followup_holes",
                "method": method,
                "flag": " | ".join(map(str, flags)) if method == "PF_ct" else "",
                **metrics,
            }
            records.append(record)
        np.save(outputs / (name + ".npy"), pred)
        print(name, flush=True)
        del ct
    report.parent.mkdir(parents=True, exist_ok=True)
    with report.open("w", newline="") as output:
        writer = csv.DictWriter(
            output, fieldnames=list(records[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    replay_holes(args.work, args.csv)
