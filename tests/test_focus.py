"""The initial rim disagreement is a location cue, independent of the marks."""

import base64
import csv
import json
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pytest

from benchmark import priority, review_inputs
from lamina.focus import focus

ROOT = Path(__file__).resolve().parents[1]


def test_peak_excludes_rim_and_uses_absolute_offsets():
    offsets = np.zeros((21, 31))
    target = np.zeros_like(offsets, bool)
    target[3:18, 5:26] = True
    target[10, 9] = False
    offsets[~target] = 1e6
    assert focus(offsets, target) is None
    offsets[10, 20] = -8.0
    offsets[10, 12] = 1
    assert focus(offsets, target)[0] == (10, 20)
    assert focus(offsets, target) == focus(-offsets, target)
    offsets[10, 12] = np.nan
    with pytest.raises(ValueError):
        focus(offsets, target)
    with pytest.raises(ValueError):
        focus(offsets[:10], target)


def test_priority_counts_and_replay():
    with (ROOT / "results/focus.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len({r["case"] for r in rows}) == len(rows) == 87
    for panels, expected in [
        (("freshA", "freshB", "atlas"), (23, 5, 5, 11)),
        (("prospective", "eight"), (7, 0, 1, 2)),
    ]:
        hits = [r for r in rows if r["panel"] in panels and int(r["bad"])]
        assert (
            len(hits),
            *(
                sum(int(r[key + "_hit5"]) for r in hits)
                for key in ("centre", "first", "focus")
            ),
        ) == expected
    name = "pherc1667_w030__irregular_02"
    case = next(c for c in review_inputs.cases() if c[1] == name)
    row = priority.evaluate_case(case)
    saved = next(r for r in rows if r["case"] == name)
    for key in ("centre", "first", "focus"):
        for suffix in ("r", "c", "hit5", "bad5"):
            field = key + "_" + suffix
            assert row[field] == int(saved[field])
    assert row["peak_vox"] == pytest.approx(float(saved["peak_vox"]), abs=1e-5)


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
def test_javascript_matches_scipy_on_kits():
    inputs = []
    for name in ("gap_893", "gap_1158", "PHerc0814"):
        with ZipFile(ROOT / "examples" / (name + ".zip")) as archive:
            text = archive.read(
                next(n for n in archive.namelist() if n.endswith(".html"))
            ).decode()
        data = json.JSONDecoder().raw_decode(text.split("const data=", 1)[1])[0]
        h, w = data["h"], data["w"]
        grid = np.frombuffer(base64.b64decode(data["grid"]), "u1").reshape(h, w)
        offset = np.frombuffer(base64.b64decode(data["rimOffsets"]), "<f8").reshape(
            h, w
        )
        (r, c), _ = focus(offset, grid == 2)
        inputs.append([grid.ravel().tolist(), offset.ravel().tolist(), w, r * w + c])
    script = (
        (ROOT / "lamina/focus.js").read_text()
        + """
const assert=require('node:assert/strict');
assert.equal(focusIndex([2],null,1),null);
assert.equal(focusIndex([2],[0],1),null);
assert.equal(focusIndex([2],[NaN],1),null);
assert.equal(focusIndex([1],[99],1),null);
assert.equal(focusIndex([1,2,1],[99,-1,99],3),1);
for(const [grid,offsets,w,expected] of JSON.parse(require('fs').readFileSync(0,'utf8'))){
  assert.equal(focusIndex(new Uint8Array(grid),new Float64Array(offsets),w),expected);
}
"""
    )
    subprocess.run(
        ["node", "-e", script], input=json.dumps(inputs), text=True, check=True
    )
