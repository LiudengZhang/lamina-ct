# When a proposal crosses dark CT

An estimated patch can span a tear or cut through empty space. Inspect the first proposal where the signal disappears. A dark area can also reflect weak contrast, absent CT or imperfect registration. Bright regions can still belong to the wrong winding.

[Two PHerc0814 examples](../TRIAL.md) · [Implementation](../lamina/support.py) · [All 79 checks](support.csv)

## How to read the prompt

The warning describes the unedited proposal. A row or column of low signal can be meaningful even when surrounding surface texture looks continuous. Follow the sheet on both sides in the original volume. Leave uncertain regions open. The indicated area marks where to inspect. Its outline does not identify a verified tear boundary.

In the larger PHerc0814 gap the largest dark region spans **271 of 1,158** proposed vertices. On the smaller gap it spans **5 of 893**. The larger region triggers a warning. Neither hole has a reference inside the gap. These two cases helped develop the heuristic.

## Rule

At each grid vertex, sample the CT at 37 integer offsets along the proposal normal from −18 to +18 selected-level voxels. Take the peak within ±2. Set a background reference to the 5th percentile of all 37 samples across fixed vertices and a sheet reference to the median peak of those vertices.

A target is weak if its peak is less than one quarter of the way from the background to the sheet reference. Warn when the largest four-connected group of weak targets contains at least 25 vertices and at least 10% of all targets. Separate warnings cover rim peaks no higher than the background reference and a target profile of 37 zeros. This check cannot detect every missing CT chunk.

## What happened on existing traces

We ran the check on saved Adaptive proposals, before scoring every hidden vertex against the published geometry. A geometric failure here means more than 10% of the 1,600 hidden vertices lack coverage or reach an absolute normal error of at least half the nominal layer spacing. This definition measures agreement with the existing geometry. The presence of physical tears remains unknown.

| Panel | Regions | Geometric failures | Failures with a warning | Warnings below failure threshold |
|---|---:|---:|---:|---:|
| Earlier development | 57 | 5 | 2 | 0 |
| Later, previously scored locations | 22 | 0 | 0 | 1 |

The prompt missed three failures in development. All three warnings across the two panels were on PHerc1447. On the 22 later cases the only warning was region 04, the lowest scoring in that group at 82.66, with 8.125% bad vertices. The group contained no failures under this criterion, so it cannot establish how reliably the prompt catches failures. Absence of a warning should never be treated as permission to merge.

On [eight additional locations](eight.md), one patch triggered this rule. PHerc1667 site 02 was the only Adaptive result with any vertices over the error threshold or missing. Its bad fraction was 3.54%, below the 10% case failure criterion. The warning is useful for directing inspection. It is not a validated segmentation of absent material.

## Reproduce

Prepare the three sets of [guided proposals](../benchmark/GUIDED.md) and the [later automatic comparison](../benchmark/NEW_REGIONS.md) first. Run from the repository root with the same environment.

```sh
python benchmark/support_cases.py --dev ../freshA ../freshB ../atlas --later ../prospective --out results/support.csv
```

All scores, coverage values and bad-vertex rates match the corresponding Adaptive entries in the earlier [development](auto_dev.csv) and [later](auto.csv) tables.
