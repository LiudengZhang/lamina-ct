"""The two methods share all inputs and each simulated mark."""

import csv

import pytest

from benchmark import compare_opposed as study


@pytest.fixture(scope="module")
def records():
    groups = {g["Adaptive"]["case"]: g for g in study.budget.read()}
    with study.ARCHIVE.open() as f:
        return groups, list(csv.DictReader(f))


def test_two_comparison_panels(records):
    groups, rows = records
    report = {
        (r["panel"], r["mode"], r["method"]): r
        for r in study.summaries(study.paired(rows, groups))
    }
    assert len(report) == 8
    for panel, n in (("earlier", 57), ("later", 30)):
        for mode in study.MODES:
            r = report[panel, mode, "opposed"]
            assert r["wins_vs_global"] + r["ties"] + r["losses_vs_global"] == n
    assert report["earlier", "Guide5", "global"]["added"] == 312
    assert report["earlier", "Guide5", "opposed"]["added"] == 103
    assert report["later", "Guide5", "opposed"]["bad"] == 0
    assert report["later", "Jitter5", "opposed"]["bad"] == 11
    assert report["earlier", "Jitter5", "opposed"]["zero_bad"] == 46


def test_paired_integrity(records):
    groups, rows = records
    with pytest.raises(ValueError, match="duplicate"):
        study.paired([*rows, rows[0]], groups)
    with pytest.raises(ValueError, match="Missing"):
        study.paired(rows[1:], groups)
    with pytest.raises(ValueError, match="Inconsistent"):
        study.paired([{**rows[0], "added": "9999"}, *rows[1:]], groups)


def test_noisy_regression_is_retained(records):
    groups, rows = records
    case = next(
        c for c in study.budget.irregular() if c[1] == "pherc1667_w030__irregular_02"
    )
    expected = {
        b["mode"]: b for _, b in study.paired(rows, groups) if b["case"] == case[1]
    }
    measured = {r["mode"]: r for r in study.compare(case, groups[case[1]])}
    for mode in study.MODES:
        assert measured[mode]["score"] == pytest.approx(
            expected[mode]["score"], abs=0.001
        )
        assert measured[mode]["bad"] == expected[mode]["bad"]
        assert measured[mode]["max_shift_vox"] == pytest.approx(
            expected[mode]["max_shift_vox"], abs=0.001
        )
    assert groups[case[1]]["Jitter5"]["bad"] == 0
    assert measured["Jitter5"]["bad"] == 1
