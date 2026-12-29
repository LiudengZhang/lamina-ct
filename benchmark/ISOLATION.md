# Can a depth edit move a separate piece across an open strip?

We drew a **synthetic one-cell-wide omission** through each starting proposal and moved a single mark by +8 CT voxels. The original edit method moved vertices on both sides. With [isolated edits](../lamina/isolated.py), the entire unmarked piece stayed at its starting position in every replay. The marked piece received exactly the same displacement field as before.

These trials measure how an edit propagates. Both [PHerc0814 field gaps](../TRIAL.md) already existed in a published surface. We constructed the separating strokes for this test. There is no evidence here that either gap is a physical tear or that the imposed shift is correct.

## One example

In the 893-vertex gap, leaving chart row 134 open removed 27 target vertices. Of the 866 retained vertices, 421 lay across the strip from site 1. With a single mark at +8, the original method moved 119 of those 421 vertices by more than two voxels. The largest displacement was 6.866 voxels. Isolation left all 421 unchanged.

| PHerc0814 gap | Full chart stroke | Mark | Retained | Opposite side | Over 2 voxels, original → isolated | Peak, original → isolated |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 893 | Row 134 | 1 | 866 | 421 | 119 → 0 | 6.866 → 0 |
| 893 | Column 1205 | 2 | 854 | 427 | 115 → 0 | 6.805 → 0 |
| 1,158 | Row 471 | 1 | 1,131 | 555 | 143 → 0 | 6.526 → 0 |
| 1,158 | Column 1344 | 3 | 1,116 | 540 | 129 → 0 | 6.599 → 0 |

## All trials

[Per-stroke results](../results/isolation.csv) · [Replay code](isolation.py) · [Regression tests](../tests/test_isolation.py)

| Inputs | Trials | Retained | Opposite side | Over 2 voxels, original → isolated | Peak, original → isolated |
| --- | ---: | ---: | ---: | ---: | ---: |
| Two field gaps | 4 | 3,967 | 1,943 | 506 → 0 | 6.866 → 0 |
| Earlier 57 squares | 114 | 177,840 | 87,160 | 30,067 → 0 | 7.607 → 0 |
| Later 22 squares | 44 | 68,640 | 33,560 | 11,593 → 0 | 7.607 → 0 |
| Eight irregular gaps | 16 | 17,976 | 8,823 | 1,668 → 0 | 6.581 → 0 |
| **Total** | **178** | **268,423** | **131,486** | **43,834 → 0** | **7.607 → 0** |

Counts sum vertex observations across repeated trials. Each gap appears twice. Many trials share the same chart layout and similar edit kernels. These are deterministic checks of a software property. They give no estimate of field error prevalence, geometric accuracy or time saved.

## Protocol

1. Load the initial edit plans from the two field kits. For the [87 other gaps](REVIEW.md), use the bundled Adaptive fills and recompute their five planned sites. No reference depths or accuracy labels enter this test.
2. On separate fresh copies remove all editable vertices at the median row or median column of the target, rounding a half down. Keep the fixed rim. Discard editable vertices without a path of complete quads back to the rim. Each of these 178 patterns produced two editable pieces and no extra detached vertices.
3. Pick the first surviving site in the original plan order. Pin it at +8 selected-level voxels along its original normal. The ledger reports one-based site numbers and zero-based chart coordinates. The two field examples also include the full-chart cut coordinate.
4. The standard method computes the shift using the complete original plan before omissions. The isolated method computes each editable piece's response using only its own marks and masks that response to the piece. Targets sharing a complete quad connect. A path through fixed vertices alone cannot carry an edit.
5. Count retained vertices strictly across the removed line whose absolute normal displacement exceeds two selected-level voxels. This is a reporting threshold. It does not establish damage. Also check for **any** nonzero displacement outside the marked piece, any change to the standard displacement inside that piece, any rim movement or a pin error above 10⁻⁸ voxels. All four checks passed for every trial.

This comparison covers a single mark and complete straight cuts. A brush stroke that leaves a connected path can still transmit movement. Isolation does not refit the starting CT proposal or certify the continuity of either side.

## Reproduce offline

From a source checkout with Python 3.11 or newer, install [runtime dependencies](../requirements.txt) and pytest. After installation the commands use only bundled data. The default command recomputes both orientations and checks the archived CSV row by row. The final command writes a separate copy to a new path.

```sh
python -m pip install -r requirements.txt pytest
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m benchmark.isolation
python -m pytest -q tests/test_isolation.py
python -m benchmark.isolation --csv work/isolation.csv
```

The archive comparison allows 0.00001 voxel for the original peak displacement. All other fields must match exactly. [Input sources and data licensing](../ATTRIBUTION.md)
