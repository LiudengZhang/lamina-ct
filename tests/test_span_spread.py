import csv
from collections import defaultdict

import numpy as np
import pytest

from benchmark import span_spread as replay
from lamina import span_mark as sm


@pytest.mark.parametrize("sign", [-1, 1])
def test_spread_follows_a_supported_shift_without_reversing_the_mark(sign):
    axis = np.arange(69) - 34
    raw = np.empty((160, 200, 69), dtype="f4")

    def signal(z):
        return 70 + 90 * np.exp(-((axis - z) ** 2) / 14)

    raw[:] = signal(0)
    raw[:, 20:-20] = signal(sign * 9)
    obs = sm.observe(raw[:, :, 16:-16])
    obs["sites"][2] = (80, 80)
    assert sm.spread_radius(raw, obs, sign * 9) == 12
    assert sm.spread_radius(raw, obs, -sign * 9) == 6
    assert sm.spread_radius(raw, obs, sign * 5) == 6
    assert sm.spread_radius(raw, obs, -sign * 5) == 3
    assert sm.spread_radius(raw, obs, sign * 13) == 6
    assert sm.spread_radius(raw, obs, 0) == 6
    # Strong signal alone cannot justify a wider spread if strips are flat.
    raw[:, :20] = raw[:, -20:] = 70
    flat = sm.observe(raw[:, :, 16:-16])
    flat["sites"][2] = (80, 80)
    assert sm.spread_radius(raw, flat, sign * 9) == 6


def test_frozen_paired_spreads():
    with replay.TABLE.open() as f:
        rows = list(csv.DictReader(f))
    replay.verify(rows)
    groups = defaultdict(list)
    for r in rows:
        groups[r["case"], r["axis"]].append(r)
        assert int(r["guard_bad"]) - int(r["bad"]) == int(r["recovered"]) - int(
            r["lost"]
        )
        assert int(r["base"]) - int(r["bad"]) == int(r["fixed"]) - int(r["added"])
        assert int(r["missing"]) <= int(r["bad"]) <= int(r["total"])
        assert int(r["radius_override"]) in (0, 3, 12)
        if r["status"] != "used":
            assert r["base"] == r["bad"] and r["moved"] == "0"
        if r["radius_override"] == "0":
            assert r["lost"] == r["recovered"] == "0"
            assert r["guard_moved"] == r["moved"]
        else:
            assert r["status"] == "used"
            assert int(r["bends"]) <= int(r["base_bends"])
    assert len(groups) == 23
    for (case, _), group in groups.items():
        assert [int(r["shift"]) for r in group[7:]] == (
            [z for z in range(-24, 25) if z] if "__spread_" in case else []
        )
        group = group[:7]
        assert [int(r["shift"]) for r in group] == replay.wide.PLAN[
            "offsets"
        ] + replay.wide.PLAN["absolute_stress"]
        assert len({r["total"] for r in group}) == 1


def test_new_probe_comparison():
    with replay.SITES.open() as f:
        rows = list(csv.DictReader(f))
    with replay.TABLE.open() as f:
        new = [
            r
            for r in csv.DictReader(f)
            if "__spread_" in r["case"] and r["trial"] != "sweep"
        ]
    assert len(rows) == 98 and len(new) == 14
    index = {(r["axis"], r["trial"], r["shift"]): r for r in new}
    for method in replay.wide.METHODS:
        panel = [r for r in rows if r["method"] == method]
        assert len(panel) == 14
        for r in panel:
            pair = index[r["axis"], r["trial"], r["shift"]]
            for key in ("total", "base", "base_missing", "base_bends", "case"):
                assert r[key] == pair[key]
            if method == "checked":
                assert r["status"] == pair["status"]
