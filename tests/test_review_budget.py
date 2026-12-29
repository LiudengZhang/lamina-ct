"""Checks on recorded replies, the shared mask and simulated early stopping."""

import csv

import numpy as np
import pytest

from benchmark import review_budget as rb


def test_prefix_only_and_no_credit_for_a_miss():
    assert rb.stop_after([2, 0, -2, 15, np.nan]) == 3
    assert rb.stop_after([1.5, np.nan, 0, 0, 0]) == 5
    assert rb.stop_after([0, 0, -2.5]) == 5
    assert rb.stop_after([0, 0]) == 5


def test_four_neighbors():
    assert rb.largest(np.eye(8, dtype=bool)) == 1
    assert rb.largest(np.zeros((4, 4), dtype=bool)) == 0
    assert rb.largest(np.array([[1, 1, 0], [0, 1, 0], [1, 0, 1]])) == 3


def test_counts_and_paired_changes():
    groups = rb.read()
    fixed = rb.summarize(groups, "Guide", 5)
    early = rb.summarize(groups, "Guide", "stop")
    noisy = rb.summarize(groups, "Jitter", "stop")
    assert len(groups) == 87
    assert (fixed["requests"], early["requests"], noisy["requests"]) == (435, 359, 387)
    assert early["zero_bad"] == fixed["zero_bad"] == 75
    assert (fixed["bad"], fixed["corrected"], fixed["added"]) == (1419, 1421, 312)
    assert early["gained_vs5"] == early["lost_vs5"] == 0
    assert noisy["gained_vs5"] == noisy["lost_vs5"] == 1
    assert noisy["bad"] == 1435


def test_reject_truncated_duplicate_and_edited_rows():
    with rb.ARCHIVE.open() as f:
        rows = list(csv.DictReader(f))
    for corrupt in (rows[:-1], rows + rows[:1]):
        with pytest.raises(ValueError):
            rb.validate(corrupt)
    first = next(r for r in rows if r["method"] == "Guide3")
    first["depths_vox"] = "0 0 NA" if first["depths_vox"] != "0 0 NA" else "1 1 1"
    with pytest.raises(ValueError, match="Inconsistent"):
        rb.validate(rows)


def test_replay_one_irregular_case():
    case = next(rb.irregular())
    group = next(g for g in rb.read() if g["Adaptive"]["case"] == case[1])
    for row in rb.simulate(*case):
        recorded = group[row["method"]]
        assert row["scored"] == 1158 - 5
        assert row["score"] == pytest.approx(recorded["score"], abs=0.001)
        for k in (
            "bad",
            "corrected",
            "added",
            "largest_bad",
            "largest_added",
            "missing",
        ):
            assert row[k] == recorded[k]
