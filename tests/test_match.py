from pathlib import Path

import numpy as np

from benchmark import match_cases, match_predict, match_score
from benchmark.match_reference import load


def test_solver_never_gets_hidden_geometry(tmp_path):
    row = next(iter(load().values()))
    case = row["case"]
    k, s = match_cases.masks(case)
    r, c = np.indices(k.shape)
    p = np.stack((r * 5 + 100, c * 5 + 80, 0 * r + 100), axis=2).astype(float)
    np.savez(tmp_path / "arrays.npz", K=k, S=s, P=p)
    seed, known, target = match_predict.inputs(tmp_path)
    p[~k] = np.nan
    p[:20] = np.nan
    np.savez(tmp_path / "arrays.npz", K=k, S=s, P=p)
    other = match_predict.inputs(tmp_path)
    for a, b in zip((seed, known, target), other, strict=True):
        np.testing.assert_array_equal(a, b)
    assert np.all(seed[~known] == -1)
    assert target.sum() == 80**2 and known.sum() == 110**2 - 80**2


def test_transitions_include_unmatched():
    good = {"wrong_sheet": 0.10}
    bad = {"wrong_sheet": 0.1001}
    assert match_score.transition(good, bad) == "regressed"
    assert match_score.transition(bad, good) == "rescued"
    assert match_score.transition(good, good) == "both_pass"
    assert match_score.transition(bad, bad) == "both_fail"


def test_repeated_local_input_has_one_result():
    import csv

    with Path(match_score.RESULTS).open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 12 * 9
    a, b = [
        x for x in rows if x["location"] == "0139_w057_L0" and x["method"] == "Adaptive"
    ]
    assert a["ct_sha256"] == b["ct_sha256"]
    assert a["score"] == b["score"] and a["wrong_sheet"] == b["wrong_sheet"]


def test_half_step_at_export_precision():
    import pytest

    from lamina.halfstep import midpoint

    a = np.array([[1967.23, 2207.45, 7102.82]])
    b = a + np.array([[2.0, -2.0, 1.5]])
    reference = (a.astype("f4").astype(float) + b.astype("f4")) / 2
    np.testing.assert_array_equal(midpoint(a, b), reference.astype("f4"))
    with pytest.raises(ValueError):
        midpoint(a, np.full_like(b, np.nan))
    with pytest.raises(ValueError):
        midpoint(a, b[0])


def test_new_positions_separated_from_old_windows_and_each_other():
    import json

    from benchmark import match_fresh as fresh

    panel = json.loads(fresh.MANIFEST.read_text())
    prior = list(fresh.EXAMPLES)
    for record in load().values():
        c = record["case"]
        prior.append((c["surface"], *c["origin"], c["extent"]))
    assert len(panel["windows"]) == 12
    for c in panel["windows"]:
        t = (c["surface"], *c["origin"], panel["extent"])
        assert fresh.eligible(t, prior)
        prior.append(t)
