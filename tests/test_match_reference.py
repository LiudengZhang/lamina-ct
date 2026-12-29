"""Invariants for the published 12-case small-hole subset."""

import json
from collections import Counter

import pytest

from benchmark import match_reference as ref
from benchmark.harness import KEYS, URL


def test_panel_scope_and_overlapping_examples():
    panel = ref.load()
    assert len(panel) == 12
    cases = [r["case"] for r in panel.values()]
    assert {c["name"] for c in cases} == set(panel)
    assert all(c["case"]["layout"] == "ring" for c in cases)
    assert Counter(c["case"]["size"] for c in cases) == {40: 3, 80: 9}
    assert len({(c["surface"], c["location"]) for c in cases}) == 9
    previous = json.loads(ref.REFERENCE.with_name("reference_scores.json").read_text())
    seen = "0139_w059__00_fill_ring_k20_s40__L2"
    assert panel.keys() & previous.keys() == {seen}
    # Different tasks can hide the same chart location. The development
    # extension on w056 sits within the larger hole at L1.
    old_sites = {
        (name.split("__")[0], int(name[-1]))
        for name in previous
        if name.startswith("0139_")
    }
    repeated = {c["name"] for c in cases if (c["surface"], c["location"]) in old_sites}
    assert repeated == {seen, "0139_w056__00_fill_ring_k64_s80__L1"}
    for method in ("G", "S5", "GF4CmedK", "RF", "E"):
        assert previous[seen][method] == panel[seen][method]


def test_frozen_scores_and_failures():
    panel = ref.load()
    means = {"G": 82.283, "S5": 96.002, "GF4CmedK": 95.350, "RF": 89.449, "E": 70.357}
    for method, mean in means.items():
        filename = "scores_recto.jsonl" if method == "RF" else "scores.jsonl"
        prefix = f"{URL}/docs/results/{filename}#L"
        rows = [case[method] for case in panel.values()]
        assert all(set(r) == {*KEYS, "source"} for r in rows)
        assert all(r["source"].startswith(prefix) for r in rows)
        assert len({r["source"] for r in rows}) == len(panel)
        assert all(
            case[method]["cells"] == case["case"]["target_cells"]
            for case in panel.values()
        )
        assert 100 * sum(r["score"] for r in rows) / len(rows) == pytest.approx(
            mean, abs=0.00051
        )
        assert sum(r["wrong_sheet"] > 0.10 for r in rows) == {"E": 7, "G": 2}.get(
            method, 0
        )
    assert {name for name, r in panel.items() if r["G"]["wrong_sheet"] > 0.1} == {
        "0139_w056__00_fill_ring_k64_s80__L1",
        "0139_w059__00_fill_ring_k20_s40__L2",
    }


def test_reject_changed_upstream_subset(tmp_path):
    results = tmp_path / "docs/results"
    results.mkdir(parents=True)
    (results / "subset80.txt").write_text("main 0139_w059__00_fill_ring_k20_s40__L2\n")
    with pytest.raises(ValueError, match="subset80.txt"):
        ref.extract(tmp_path)
