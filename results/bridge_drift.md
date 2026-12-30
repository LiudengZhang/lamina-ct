# Correct a bridge from both sides

**Eight additional windows, two scrolls, no new points.** With the same two strips, the optional correction fixed 600 large errors or misses and introduced 44. Five windows improved, two tied and one got worse. One window failed both ways. All 51,200 target positions were returned by both methods.

[Try the meshes](../EXTEND.md#check-a-bridge-from-both-sides) · [All 140 paired trials](bridge_drift.csv) · [Window origins](../benchmark/bridge_drift.json) · [Native readback](bridge_native.log)

![Before, after and changes at every new position on the two scans. Orange indicates introduced errors.](bridge_balance.png)

**Read the first and last rows together.** On PHerc1667 window 13, a patch along the upper edge shrank from 394 connected errors to 90. That window accounts for 397 of the 556 net fixes. On PHerc1667 window 10 the count rose from 68 to 81. On PHerc1447 window 10 the surface still missed a connected run of 798 vertices. Neither CT warning fired there. The absence of a warning cannot establish that a bridge stays on one layer.

[A follow-up using neighboring rows](cross_bridge.md) revisits the failure in window 10 and tests twelve additional windows with the same strip access.

## How the correction works

The standard [bridge](edge_span.md) uses approved strips of 40 and eight columns across a simulated 80 × 80 blank. During fitting the interior can drift despite a smooth join. Along each line of travel we use 37 CT samples per normal to estimate signed phase shifts at the 81 edges between the innermost anchors. We use a six-voxel Gaussian window and periods of 9, 12 and 16 voxels.

Integrate from each end, then smooth each resulting displacement field with a Gaussian of four grid cells across the lines and two along them. If the estimates point in opposite directions, keep the original vertex. Otherwise move halfway toward the smaller estimate along the normal. Limit movement to five selected-level voxels, tapering over six cells at each end. No vertex is dropped. The same rule applies at every location regardless of the warning. The command keeps the initial fit as the default. **Use a separate copy for the correction.**

We explored signed displacement, gain and smoothing on windows 0–9. We fixed the rule above and the warning threshold before evaluating windows 10–13. The latter use seeds 2026122921 and 2026122922, width 128 and the previous location exclusions. Both scans were already studied. These are new locations on registered surfaces with simulated blanks. Neither real tears nor human effort were measured. Published [GrowPatch and SurfNet comparisons](edges.md) use different masks and input access. There is no matched competitor score for this two-strip experiment.

## Paired geometry results

Every row uses both strips and zero pins. A missing normal intersection or distance at least half a winding counts as a large error. More than 640 of 6,400 fails. As before, we omit the extra strip from the scoring triangles. Coverage counts finite matches, worst gives the highest error percentage in one window and cluster is the largest four-connected error count. The metric is local to these experiments.

| Unshifted | Failed | Large or missing | Coverage | Worst | Cluster | Rescues / failures | Losses / passes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Development, base | 9/20 | 14,060 | 95.83% | 33.77% | 2,161 | | |
| Development, balanced | 8/20 | 13,656 | 96.05% | 33.38% | 2,135 | 1/9 | 0/11 |
| Additional, base | 1/8 | 2,400 | 99.46% | 12.80% | 819 | | |
| Additional, balanced | 1/8 | 1,844 | 99.54% | 12.47% | 798 | 0/1 | 0/7 |

On the earlier 20 windows the change fixed 818 and introduced 414 errors. It recovered PHerc1667 window 3 (660 to 598). Five windows had more errors. Mean fitting CPU time excluding CT reads was 2.41 s on development and 2.39 s on additional windows. With the profiles already available, phase measurement and correction took another 9 ms and 17 ms respectively on average. The live option also resamples the final surface for warnings. These timings exclude that second check, export and human review.

## Disturb the far strip

We shifted the entire far strip along its own local normals before fitting. The signs are in chart orientation. All values below use the same positions repeatedly, with no skips. The balanced solver leaves even a displaced input strip fixed.

| Group | Shift | Failures before → after | Rescued | Lost | Fixed / added vertices | Coverage before → after | Worst before → after |
|---|---:|---:|---:|---:|---:|---:|---:|
| Development | −1 | 10 → 9 | 1/10 | 0/10 | 822 / 520 | 95.78 → 96.00% | 29.30 → 28.17% |
| | +1 | 9 → 8 | 1/9 | 0/11 | 909 / 314 | 95.72 → 95.89% | 38.98 → 38.19% |
| | −8 | 19 → 19 | 0/19 | 0/1 | 1,018 / 945 | 94.28 → 94.47% | 45.80 → 46.39% |
| | +8 | 18 → 18 | 0/18 | 0/2 | 1,220 / 527 | 93.29 → 93.49% | 67.23 → 67.36% |
| Additional | −1 | 1 → 1 | 0/1 | 0/7 | 362 / 42 | 99.55 → 99.56% | 14.25 → 13.89% |
| | +1 | 2 → 1 | 1/2 | 0/6 | 517 / 82 | 99.40 → 99.52% | 10.89 → 10.39% |
| | −8 | 7 → 7 | 0/7 | 0/1 | 462 / 148 | 97.62 → 97.65% | 50.67 → 51.70% |
| | +8 | 6 → 6 | 0/6 | 0/2 | 520 / 141 | 95.66 → 96.00% | 41.64 → 40.28% |

**A misplaced far strip remains dangerous.** No ±8 failure was recovered. On PHerc1667 window 13 at −8 the largest cluster grew from 3,164 to 3,265. Across the 40 additional trials neither fit had a sharply bent quad. A smooth surface alone gives little assurance here.

## Where to inspect

The earlier warning detects missing CT or a large weak region. We also sum the signed phase shifts across each complete line, smooth the sums across neighboring lines with a five-cell Gaussian, then warn if the median magnitude reaches eight voxels. Accumulated phase drift measures disagreement. It is neither an XYZ error estimate nor proof of a winding change.

Here are warnings on the **initial** fits, counting flagged failures and flagged passes separately. A flagged pass can still have missing CT. The optional correction checks its output again.

| Group | Perturbation | Failures flagged, weak → either | Passes flagged, weak → either |
|---|---|---:|---:|
| Development | None | 2 → 6 of 9 | 2 → 3 of 11 |
| | ±1 | 3 → 12 of 19 | 4 → 6 of 21 |
| | ±8 | 5 → 26 of 37 | 0 → 0 of 3 |
| Additional | None | 0 → 0 of 1 | 0 → 0 of 7 |
| | ±1 | 0 → 0 of 3 | 0 → 0 of 13 |
| | ±8 | 2 → 6 of 13 | 0 → 0 of 3 |

On PHerc1447 window 8 the weak-signal check was silent despite 1,043 large errors or misses. The new warning points to row 18. Follow the bright bands relative to the zero ticks. Each section follows the proposed surface through the CT without reference coordinates.

![Three sections through PHerc1447 window 8. The median phase drift reached 11.21 voxels.](bridge_1447.png)

For comparison, PHerc1667 window 9 had no large errors or misses. The same display rule chooses the strongest local drift in each third of this window.

![Three sections through PHerc1667 window 9 on the same depth scale.](bridge_1667.png)

## Reproduce

After [setup](../benchmark/README.md#setup), run offline. The replay uses stored float32 edge shifts and proposals to recompute the corrections, both geometric scores, warnings from stored signal summaries and all paired counts. The CSV uses `trial_*` for the balanced result and `row` for the initial drift maximum in the padded demo grid.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p work
python -m benchmark.bridge_drift --figure work/balance.png
python -m benchmark.bridge_demo --out work/bridges
```

To rebuild from public data, use fresh output paths and allow several GiB for CT. This reuses 20 earlier unshifted fits and 16 earlier stress fits, runs 104 additional CT fits and resamples profiles for all 140. The held-out coordinates enter only scoring. The CT digest describes the fit reads. CPU timing columns are excluded from replay comparisons.

```sh
python -m benchmark.bridge_drift --build work/mesh work/ct --folder work/rebuilt
python -m benchmark.bridge_demo --out work/verified --verify-ct work/ct
python -m benchmark.native_readback --tool vc_tifxyz2obj --surface work/verified/*/*.tifxyz
```

The eight live outputs agreed exactly with the offline balanced meshes at level zero. Native VC readback checked 32 meshes including input, base, balanced and live versions. [Data credits and terms](../ATTRIBUTION.md#far-edge-constraints).
