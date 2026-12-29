"""Verify that a second look supplements the original warning without changing it."""

import csv
import json
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np
import pytest

from benchmark import alert, review_budget, review_inputs
from lamina.consistency import advice, suspect
from lamina.guidance import plan

ROOT = Path(__file__).resolve().parents[1]


def test_hint_thresholds_and_incomplete_marks():
    gram = np.eye(5)
    ids = np.arange(5)
    assert advice(gram, ids, [7, 0, 0, 0, 0]) is None
    assert advice(gram, ids, [-7.5, 4.5, 0, 0, 0]) == 0
    assert advice(gram, ids[::-1], [0, 0, 0, 8, -5]) == 1
    assert advice(gram, ids, [8, -5.5, 0, 0, 0]) is None
    assert advice(gram, ids, [8, -8, 0, 0, 0]) is None
    assert advice(gram, ids[:4], [0, 0, 0, 8]) is None
    assert advice(gram, ids, [8.5, 0, 0, 0, 0]) is None
    assert suspect(gram, ids, [8.5, 0, 0, 0, 0]) == 0
    with pytest.raises(ValueError):
        advice(gram, ids, [17, 0, 0, 0, 0])


def test_later_results_include_both_regressions():
    with alert.ARCHIVE.open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 3503
    controls = [r for r in rows if not r["site"]]
    assert len(controls) == 174
    assert sum(bool(r["standard"]) for r in controls) == 10
    assert all(r["with_hint"] == r["standard"] for r in controls)
    assert all(not r["standard"] or r["standard"] == r["with_hint"] for r in rows)
    regressions = [
        (r["case"], r["mode"], r["site"], r["delta"], r["with_hint"])
        for r in rows
        if not r["standard"] and r["with_hint"] and r["with_hint"] != r["site"]
    ]
    assert regressions == [
        ("pherc1447_w062__next_04", "Guide5", "4", "8", "1"),
        ("pherc1447_w062__next_04", "Jitter5", "3", "-8", "1"),
    ]
    later = [
        r
        for r in rows
        if r["panel"] in ("prospective", "eight")
        and r["mode"] == "Guide5"
        and r["site"]
    ]
    with (ROOT / "results/stress.csv").open(newline="") as f:
        expected = {
            (r["case"], r["site"], r["offset_vox"]): r["warning"]
            for r in csv.DictReader(f)
        }
    assert len(later) == len(expected) == 586
    assert all(
        expected[r["case"], r["site"], r["delta"]] == r["standard"] for r in later
    )
    eight = [r for r in later if abs(int(r["delta"])) == 8]
    assert len(eight) == 299
    assert sum(r["standard"] == r["site"] for r in eight) == 146
    assert sum(r["with_hint"] == r["site"] for r in eight) == 194


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
def test_javascript_and_python_on_all_trials():
    # The five kernel rows evaluated at the sites themselves are the Gram matrix.
    # Keep the true browser response solver and remove expensive off-site pixels.
    html = (ROOT / "lamina/review.html").read_text()
    solve = html[
        html.index("function response(moves)") : html.index("function corrected(field)")
    ]
    js = (ROOT / "lamina/advice.js").read_text()
    program = (
        """
const count=5,total=5,grid=[2,2,2,2,2],index=i=>i,sites=grid;
const assert=require("node:assert/strict");
for(const [gram,rows] of JSON.parse(require("fs").readFileSync(0,"utf8"))){
  const kernel=gram.flat();
"""
        + solve
        + js
        + """
  for(const [marks,expected] of rows){
    const copy=marks.slice();
    assert.equal(advice(marks),expected);
    assert.deepEqual(marks,copy);
  }
}
"""
    )
    groups = {g["Guide5"]["case"]: g for g in review_budget.read()}
    archived = defaultdict(list)
    with alert.ARCHIVE.open(newline="") as f:
        for row in csv.DictReader(f):
            archived[row["case"]].append(row)
    items = []
    for _, name, q, _, _, k, s, _ in review_inputs.cases():
        gram = plan(q, k, s).gram
        trials = []
        for row in archived.pop(name):
            v = np.array(review_budget.depths(groups[name][row["mode"]]))
            if row["site"]:
                v[int(row["site"])] += int(row["delta"])
            ids = np.flatnonzero(np.isfinite(v))
            hint = advice(gram, ids, v[ids])
            expected = (
                int(row["with_hint"])
                if not row["standard"] and row["with_hint"]
                else None
            )
            assert hint == expected
            trials.append(([float(x) if np.isfinite(x) else None for x in v], hint))
        items.append((gram.tolist(), trials))
    assert not archived
    subprocess.run(
        ["node", "-e", program], input=json.dumps(items), text=True, check=True
    )
