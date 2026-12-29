# Where to inspect the initial proposal

The CT fit and a smooth continuation of the surrounding rim can diverge. The [editor](../REVIEW.md) can take you to their strongest local disagreement. Follow the layer from both sides in the two curved sections. Check neighboring XY slices when the local stack covers the position. A real fold can explain the difference, and both fits can agree on the wrong layer.

For the original [PHerc0814 gaps](../TRIAL.md), the suggested full-chart positions are row 141, column 1205 in the smaller gap and row 475, column 1346 in the larger one. Neither has reference geometry inside the gap. Both examples are excluded from the counts below.

## Does one inspection point land near an error?

The [replay](priority.py) starts with unedited Adaptive fills. We use **all** 1,600 hidden square vertices or 1,158 hidden irregular vertices, including the five potential mark sites. The [simulated review experiment](REVIEW.md) excluded those five sites. Here a vertex is bad if a reliable match is missing or the absolute normal error is at least 61.1 µm. The error locations are indices on the published reference chart.

For each gap, fix one point per method before looking at the hidden trace. Count a hit if any bad vertex lies within Euclidean distance five chart cells of the point, inclusive. This neighborhood is a disk in the chart. Some positions in it may be invisible in the two crossing sections. A hit says nothing about whether a person noticed or corrected an error.

| Cases | Gaps with any bad vertex | Centre hits | First planned site hits | Disagreement hits | Expected uniform random hits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Earlier 57 | 23 | 5 | 5 | 11 | 5.24 |
| Later 22 squares | 6 | 0 | 0 | 1 | 0.70 |
| Later 8 irregular | 1 | 0 | 1 | 1 | 0.21 |
| **Later 30 combined** | **7** | **0** | **1** | **2** | **0.91** |

The suggested location missed five of the seven affected later gaps. Only one of the two hits was exactly on a bad vertex. Across the earlier 57 it found seven affected neighborhoods missed at the centre and missed one that the centre found, `atlas_PHerc0483B_1`. The alternatives use the nearest target vertex to the rounded mean chart location and [site 1](../lamina/guidance.py), which is designed for spreading corrections. Random expectation sums the fraction of possible target positions within the disk of any bad vertex for each gap. It needs no random draws.

## How it works and where it fails

[Python](../lamina/focus.py) and [JavaScript](../lamina/focus.js) use the initial [rim displacement](../lamina/opposed.py) projected onto each proposal normal. Take the absolute value, assign zero outside the target and apply a Gaussian with standard deviation two chart cells and radius eight. Select the maximum on the target in row-major order. This point describes the starting proposal even after editing. The method uses no reference coordinates inside the gap and changes no geometry.

During development on the earlier 57 we explored raw, smoothed and interior-weighted signals including displacement, curvature, area distortion and changes in surface gradients. Several methods tied at 11 hits. The smoothed absolute normal displacement uses data already present in the editor. We chose the rule before evaluating it on the later 30. All panels use previously studied scans and the number of affected gaps is small.

A high peak does **not** justify rejecting a repair. Of the six later gaps with peaks of at least eight selected-level voxels, three had no bad vertices and only one had a bad vertex within five cells of the suggested location. The tool offers a starting point for inspection. It cannot certify continuity, measure annotation time or establish wrong-layer frequency.

## Reproduce offline

With the [runtime dependencies](../requirements.txt) installed, run from the repository root using a new output path.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m benchmark.priority --csv work/focus.csv
```

[All 87 rows](../results/focus.csv) include local row and column, peak displacement in selected-level voxels, hits within zero, two and five cells, and counts within five. [Bundled inputs and credits](../ATTRIBUTION.md#interactive-editor-and-additional-trials) · [Implementation tests](../tests/test_focus.py)
