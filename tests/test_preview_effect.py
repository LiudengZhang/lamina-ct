"""The leave-one-out preview is a comparison. Its alternative can be worse."""

import csv

import numpy as np

from benchmark import alert, preview_effect, review_budget, review_inputs
from lamina.guidance import plan


def test_extra_comparisons_include_every_additional_hint():
    with alert.ARCHIVE.open(newline="") as stream:
        expected = {
            (r["case"], r["mode"], r["site"], r["delta"], r["with_hint"])
            for r in csv.DictReader(stream)
            if r["panel"] in ("prospective", "eight")
            and r["standard"] != r["with_hint"]
        }
    with preview_effect.ARCHIVE.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len(expected) == 96
    assert expected == {
        (r["case"], r["mode"], r["site"], r["delta"], r["hint"]) for r in rows
    }
    subset = [r for r in rows if r["mode"] == "Guide5" and abs(int(r["delta"])) == 8]
    assert len(subset) == 49
    assert sum(int(r["preview_bad"]) < int(r["marked_bad"]) for r in subset) == 48
    assert sum(int(r["preview_bad"]) > int(r["marked_bad"]) for r in subset) == 1


def test_clearing_the_wrong_mark_can_hurt():
    name = "pherc1447_w062__next_04"
    case = next(x for x in review_inputs.cases() if x[1] == name)
    _, _, q, _, _, k, s, _ = case
    group = next(g for g in review_budget.read() if g["Guide5"]["case"] == name)
    model = plan(q, k, s)
    score = s.copy()
    score[tuple(model.sites.T)] = False
    values = np.array(review_budget.depths(group["Guide5"]))
    values[4] += 8
    assert preview_effect.evaluate(model, case, score, values, None)[0] == 15
    assert preview_effect.evaluate(model, case, score, values, 1)[0] == 97
