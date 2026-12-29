"""The side-extension panel includes repeated targets and prior examples."""

import json
from collections import Counter

import numpy as np
import pytest

from benchmark import edge_cases, match_reference
from benchmark.harness import KEYS, URL


def center(case):
    return (case["surface"], *(i + case["extent"] // 2 for i in case["origin"]))


def test_masks_and_repeated_positions():
    cases = [r["case"] for r in edge_cases.load().values()]
    assert Counter(c["case"]["size"] for c in cases) == {40: 9, 80: 4}
    assert sum(c["target_cells"] for c in cases) == 40000
    for c in cases:
        k, s = edge_cases.masks(c)
        r, col = np.nonzero(s)
        kr, kc = np.nonzero(k)
        assert (r.min(), r.max()) == (kr.min(), kr.max()) == (col.min(), col.max())
        assert (kc.min(), kc.max()) == (12, col.min() - 1)
        assert col.min() + col.max() == c["extent"] - 1
        assert not (k & s).any()
    centers = Counter(center(c) for c in cases)
    assert len(centers) == 8
    assert len({(center(c), c["case"]["size"]) for c in cases}) == 11
    holes = {center(r["case"]) for r in match_reference.load().values()}
    assert len(centers.keys() & holes) == 5
    assert sum(centers[x] for x in holes) == 6
    with pytest.raises(ValueError):
        edge_cases.masks({**cases[0], "kind": "fill"})
    with pytest.raises(ValueError):
        edge_cases.masks({**cases[0], "target_cells": 1})


def test_reference_counts_and_frozen_example():
    refs = edge_cases.load()
    assert len(refs) == 13
    previous = json.loads(
        match_reference.REFERENCE.with_name("reference_scores.json").read_text()
    )
    assert refs.keys() & previous.keys() == {edge_cases.EXAMPLE}
    for method, failures in {"E": 13, "G": 1, "S5": 11, "GF4CmedK": 1, "RF": 5}.items():
        assert refs[edge_cases.EXAMPLE][method] == previous[edge_cases.EXAMPLE][method]
        rows = [r[method] for r in refs.values()]
        assert sum(r["wrong_sheet"] > 0.10 for r in rows) == failures
        file = "scores_recto.jsonl" if method == "RF" else "scores.jsonl"
        prefix = f"{URL}/docs/results/{file}#L"
        assert len({r["source"] for r in rows}) == len(rows)
        for r in rows:
            assert set(r) == {*KEYS, "source"}
            assert r["source"].startswith(prefix)
            assert 1 <= int(r["source"][len(prefix) :]) <= 80


def test_seed_ignores_both_the_target_and_the_unused_margin(tmp_path):
    from benchmark.match_0211 import inputs

    case = edge_cases.load()[edge_cases.EXAMPLE]["case"]
    (tmp_path / "case.json").write_text(json.dumps(case))
    k, s = edge_cases.masks(case)
    assert (~(k | s)).any()
    xyz = np.arange(k.size * 3, dtype=np.float32).reshape(*k.shape, 3)
    for value in (np.nan, 100000.0):
        xyz[~k] = value
        np.savez(tmp_path / "arrays.npz", P=xyz, K=k, S=s)
        _, seed, known, target = inputs(tmp_path)
        np.testing.assert_array_equal(known, k)
        np.testing.assert_array_equal(target, s)
        np.testing.assert_array_equal(seed[k], xyz[k])
        assert (seed[~k] == -1).all()
