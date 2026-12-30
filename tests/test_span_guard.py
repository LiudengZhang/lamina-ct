import csv
from collections import defaultdict

import numpy as np
import pytest

from benchmark import span_guard as replay
from lamina import span_mark as sm


@pytest.mark.parametrize("vertical", [False, True])
@pytest.mark.parametrize("depth", [-8, 8])
def test_local_retry_preserves_depth_and_avoids_dark_rays(vertical, depth):
    r, c = np.indices((200, 200))
    q = np.stack((100 + r * 3, 100 + c * 3, 0 * r + 110), axis=-1).astype(float)
    s = np.zeros((200, 200), bool)
    s[20:-20, 20:-20] = True
    k = ((c if vertical else r) >= 20) & ((c if vertical else r) < 180) & ~s
    ns = np.zeros_like(q[s])
    ns[:, 2] = 1
    i, j = 70, 100
    raw = np.zeros((160, 200, 37), dtype="f4")
    raw[:, :, 2:-2] = np.arange(1, 34)
    # One diagonal pair falls short of 17 samples but still has local contrast.
    raw[i + 1, j + 20, 11:] = 0
    raw[i, j + 21, 11:] = 0
    raw[i + 8, j + 20] = 0
    raw[i + 9, j + 20, 10:] = 0
    obs = sm.observe(raw)
    obs["sites"][2] = i, j
    obs["rays"][2] = raw[i, j + 20, 2:-2]
    field = sm.move(obs, 2, depth)
    assert field[i + 1, j] == field[i, j + 1] == 0
    before = q.copy()
    local, count = sm.bend_guard(q, k, s, ns, obs, depth, field, vertical, 4)
    assert count > 0 and local is not field
    assert local[i, j] == depth
    assert abs(local[i + 1, j]) > 0
    assert local[i + 8, j] == local[i + 9, j] == 0
    np.testing.assert_array_equal(before, q)
    saved = q.copy()
    saved[s] = sm.adjust(q[s], ns, local, vertical)
    assert not len(sm.bends.cells((saved * 4 + 1.5).astype("f4"), k | s, s))
    assert sm.bend_guard(q, k, s, ns, obs, depth, local, vertical, 4)[0] is local
    # No safe alternative. Never silently flatten the actual mark.
    raw[i + 1, j + 20] = raw[i, j + 21] = 0
    retained, still = sm.bend_guard(q, k, s, ns, obs, depth, field, vertical, 4)
    assert still == count and retained is field


def test_guard_ledger():
    groups = defaultdict(list)
    with replay.TABLE.open() as f:
        rows = list(csv.DictReader(f))
    replay.verify(rows)
    for r in rows:
        groups[r["case"], r["axis"]].append(r)
        assert int(r["old_bad"]) - int(r["bad"]) == int(r["recovered"]) - int(r["lost"])
        assert int(r["base"]) - int(r["bad"]) == int(r["fixed"]) - int(r["added"])
        assert int(r["partial"]) <= int(r["moved"])
        if r["retry"] == "1":
            assert int(r["new_quads"]) > 0 and r["status"] == "used"
            assert int(r["bends"]) <= int(r["base_bends"])
        else:
            assert r["lost"] == r["recovered"] == "0"
        if r["status"] != "used":
            assert r["bad"] == r["base"]
    assert len(groups) == 21
    for group in groups.values():
        assert len({(r["trial"], r["shift"]) for r in group}) == len(group)
        assert len(group) == 7 + int(group[0]["risky"])
        assert [int(r["shift"]) for r in group[:7]] == replay.wide.PLAN[
            "offsets"
        ] + replay.wide.PLAN["absolute_stress"]
        assert sum(int(r["retry"]) for r in group[7:]) == int(group[0]["retries"])


def test_check_site_sweep_against_guard_input():
    with replay.SITES.open() as f:
        comparisons = list(csv.DictReader(f))
    assert len(comparisons) == 98
    with replay.TABLE.open() as f:
        new = [
            r
            for r in csv.DictReader(f)
            if "__guard_" in r["case"] and r["trial"] != "sweep"
        ]
    checked = [r for r in comparisons if r["method"] == "checked"]
    assert len(new) == len(checked) == 14
    for a, b in zip(new, checked, strict=True):
        for key in (
            "case",
            "axis",
            "trial",
            "shift",
            "status",
            "total",
            "base",
            "base_missing",
            "base_bends",
        ):
            assert a[key] == b[key]
        for key in ("bad", "missing", "largest", "bends", "fixed", "added"):
            assert a["old_" + key] == b[key]
