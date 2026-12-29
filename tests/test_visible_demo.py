"""Regression for two depth corrections on the same cropped panel."""

import numpy as np
import pytest

from benchmark.visible_demo import layout, replay


def test_unsupported_sites_cannot_silently_use_a_simulated_response():
    panel = {"sites": [[0, 1], [0, 2], [0, 0]]}
    signal = np.array([[True, False, True]])
    assert layout(panel, signal).tolist() == [1, 2]
    signal[0, 2] = False
    with pytest.raises(ValueError, match="two supported"):
        layout(panel, signal)


def test_both_layouts_exclude_the_union_and_keep_negative_results():
    rows = list(replay())
    assert len(rows) == 10
    assert all((r["scored"], r["before"]) == (6392, 1109) for r in rows)
    assert all(not any(r["black_at_response"]) for r in rows)
    assert [r["after"] for r in rows] == [
        942,
        1062,
        953,
        949,
        830,
        598,
        745,
        673,
        566,
        459,
    ]
    for r in rows:
        assert r["after"] == r["before"] - r["fixed"] + r["added"]
        assert r["failed"] == (10 * r["after"] > r["scored"])
    old, new = rows[0], rows[5]
    assert old["sites"] == [3, 4] and old["depths"] == [-3.0, 5.0]
    assert new["sites"] == [1, 2] and new["depths"] == [4.0, 5.0]
    assert (old["added"], new["added"]) == (63, 28)
