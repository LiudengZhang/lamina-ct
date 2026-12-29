# Ten additional masks on two scrolls

The inputs are CT scans and traced grids from [Vesuvius Challenge open data](https://github.com/ScrollPrize/open-data), under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The task hides parts of real published surfaces. It measures agreement with the published traces, which can themselves contain errors. A hidden square has known geometry for scoring. It is a controlled omission and does not establish successful recovery of a physical tear.

## Rebuild

Install NumPy, SciPy and tifffile. Fetching CT also needs numcodecs, curl and the adjacent scroll_cache.py module. Plan for about 2 GiB of local storage for the two datasets and cached chunks.

```sh
python benchmark/build_holdouts.py work --fetch-ct
```

To build only the metadata, reference arrays, masks and initial estimates, omit `--fetch-ct`. Add `--scroll 0841` or `--scroll 1667` to select one volume. Each task has `work/cases/<case>/case.json` and `arrays.npz`. The source paths and expected SHA-256 digests for each coordinate TIFF appear in the script. The mesh paths are relative to the [public bucket](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/).

## Selection and spacing

We drew five non-overlapping square windows on each source grid in the stored row and column orientation. We reset NumPy's random generator to 20261229 for each scroll. Eligible windows contain only valid vertices after the validity mask is eroded twice. We took the first five eligible windows without conditioning on the image, model output or score.

| Scroll and trace | Input volume | Source cell pitch | CT L2 pitch | Selection window | Target side by case index |
|---|---|---|---|---|---|
| PHerc1667 w030 | 20251217075048 | 47.98 µm | 9.596 µm | 144 × 144 | 40, 40, 40, 40, 40 |
| PHerc0841 w00 | 20260319124803 | 48.06 µm | 9.612 µm | 164 × 164 | 40, 40, 40, 60, 60 |

Cases 0, 2 and 4 have a 40-cell known strip on the left. Cases 1 and 3 have a 20-cell known ring. All targets are squares. Forty cells span about 1.92 mm and sixty about 2.88 mm. The model sees only the known coordinates, a target mask, and CT. We use a fixed reference spacing of 122.2 µm for the error scale, matching the upstream fallback. This is a nominal spacing used for scoring. We did not measure inter-layer distance at these sites.

## Geometry and CT

Each grid step spans 20 full-resolution voxels, or five level-2 voxels. Each coordinate in the level-2 grid is `(L0 - 1.5) / 4`, aligning it with the center of a four-voxel block. No surface interpolation is needed. For a coordinate check, we compared one full-resolution CT chunk in each volume with the corresponding level-2 subregion. The mean absolute difference between four-by-four-by-four block means and the stored 8-bit level-2 data was 0.19 intensity units on PHerc1667 (chunk 61/23/72) and 0.26 on PHerc0841 (38/135/110). This spot check confirms near agreement at these locations.

`K` identifies the known nodes and `S` the target. `E` holds the initial thin-plate extrapolation computed with hidden nodes zeroed. Only `P[K]` is available to the solver. The full `P` and reference normals `N` are for evaluation. Fetch bounds enclose `E[K | S]` plus 56 voxels in each direction. Coordinates are XYZ and arrays of CT intensities are ZYX.

The two holes and three extensions sample one winding per scroll, so nearby cases are not equivalent to independent scrolls. These tasks can assess a frozen method if they were not used to select it. PHerc1667 appears in the [SurfNet training description](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). A comparison to that network here would not demonstrate transfer to an unseen scroll.

## Masked CT observations

All ten tasks are retained, including those with missing signal. In the public masked PHerc1667 scan, case 0 has exact zero CT intensity at 495 of 1,600 known nodes. For case 3 the counts are 1,638 of 4,800 known nodes and 481 of 1,600 target nodes. Case 4 has six such known nodes. No other case had any. These counts use trilinear interpolation at each published reference coordinate with floating-point output and serve only to document input coverage. The file `holdout_checks.json` records them alongside the SHA-256 digest of each uncompressed, C-ordered CT crop.

The placement and thin-plate functions in the script come from [nestorvfx/RectoLocalScrollSolvers](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9), under MIT.
