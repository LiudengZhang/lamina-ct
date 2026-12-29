"""Check both sides of the editor's optional comparison on the later 30 gaps."""

import argparse
import csv
from pathlib import Path

import numpy as np

from benchmark import alert, review_budget, review_inputs
from lamina.consistency import advice, suspect
from lamina.guidance import plan

ARCHIVE = review_budget.ROOT / "results/preview_effect.csv"


def evaluate(model, case, score, z, drop):
    _, _, q, p, n, k, s, spacing = case
    finite = np.isfinite(z)
    if drop is not None:
        finite[drop] = False
    ids = np.flatnonzero(finite)
    surface = model.apply(q, ids, z[ids])
    if np.max(np.linalg.norm(surface[s] - q[s], axis=1)) > 18:
        raise ValueError("Outside preview interval")
    bad, points, missing = review_budget.evaluate(
        p, n, surface.astype("f4"), k, s, score, spacing
    )
    return int(bad.sum()), points, missing


def replay():
    groups = {g["Guide5"]["case"]: g for g in review_budget.read()}
    with alert.ARCHIVE.open(newline="") as stream:
        rows = [
            row
            for row in csv.DictReader(stream)
            if row["panel"] in ("prospective", "eight")
        ]
    # This is a conditional comparison. Standard warnings are not new hints.
    if len(rows) != 1238 or len({r["case"] for r in rows}) != 30:
        raise ValueError("Unexpected alert cohort")
    for case in review_inputs.cases():
        panel, name, q, _, _, k, s, _ = case
        if panel not in ("prospective", "eight"):
            continue
        model = plan(q, k, s)
        score = s.copy()
        score[tuple(model.sites.T)] = False

        for row in rows:
            if row["case"] != name:
                continue
            values = np.array(review_budget.depths(groups[name][row["mode"]]))
            site = int(row["site"]) if row["site"] else None
            if site is not None:
                values[site] += int(row["delta"])
            ids = np.flatnonzero(np.isfinite(values))
            flag = suspect(model.gram, ids, values[ids])
            hint = advice(model.gram, ids, values[ids])
            if hint is None:
                if row["standard"] != row["with_hint"]:
                    raise ValueError("Unexpected additional hint")
                continue
            if flag is not None or row["standard"] or str(hint) != row["with_hint"]:
                raise ValueError("Alert replay mismatch")
            before, bscore, bmissing = evaluate(model, case, score, values, None)
            after, ascore, amissing = evaluate(model, case, score, values, hint)
            yield {
                "case": name,
                "mode": row["mode"],
                "site": site,
                "delta": row["delta"],
                "hint": hint,
                "scored": int(score.sum()),
                "marked_bad": before,
                "preview_bad": after,
                "marked_missing": bmissing,
                "preview_missing": amissing,
                "marked_score": bscore,
                "preview_score": ascore,
            }


def summarize(rows):
    for mode in alert.MODES:
        for offset in (0, 8, 12):
            r = [
                x for x in rows if x["mode"] == mode and abs(int(x["delta"])) == offset
            ]
            before = np.array([int(x["marked_bad"]) for x in r])
            after = np.array([int(x["preview_bad"]) for x in r])
            print(
                mode,
                offset,
                len(r),
                "hints | bad",
                before.sum(),
                "to",
                after.sum(),
                "| fewer/equal/more",
                int((after < before).sum()),
                int((after == before).sum()),
                int((after > before).sum()),
                "| zero",
                int((before == 0).sum()),
                "to",
                int((after == 0).sum()),
            )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, help="Rebuild using a new output path")
    args = ap.parse_args()
    if args.out:
        rows = list(replay())
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", newline="") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=list(rows[0]), lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(rows)
    else:
        with ARCHIVE.open(newline="") as stream:
            rows = list(csv.DictReader(stream))
    summarize(rows)
