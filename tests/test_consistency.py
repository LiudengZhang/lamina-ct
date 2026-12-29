"""Check the leave-one-out warning against explicit plate responses."""

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from lamina.consistency import suspect
from lamina.guidance import plan
from lamina.panel import b64

NODE = shutil.which("node")


def test_boundary_and_ties_in_plan_order():
    gram = np.eye(6)
    assert suspect(gram, [], []) is None
    assert suspect(gram, [0, 1], [16, -16]) is None
    assert suspect(gram, [0, 1, 5], [8, -8, 0]) is None
    assert suspect(gram, [4, 2, 0], [8.5, -8.5, 0]) == 2
    assert suspect(gram, [1, 4, 3], [-10, 11, 16]) == 3


def test_residual_can_disagree_with_largest_absolute_shift():
    # Strong positive correlation means two large shifts support each other.
    gram = np.full((3, 3), 0.9)
    np.fill_diagonal(gram, 1.0)
    assert suspect(gram, [0, 1, 2], [12, 12, 12]) is None
    assert suspect(gram, [0, 1, 2], [12, 12, -1]) == 2


def test_explicit_reconstruction_and_partial_acceptance():
    r, c = np.mgrid[:20, :20]
    mesh = np.stack([c * 4, r * 4, np.full_like(c, 40)], -1)
    target = np.zeros(r.shape, bool)
    target[4:-4, 4:-4] = True
    model = plan(mesh, ~target, target)
    ids = np.array([4, 0, 2, 3])
    moves = np.array([1, -1.5, 14.5, 0.5])
    gram = model.gram.copy()
    errors = {}
    for i, site in enumerate(ids):
        expected = model.response(np.delete(ids, i), np.delete(moves, i))
        errors[site] = abs(moves[i] - expected[tuple(model.sites[site])])
    assert max(errors.values()) > 8
    assert suspect(gram, ids, moves) == max(errors, key=errors.get)
    np.testing.assert_array_equal(gram, model.gram)
    np.testing.assert_array_equal(ids, [4, 0, 2, 3])
    np.testing.assert_array_equal(moves, [1, -1.5, 14.5, 0.5])


@pytest.mark.parametrize(
    "ids,moves",
    [
        ([0, 0, 2], [0, 0, 0]),
        ([0, 2], [0]),
        ([1], [np.nan]),
        ([0], [16.5]),
        ([3], [1]),
        ([-1], [1]),
        ([0.9], [0]),
    ],
)
def test_invalid_marks(ids, moves):
    with pytest.raises(ValueError):
        suspect(np.eye(3), ids, moves)


@pytest.mark.parametrize("g", [np.eye(2, 3), np.eye(2) * np.nan, [[1, 0], [1, 1]]])
def test_invalid_gram(g):
    with pytest.raises(ValueError):
        suspect(g, [], [])


@pytest.mark.skipif(NODE is None, reason="requires Node.js")
def test_embedded_warning_matches_python():
    # Only the values of the response kernel at planned sites enter the check.
    g = np.full((5, 5), 0.55)
    np.fill_diagonal(g, 1.0)
    data = {
        "gram": g.tolist(),
        "kernel": b64(g, "<f8"),
        "grid": b64(np.full(5, 2), "u1"),
        "h": 1,
        "w": 5,
        "step": 1,
        "sites": [[0, i] for i in range(5)],
        "normal": "",
        "xyz": "",
        "texture": "",
    }
    marks = [
        [None, 12, None, -12, None],
        [1, 0, None, None, 14],
        [10, 10, 10, 10, 10],
        [-15, 1, None, 0, -1],
        [0, 0, -8, None, 0],
    ]
    warning = []
    for values in marks:
        ids = [i for i, v in enumerate(values) if v is not None]
        warning.append(suspect(g, ids, [values[i] for i in ids]))
    html = Path(__file__).resolve().parents[1] / "lamina" / "review.html"
    script = html.read_text().split("<script>", 1)[1].split("// UI", 1)[0]
    script = script.replace("/* CASE_DATA */", json.dumps(data))
    script += "\nconsole.log(JSON.stringify(" + json.dumps(marks) + ".map(suspect)))"
    output = subprocess.run(
        [NODE, "-"], input=script, text=True, capture_output=True, check=True
    )
    assert json.loads(output.stdout) == warning
