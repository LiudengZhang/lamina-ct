import csv
import json

from benchmark.match_fresh import MANIFEST
from benchmark.match_score import BUNDLE, RESULTS, replay
from benchmark.match_transfer import REFERENCE


def test_offline_reference_rows():
    with RESULTS.open() as f:
        archive = list(csv.DictReader(f))
    assert [{k: str(v) for k, v in r.items()} for r in replay(BUNDLE)] == archive


def test_all_locked_sites_and_no_borrowed_scores():
    names = {case["name"] for case in json.loads(MANIFEST.read_text())["windows"]}
    with REFERENCE.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 36
    assert {(r["case"], r["method"]) for r in rows} == {
        (n, m) for n in names for m in ("Adaptive", "Polish", "HalfStep")
    }
    assert all(int(r["cells"]) == 6400 for r in rows)
    assert len({r["ct_sha256"] for r in rows}) == 12


def test_review_does_not_score_sites_and_counts_both_directions():
    from benchmark.match_review import REFERENCE as reviews
    from benchmark.review_budget import METHODS

    with reviews.open() as f:
        rows = list(csv.DictReader(f))
    base = {r["case"]: int(r["bad"]) for r in rows if r["method"] == "HalfStep"}
    assert len(base) == 12
    methods = {"HalfStep", *METHODS[1:]}
    assert len(rows) == len(base) * len(methods)
    assert {(r["case"], r["method"]) for r in rows} == {
        (n, m) for n in base for m in methods
    }
    for row in rows:
        assert int(row["scored"]) == 6395
        assert int(row["bad"]) == base[row["case"]] - int(row["corrected"]) + int(
            row["added"]
        )
