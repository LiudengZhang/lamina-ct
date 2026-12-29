"""Check the complete-cut replay ledger and both shipped field panels."""

import csv

import numpy as np
import pytest

from benchmark import isolation


def read():
    with isolation.ARCHIVE.open(newline="") as f:
        return list(csv.DictReader(f))


def test_trial_ledger():
    rows = read()
    keys = {(row["case"], row["direction"]) for row in rows}
    assert len(rows) == len(keys) == 178
    assert len({name for name, _ in keys}) == 89
    assert {axis for _, axis in keys} == {"row", "column"}
    assert sum(int(r["far"]) for r in rows) == 131486
    assert sum(int(r["standard_over2"]) for r in rows) == 43834
    for r in rows:
        assert int(r["target"]) == sum(
            int(r[k]) for k in ("kept", "stroke", "detached")
        )
        assert int(r["kept"]) == int(r["edited_piece"]) + int(r["far"])
        assert 0 < int(r["standard_over2"]) <= int(r["far"])
        assert int(r["isolated_over2"]) == float(r["isolated_max"]) == 0
        assert float(r["standard_rim_max"]) == float(r["isolated_rim_max"]) == 0
        assert float(r["standard_pin"]) == float(r["isolated_pin"]) == 8.0
        assert float(r["edited_piece_max_delta"]) == 0


def test_compare_real_kit_records():
    rows = read()
    for size in (893, 1158):
        case = isolation.field_case(size)
        for axis in (0, 1):
            row = isolation.trial(*case, axis)
            match = next(
                i
                for i, r in enumerate(rows)
                if (r["case"], r["direction"]) == (row["case"], row["direction"])
            )
            rows[match] = row
    isolation.verify(rows)
    rows[match]["isolated_over2"] = 1
    with pytest.raises(ValueError, match="isolated_over2"):
        isolation.verify(rows)


def test_discard_unattached_vertices():
    # An interior square isolated from the fixed border has no supported faces.
    grid = np.full((9, 9), 2, dtype="u1")
    grid[[0, -1], :] = grid[:, [0, -1]] = 1
    stroke = grid == 2
    stroke[3:6, 3:6] = False
    kept = isolation.retain(grid, stroke)
    np.testing.assert_array_equal(kept, grid == 1)
