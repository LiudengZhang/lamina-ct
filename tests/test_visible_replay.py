"""Locked cross-scroll evaluation uses common targets even for missed answers."""

import csv
import hashlib
import json

import numpy as np

from benchmark import visible_replay as replay


def test_pairwise_skip_and_range():
    a = np.array([np.nan, 2.0, 0.0, 0.0, 0.0])
    b = np.array([-9.0, -16.0, 2.0, 0.0, 0.0])
    pairs = dict(replay.noisy_pairs({"a": a, "b": b}, "trial"))
    assert set(pairs) == {"reference", "jitter", "+8"}
    assert all(np.isnan(v["a"][0]) for v in pairs.values())
    assert pairs["+8"]["b"][0] == -1
    np.testing.assert_equal(pairs["+8"]["b"][1:], b[1:])


def test_locked_peaks_and_reference():
    items = json.loads(replay.MANIFEST.read_text())["cases"]
    with (replay.ROOT / "results/visible_auto.csv").open() as f:
        table = list(csv.DictReader(f))
    assert len(table) == 48
    with np.load(replay.BUNDLE) as z:
        for item in items:
            name = item["name"]
            auto = [row for row in table if row["case"] == name]
            assert {row["method"] for row in auto} == set(replay.METHODS)
            assert all(
                row["scored"] == "6400"
                and row["ct_sha256"] == str(z[name + "_ct_sha256"])
                for row in auto
            )
            s = replay.target()
            assert z[name + "_peaks"].shape == s.shape
            p = np.empty((*s.shape, 3), dtype="<f4")
            p[s], p[~s] = z[name + "_reference"], z[name + "_rim"]
            assert hashlib.sha256(p.tobytes()).hexdigest() == item["xyz_sha256"]


def test_common_exclusions_and_transitions():
    with (replay.ROOT / "results/visible_review.csv").open() as f:
        records = list(csv.DictReader(f))
    assert len(records) == 570
    keys = ("case", "panel", "requests", "noise")
    groups = {}
    for r in records:
        key = tuple(r[k] for k in keys)
        pair = groups.setdefault(key, {})
        assert r["policy"] not in pair
        pair[r["policy"]] = r
        assert int(r["bad"]) == int(r["before"]) + int(r["added"]) - int(r["corrected"])
        assert int(r["failed"]) == (int(r["bad"]) * 10 > int(r["scored"]))
        assert int(r["used"]) <= int(r["supported"]) <= int(r["requests"])
    for (case, panel, count, _), pair in groups.items():
        assert set(pair) == {"usual", "signal"}
        plans = groups[case, panel, "5", "reference"]
        union = set().union(*(r["sites"].split() for r in plans.values()))
        for name, r in pair.items():
            assert int(r["scored"]) == 6400 - len(union)
            assert r["before"] == plans["usual"]["before"]
            assert r["sites"].split() == plans[name]["sites"].split()[: int(count)]
    for panel, expected in [("raw", [2285, 2281]), ("shadow", [2540, 2676])]:
        pairs = [
            v
            for (_, a, c, n), v in groups.items()
            if (a, c, n) == (panel, "2", "reference")
        ]
        assert len(pairs) == 12
        assert [
            sum(int(p[k]["bad"]) for p in pairs) for k in ("usual", "signal")
        ] == expected
