"""Geometry-only invariants for the two new-position panels."""

import hashlib
import json

import numpy as np

from benchmark import visible_sites as sites


def test_visible_panel_is_locked_and_spatially_separated(monkeypatch):
    assert hashlib.sha256(sites.MANIFEST.read_bytes()).hexdigest() == (
        "712464f6d0d769ec6e96f814f72faf32d8c2064a4862a53b05ca8339a7f1af0a"
    )
    panel = json.loads(sites.MANIFEST.read_text())
    assert panel["target"] == 80 and panel["rim"] == panel["gap"] == 15
    assert panel["extent"] == sites.SIDE == 110
    assert panel["seed"] == sites.SEED and len(panel["cases"]) == 12
    assert len({x["xyz_sha256"] for x in panel["cases"]}) == 12
    # Freeze the first 16 PHerc1447 origins so the test needs no download.
    origins = [
        [552, 76],
        [326, 1391],
        [650, 869],
        [682, 205],
        [826, 1793],
        [226, 1735],
        [225, 1329],
        [197, 1126],
        [512, 1155],
        [874, 2049],
        [258, 854],
        [399, 994],
        [182, 572],
        [333, 1842],
        [185, 218],
        [902, 1495],
    ]
    monkeypatch.setattr(sites.new_a, "locations", lambda _: origins)
    for source in sites.SOURCES:
        old = sites.previous(source, None)
        chart = [x for x in panel["cases"] if x["surface"] == source["surface"]]
        assert len(chart) == 6
        for row in chart:
            assert row["ct"] == source["ct"] and row["mesh"] == source["mesh"]
            assert row["spacing_vox"] == 122.2 / source["pitch"]
            y, x = row["origin"]
            for r, c, h, w in old:
                assert max(y - r - h, r - y - 110, x - c - w, c - x - 110) >= 15
            old.append((y, x, 110, 110))


def test_draw_is_independent_of_positive_target_shape(monkeypatch):
    monkeypatch.setattr(sites, "COUNT", 1)
    monkeypatch.setattr(sites, "previous", lambda *_: [])
    y, x = np.indices((120, 120), dtype=float)
    xyz = np.stack((x + 50, y + 50, np.full_like(y, 90.0)), axis=-1)
    [(origin, p, mask)] = list(sites.draw(sites.SOURCES[0], xyz))
    r, c = origin
    xyz[r : r + 110, c : c + 110][mask, 2] += 100
    [(other, q, s)] = list(sites.draw(sites.SOURCES[0], xyz))
    assert origin == other and np.array_equal(mask, s)
    np.testing.assert_array_equal(p[~s], q[~s])
    assert np.all(p[s, 2] != q[s, 2])
