"""Guard the scope of the supplementary PHerc0211 comparison."""

import csv
import json

import numpy as np
import pytest

from benchmark import match_0211 as study


def test_known_mask_only(tmp_path):
    known = np.ones((4, 4), dtype=bool)
    known[1:3, 1:3] = False
    xyz = np.arange(48).reshape((4, 4, 3))
    np.savez(tmp_path / "arrays.npz", K=known, S=~known, P=xyz)
    meta = {"known_cells": 12, "target_cells": 4, "kind": "fill"}
    (tmp_path / "case.json").write_text(json.dumps(meta))
    _, seed, k, t = study.inputs(tmp_path)
    np.testing.assert_array_equal(seed[k], xyz[k])
    assert np.all(seed[t] == -1)
    meta["kind"] = "extend"
    (tmp_path / "case.json").write_text(json.dumps(meta))
    with pytest.raises(ValueError, match="Inconsistent masks"):
        study.inputs(tmp_path)


def test_development_ledger():
    refs = json.loads(
        (study.REPORT.parents[1] / "benchmark" / "reference_scores.json").read_text()
    )
    with study.REPORT.open(newline="") as src:
        rows = list(csv.DictReader(src))
    expected = {key for key in refs if key.startswith("pherc0211__")}
    assert len(rows) == 35
    assert {(r["case"], r["method"]) for r in rows} == {
        (name, method) for name in expected for method in (*study.METHODS, "Adaptive")
    }
    for r in rows:
        assert int(r["failed"]) == int(float(r["bad_pct"]) > 10)
        if r["method"] != "Adaptive":
            base = refs[r["case"]][r["method"]]
            assert r["reference"] == base["source"]
            assert int(r["target"]) == base["cells"]
            for field, key in (
                ("coverage_pct", "coverage"),
                ("bad_pct", "wrong_sheet"),
                ("score", "score"),
            ):
                assert float(r[field]) == pytest.approx(base[key] * 100)
    adaptive = [r for r in rows if r["method"] == "Adaptive"]
    assert [r["task"] for r in adaptive] == ["open_research"] * 3 + ["hole"] * 2
    assert [int(r["known"]) for r in adaptive] == [2920, 7957, 6885, 4556, 3631]
    assert [int(r["failed"]) for r in adaptive] == [0, 0, 1, 0, 0]
    assert all(r["coverage_pct"] == "100.00" for r in adaptive[-2:])
