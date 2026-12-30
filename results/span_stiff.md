# When should I compare a stiffer span?

On PHerc1447, doubling the bending penalty brought a repair from **11.76% to 9.69%** large errors or misses at a second location. That clears the benchmark threshold by just 79 cells. **2,408 errors still touch each other.** Inspect the sheet in CT before accepting either copy. On the earlier PHerc1667 strip case the same change nearly tripled the error count.

[Try both copies](../EXTEND.md#compare-two-fits) · [All 32 rows](span_stiff.csv) · [Frozen positions](../benchmark/span_stiff.json) · [Native readback](span_stiff_native.log)

![Three development examples. One PHerc1447 repair crosses the threshold, one still fails, and PHerc1667 gets worse.](span_stiff.png)

The left maps show errors across the full square. Each CT section follows the row with the most changed error flags. Both fits use that same section. We sampled along withheld normals **after scoring** for this illustration. All gaps here are simulated on real registered geometry.

## One change to the fit

We tested whether a stronger penalty on bending during phase alignment could reduce local distortion where patches offer little support. Both fits start from exactly the same approved coordinates, masks and CT. Stiff doubles the penalty from 6 to 12, retaining periods 13, 17, 23 and the half residual step. It needs no new marks. The default remains unchanged. Each fit predicts all 25,600 cells. No tasks or cells were skipped, and we never select a winner using the reference.

A bad cell is missing within three lateral voxels or has absolute normal error at least half the assumed winding spacing. More than 2,560 bad cells fails the task. Coverage is the fraction with a match. Largest group counts four-connected bad cells. The [metric](context.md) tests geometry and cannot confirm sheet identity or predict a prize.

## Paired CPU results

Arrows run from default to Stiff. Recovery and loss denominators are the default failures and passes respectively. CPU seconds are means per fit excluding CT reads, hashing and downloads. Comparing copies costs both fits. These timings do not measure human effort or speedup over another implementation.

| Panel | Recoveries | Losses | Bad cells | Fixed / added | Coverage | Worst task | Largest group | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PHerc0139 strips, 3 | 0/0 | 0/3 | 745 → 666 | 198 / 119 | 99.92 → 100% | 1.39 → 1.18% | 144 → 124 | 14.42 → 11.88 |
| PHerc0139 patches, 5 | 0/0 | 0/5 | 3,320 → 2,743 | 907 / 330 | 99.65 → 99.88% | 9.52 → 6.47% | 948 → 783 | 18.41 → 16.31 |
| Other development, 4 | 1/2 | 0/2 | 8,513 → 9,497 | 1,396 / 2,380 | 96.14 → 96.76% | 15.42 → 13.78% | 1,329 → 2,424 | 18.40 → 16.54 |
| Later locations, 4 | 1/4 | 0/0 | 48,700 → 47,612 | 1,520 / 432 | 59.81 → 61.47% | 84.93 → 84.82% | 20,413 → 20,381 | 14.18 → 13.63 |

**Matched development.** Eight PHerc0139 tasks share five previously studied centers. Both fits pass all eight. Compared with the [published rows](../benchmark/context_cases.json) from [RectoLocalScrollSolvers](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9), the pass/fail comparisons are unchanged. On strips the recoveries and losses are GrowPatch 0/0 and 0/3, SurfNet 3/3 and 0/0, GrowPatch → SurfNet 0/0 and 0/3. On patches they are 3/3 and 0/2, 3/3 and 0/2, 2/2 and 0/3 respectively. These overlap. We ran both Lamina variants locally and used G, S5 and GF4CmedK as published. [Full comparison and timing caveats](context.md). No competitor results exist for the additional positions below.

**Other development.** Both PHerc1447 masks informed the choice of penalty. Reducing it to 2 worsened both, to 3,201 and 4,275 bad cells. At 12, the patch case improved from 2,822 to 2,305 despite peak relative area rising from 2.10 to 2.21. The strips still failed at 3,528, down from 3,947, with a larger connected error. On PHerc1667, errors rose from 1,219 to 2,144 on patches and 525 to 1,520 on strips. Both still pass. The mean score for these four dropped from 79.97 to 78.91.

## Two later locations

We fixed the two penalties and [drew positions](../benchmark/context_other.py) with seed 2026123011 before scoring. Each 160-square target excludes earlier chart windows. Its surrounding band and CT context may overlap prior work. The same two masks share a target at each location. These are two more sites on previously used scans, not four independent tests. The origins below refer to the 200-square windows.

| Site and input | Bad cells | Fixed / added | Missing | Largest group | Outcome |
|---|---:|---:|---:|---:|---|
| PHerc1447 (843,407) patches | 3,010 → 2,481 | 555 / 26 | 1,521 → 993 | 2,982 → 2,408 | fail → pass |
| Same site, strips | 3,119 → 2,962 | 245 / 88 | 1,221 → 974 | 1,890 → 1,777 | fail → fail |
| PHerc1667 (455,544) patches | 20,828 → 20,454 | 547 / 173 | 18,548 → 17,919 | 18,728 → 18,253 | fail → fail |
| Same site, strips | 21,743 → 21,715 | 173 / 145 | 19,862 → 19,570 | 20,413 → 20,381 | fail → fail |

Trying Stiff only when the [expansion warning](context.md#local-expansion) fires would have selected both development failures and **none of the four later failures**. The CSV retry flag records this simulated rule. We do not switch fits automatically.

**What the scan can tell us before fitting.** After observing the failures, we added an optional preview using trilinear CT samples at approved cells only. On the later PHerc1667 site, 3,281/4,427 patch anchors and 1,876/6,400 strip anchors read exactly zero. The other 14 tasks had no zero anchors, including both PHerc1447 sites with failures. An all-zero sample can come from a mask, sparse storage or missing data. A nonzero sample does not verify the layer. Check the scan and registration before spending time on another fit.

In a separate post-score check, 20,394/25,600 hidden PHerc1667 profiles were zero throughout ±18 selected-level voxels along local normals, compared with zero such profiles at the later PHerc1447 site. The preview needs no withheld surface. Its usefulness on future cases remains untested.

## Reproduce

Use new output directories. The first command checks the 12 development pairs offline and writes Input, Span, Stiff and Reference separately. The other commands fetch public data on demand. The later sites rebuild locally from the source meshes and CT. The benchmark cache contains partial scans.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m benchmark.span_stiff --out work/paired
python -m benchmark.span_stiff --case pherc1447_w062__patches --fit Stiff --cache work/ct
python -m benchmark.span_stiff --new --mesh work/mesh --cache work/ct
python -m benchmark.span_support --mesh work/mesh --cache work/ct --diagnose
python -m benchmark.context_figure --stiff --cache work/ct --out work/compare.png
```

The figure requires Matplotlib. Replay checks the recorded metrics and ordered CT slab digests, excluding variable CPU time. [Source credits and data terms](../ATTRIBUTION.md#scattered-patches-and-two-strip-spans).
