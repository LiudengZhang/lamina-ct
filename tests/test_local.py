"""Only one retained depth may use the local20 record."""

import csv
import json
from zipfile import ZipFile

import numpy as np
import pytest

from benchmark import match_budget, other_radius
from lamina import merge
from lamina.local import taper
from lamina.panel import fingerprint


def test_taper_distance_and_site():
    a = np.zeros((41, 50))
    a[1:-1, 3:-3] = -7.5
    b = taper(a, (5, 10))
    assert b[5, 10] == a[5, 10]
    assert b[25, 10] == pytest.approx(-7.5 * np.exp(-0.5))
    assert b[5, 30] == b[25, 10]
    assert (b[a == 0] == 0).all()
    assert (abs(b) <= abs(a)).all()
    with pytest.raises(ValueError):
        taper(a, (-1, 42))


def test_bind_single_strategy_to_panel(tmp_path):
    data = {"sites": [[0, 0]]}
    data["id"] = fingerprint(data)
    page = tmp_path / "sample.html"
    page.write_text("const data=" + json.dumps(data))
    patch = tmp_path / "patch.zip"
    for prefix in ("", "local20-v1/"):
        with ZipFile(patch, "w") as z:
            z.writestr(
                "review.json",
                json.dumps(
                    {
                        "panel_id": prefix + data["id"],
                        "strategy": "local20-v1",
                        "sites": [],
                    }
                ),
            )
        if prefix:
            assert merge._load_marks(page, patch)[-1] is True
            with pytest.raises(ValueError, match="merge"):
                merge.load_marks(page, patch)
        else:
            with pytest.raises(ValueError, match="another panel"):
                merge._load_marks(page, patch)


def test_ordered_budget_pairs():
    with match_budget.REFERENCE.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 282
    for key in {(r["case"], r["scenario"]) for r in rows}:
        group = [r for r in rows if (r["case"], r["scenario"]) == key]
        assert len(group) == 6
        assert len({(r["scored"], r["before"]) for r in group}) == 1
        sites = {xy for r in group for xy in r["sites_rc"].split()}
        for r in group:
            assert int(r["scored"]) == 6400 - len(sites)
            assert int(r["bad"]) == int(r["before"]) - int(r["fixed"]) + int(r["added"])


def test_radius_exclusions_and_direction():
    with other_radius.ARCHIVE.open() as f:
        all_rows = list(csv.DictReader(f))
    assert len(all_rows) == 435
    for sign in (8, -8):
        rows = [
            r for r in all_rows if int(r["offset_vox"]) == sign and r["status"] == "ok"
        ]
        assert len(rows) == 85
        old = sum(int(r["standard_bad"]) * 10 > int(r["scored"]) for r in rows)
        now = sum(int(r["tapered_bad"]) * 10 > int(r["scored"]) for r in rows)
        assert (old, now) == ((19, 12) if sign > 0 else (9, 10))
