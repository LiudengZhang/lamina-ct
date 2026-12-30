# Repairing 160 × 160 holes on a CPU

**The CPU fit passed all nine large enclosed holes in the published PHerc0139 subset.** GrowPatch → SurfNet passed all nine too. On four more PHerc0139 windows, taking half the CT update instead of the full step reduced failures from one to zero. The hardest of those four remained close to the threshold at 9.48%. [On two other scrolls](#two-further-scrolls), one of four repairs failed at 21.12%. Treat each output as a proposal.

[Scores and source lines](large.csv) · [Paired predictions](../examples/large.npz) · [Method comparison](#nine-published-tasks) · [Additional locations](#new-locations) · [Native converter log](large_native.log)

## Inspect a repair

After [setup](../benchmark/README.md#setup), run these commands from a checkout. The first command downloads a verified PHerc0139 chart on first use. It rescores the saved predictions and exports five local tifxyz crops. Use a new output path.

```sh
case_id=0139_w058__01_fill_ring_k64_s160__L1
python -m benchmark.large_replay --mesh work/meshes --case "$case_id" --out work/large
d=work/large/$case_id
python -m lamina.repair --large --sheet "$d/Input.tifxyz" --at 156 156 --preview
```

Open `Input.tifxyz`, `Large.tifxyz` and `Reference.tifxyz` in a mesh viewer. Check the bottom edge in particular. `V1` and `Full` show the two controls. These are local crops. To recompute the fit, the next command fetches just the requested CT blocks, verifies their combined hash and compares both stages with the saved predictions. This partial cache is only suitable for the exact example below.

```sh
python -m benchmark.large_replay --mesh work/meshes --case "$case_id" --fit --cache work/blocks
scan=work/blocks/PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr/0
python -m lamina.repair --large --sheet "$d/Input.tifxyz" --at 156 156 \
  --volume "$scan" --out work/candidate.tifxyz
```

We compared the output of this command with the saved prediction. All 25,600 repaired coordinates agreed exactly and all 71,744 other entries matched the input. The native VC converter read back all 82,944 valid vertices exactly. [Use your own scan](../REPAIR.md#larger-closed-gaps)

## Where the fit misses

![PHerc0139 winding 058. Three fits of the same hidden square and a common CT section through the row with the most errors remaining after half a step.](large.png)

On w058 site 1 with the 64-cell ring, published large-error rates were 12.69% for GrowPatch, 20.63% for SurfNet alone and 7.56% for the combination. Lamina's half step left 539 large or missing vertices (2.11%), with 378 in one connected group. Compared with the initial phase fit it corrected 139 and introduced 107. The dark region marks unmatched queries even though the solver produced XYZ at every cell.

The lower panels show CT samples along reference normals for target row 141, selected after scoring to expose the largest number of remaining errors. The dashed line marks reference depth zero. The trace shows signed normal error and breaks where the match is missing. The hidden surface enters this [rendering](../benchmark/large_figure.py) and scoring only. The upstream results supply scalar scores, so the three displayed meshes are all Lamina runs.

## Where refinement hurts

![PHerc0139 winding 059 at site 2. A central group of errors grows after refinement. The lower panels show reference row 22 in all three fits.](large_loss.png)

This is our largest loss to GrowPatch → SurfNet. At w059 site 2 the half step reduced missing matches from 68 to 41, yet the total large or missing count climbed from 1,418 to 1,625. It corrected 145 points and added 352, leaving a connected region of 815. The full step added 988. All three Lamina fits passed the threshold. The combined method scored 85.60 against our 80.94. In both figures the error map shows the whole square and the lower strip magnifies depth.

## Nine published tasks

These are **all** 160 × 160 `fill / ring` tasks in [subset80](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/results/subset80.txt). Each mask hides 25,600 vertices on a real registered t2 surface. These are simulated holes, separate from the [12 smaller holes](match.md) and [13 small side extensions](edges.md). Seven centers occur here, all previously used for smaller fills or extensions. This comparison is retrospective.

| Method | Score / 100 | Failures | Coverage | Mean large or missing | Worst task | Mean seconds |
|---|---:|---:|---:|---:|---:|---:|
| GrowPatch | 84.72 | 3 | 98.52% | 7.12% | 13.07% | 90.26 |
| SurfNet alone | 85.20 | 5 | 94.66% | 9.61% | 20.63% | 106.17 |
| GrowPatch → SurfNet | 90.35 | 0 | 98.28% | 4.55% | 7.56% | 114.36 |
| Recto local solver | 85.26 | 3 | 97.15% | 5.54% | 11.07% | 27.34 |
| Thin plate | 35.16 | 9 | 68.64% | 54.23% | 60.89% | — |
| Lamina V1 phase only | 88.56 | 0 | 99.63% | 3.73% | 9.32% | 35.72 |
| Lamina full refinement | 86.84 | 0 | 99.77% | 2.96% | 8.32% | 42.08 |
| **Lamina half step** | **90.18** | **0** | **99.76%** | **3.05%** | **7.07%** | **42.08** |

The first five rows use [published measurements](../benchmark/large_cases.json) by Mihajlo Nestorović at revision `54435f43`. We ran the Lamina CPU fits. All rows use the same target, authorized ring and geometry rule. Lamina only takes the inner 15 approved cells on each side and local raw CT. The other systems can use the full 20- or 64-cell rim. GrowPatch uses surface predictions and normal grids, and the combined path starts from GrowPatch. We did not rerun their models or edit their predictions.

A recovery means Lamina passed a task where the baseline failed. A regression is the reverse. The same location can fail more than one baseline.

| Published baseline | Recovered / failures | Regressed / passes | Sites with at least one failure | Lamina scored higher |
|---|---:|---:|---|---:|
| GrowPatch | 3/3 | 0/6 | w058 L1 twice, w059 L2 | 8/9 |
| SurfNet alone | 5/5 | 0/4 | w057 L2, w058 L1 twice, w059 L0 and L2 | 6/9 |
| GrowPatch → SurfNet | 0/0 | 0/9 | None | 5/9 |

The denominators above weight published tasks equally. Each of w056 L0 and w058 L1 has two rim widths giving identical Lamina inputs. We ran seven fits for nine rows. Averaging rim variants within each center first gives **90.85** for Lamina and **90.78** for the combination. The ordering depends on weighting. These small differences give little evidence of a clear winner.

All targets were filled. Coverage measures whether a reference query has a usable surface match. A miss counts once as a large error. Matched errors use absolute distance along the reference normal, with full credit through two voxels and a linear decrease to zero at half the winding spacing. A case fails if **more than 10%** are missing or reach that half-spacing limit. The largest region uses four-neighbor connectivity. These are geometry measurements from this benchmark. They establish neither a prize score nor human time saved.

[Published wall times](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/results/ways.json) and local process CPU seconds are different measurements. Our numbers include local Zarr reads and fetching overhead on CPU, excluding network wait, final checksums, scoring and mesh export. Both update sizes share one refinement. We charge both through that step. Seven distinct solves took 296.38 CPU seconds. Hardware, network and timer differences preclude a speedup claim.

## New locations

We fixed the method and the four [additional PHerc0139 windows](../benchmark/large_cases.json) locally before fitting these windows. We used the same V1 phase fit plus half of one residual CT registration everywhere. A mesh-only draw with seed `2026122913` excludes the 80 upstream windows and 12 additional small-hole windows, with at least 30 cells between rectangles on a chart. This was an internal freeze in the same release. CT voxels may overlap between windings.

| PHerc0139 | Score | Failures | Coverage | Mean large or missing | Worst task | CPU s / task |
|---|---:|---:|---:|---:|---:|---:|
| V1 | 88.43 | 1/4 | 99.83% | 3.77% | 11.35% | 33.77 |
| Full | 88.43 | 1/4 | 99.90% | 3.59% | 12.00% | 39.46 |
| Half | 89.72 | 0/4 | 99.89% | 2.98% | 9.48% | 39.46 |

Against V1, the half step recovered **1/1**, regressed on **0/3**, fixed 1,316 vertices and added 507 errors across 102,400 targets. On w056 alone it fixed 890 and added 412. On w058 the full step had fewer large errors than the half step. These windows have no matching published model scores.

## Two further scrolls

We then fixed two locations each on PHerc1447 w062 at level 0 and PHerc1667 w030 at level 2. The [mesh-only sampler](../benchmark/large_other.py) uses seed `2026122914`, [earlier chart exclusions](../benchmark/visible_sites.py) and a 15-cell gap. We applied the same fit and a nominal 122.2 µm winding spacing for scoring, following the earlier protocol for these charts. All four locations use simulated 160 × 160 masks. They are separate from PHerc0139 and from the published comparisons. Both sets of additional locations were fixed locally and released alongside results. [Window coordinates](../benchmark/large_other.json) · [All 12 rows](large_other.csv) · [Saved fits](../examples/large_other.npz)

| Two windows per scroll | Score | Failures | Coverage | Mean large or missing | Worst | CPU s / task |
|---|---:|---:|---:|---:|---:|---:|
| PHerc1447 phase | 89.23 | 0/2 | 99.93% | 2.18% | 4.10% | 25.28 |
| PHerc1447 full | 90.99 | 0/2 | 100% | 0.80% | 0.93% | 30.29 |
| PHerc1447 half | 91.37 | 0/2 | 100% | 1.26% | 2.21% | 30.29 |
| PHerc1667 phase | 74.29 | 1/2 | 93.04% | 14.35% | 22.46% | 29.21 |
| PHerc1667 full | 74.37 | 1/2 | 94.49% | 13.27% | 19.93% | 33.14 |
| PHerc1667 half | 75.62 | 1/2 | 93.73% | 13.54% | 21.12% | 33.14 |

Relative to phase alone, the half step fixed 485 points and added 11 on PHerc1447 (0/0 cases recovered, 0/2 regressed). The second window worsened by nine points. On PHerc1667 it fixed 609 and added 195 (0/1 recovered, 0/1 regressed). The full step left fewer large errors on both scrolls overall. We kept the original half step on every case.

**Do not accept the second PHerc1667 repair without inspection.** The half step left 5,407 large or missing vertices, including 2,964 unmatched queries. The largest connected group spans 3,447 vertices. The region includes sparse CT blocks. The fetcher uses a zero fill only after verifying the missing object key and the Zarr fill value. This observation alone cannot explain the failure.

### Inspect the failed location before reading CT

```sh
python -m benchmark.large_other --mesh work/other
python -m lamina.repair --large --sheet work/other/meshes/pherc1667_w030 \
  --at 793 1053 --redo 160 --preview
python -m benchmark.large_bends --mesh work/meshes --other work/other
```

The first command fetches the two registered charts, verifies the draw and replays the saved outputs. Add `--fit` to recompute from CT. The second command reads only the original mesh. At row 874, column 964 the first of seven fixed quads needs a closer look. The fit adds four suspect quads touching the target. The hidden reference has none in the target. No point was removed, corrected or exempted from scoring by this check.

We added the [bend warning](../lamina/bends.py) **after** inspecting the failure. It tests both diagonals of each complete quad for a degenerate triangle or a pair of normals at least 90° apart. Among the 17 large tasks, the rim warning also fires on a passing PHerc0139 w057 draw. Only the failed fit triggers the target warning. On 87 earlier small proposals the same check flagged six of 82 passes (rim only) and one of five failures (target only). **Four failures had no warning.** Use this hint to locate a possible fold. Regular-looking meshes can still follow the wrong layer.

![PHerc1667 w030 on the second new 160-cell mask. All three fits fail. Much of the common CT section through row 19 appears black.](large_1667.png)

The CT warning on this case points to **row 730, column 1027** in the original mesh. It uses the 37 central samples already read along the initial trace. Of 25,600 profiles, 2,298 were entirely zero. The largest connected region below the [existing rim-relative signal threshold](../lamina/support.py) covered 4,057 vertices. It contained 2,331 of the final 5,407 large errors. **3,076 errors lay outside the warning area.** The check leaves every coordinate in place. The shaded error map uses the reference for visualization only.

We inspected signal after seeing the scores, on this failure and the w059 loss. The latter had zero all-black profiles. Its largest weak group covered 898 points and contained 665 of 1,625 errors. The existing warning rule did not fire there. Neither a dark CT section nor a sharp bend proves a tear. No simulated mark is credited as a visible recovery in either region.

To repeat the PHerc1667 run, the first command verifies the CPU fit and retains the requested blocks. Use this sparse local cache only for the exact same window. Loading a different area could silently return fill values. The final command fetches the extra CT samples needed for both low-signal checks.

```sh
python -m benchmark.large_other --mesh work/other --case pherc1667_w030__large_1 \
  --fit --cache work/blocks
scan=work/blocks/PHerc1667/volumes/20251217075048-2.399um-0.2m-78keV-masked.zarr/2
python -m lamina.repair --large --sheet work/other/meshes/pherc1667_w030 \
  --at 793 1053 --redo 160 --volume "$scan" --level 2 --out work/check-1667.tifxyz
python -m benchmark.large_figure --mesh work/other --cache work/blocks \
  --winding w030 --out work/w030.png
python -m benchmark.large_bends --mesh work/meshes --other work/other --cache work/blocks
```

On the 1,890 × 1,586 source grid, all 2,971,940 entries outside the square matched the input exactly. The 25,600 predictions matched the archived half step converted to level-zero coordinates. The first suspect quad of the proposed repair was at row 832, column 1029. The warnings were added after the timed fits. No HTML editing or use by an annotator was measured here.

## What changed in the solver

The standard [repair command](../lamina/repair.py) keeps its 80-vertex side limit. Larger automatic repairs require an explicit opt-in. The new path handles a missing component or an explicit redo square up to 160 per side. It fixes the inner 15-cell collar and any valid islands, checks the rim for discontinuities and never reads old target coordinates during the fit. The HTML editor remains outside this path. Use a local CT viewer to decide whether to keep the copy.

[Spatial grouping](../lamina/tiles.py) buckets the profile origins into 128-voxel cubes and reads the bounding box of each group's rays. The phase and tangent solves still see the whole patch, so no joining of independently traced tiles is needed. On the nine matched tasks, the largest **single CT slice request in the first pass** falls from 412,528,126 to 5,636,352 voxels. For uint8 this is about 393.4 to 5.38 MiB. Zarr still loads whole chunks and may reread them. This comparison measures requested slice size only. It cannot predict total I/O or peak process memory. The [sampling test](../tests/test_large.py) checks tiled versus dense interpolation at bucket seams and volume edges.

V1 uses the fixed bending penalty. We round the phase fit and the full refinement to float32 at the handoffs and use the midpoint for every target vertex. This differs from the smaller repair's Adaptive starting surface. No marks, pretrained weights, reference normals or per-case choice enter the method.

## Reproduce the comparison

Use a fresh output folder. The score replay checks all 84 PHerc0139 rows. It uses the four registered meshes and the bundled predictions. Once the meshes are cached it can run offline. To check the pinned source rows, use a checkout of [RectoLocalScrollSolvers at 54435f43](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9) in `work/solvers`.

```sh
python -m benchmark.large_cases work/solvers --cache work/meshes
python -m benchmark.large_control --mesh work/meshes
python -m benchmark.large_replay --mesh work/meshes --out work/large-all
python -m benchmark.native_readback --tool vc_tifxyz2obj --surface work/large-all/*/*.tifxyz
python -m benchmark.large_figure --mesh work/meshes --cache work/blocks --out work/w058.png
python -m benchmark.large_figure --mesh work/meshes --cache work/blocks --winding w059 --out work/w059.png
```

All nine local thin-plate control scores agree with the published values at four decimals on the 0–1 scale. Coverage and large-error fractions differ by at most 0.0001 at the reported precision, with no threshold changes. The [native readback](large_native.log) checked all 65 exported crops. Use `--fit` on the replay to verify new fits against the recorded CT digests and coordinates (absolute tolerance 0.002 voxels). Without `--cache`, CT blocks are discarded between distinct fits. The CSV preserves the original timings.

[Data, licenses and credits](../ATTRIBUTION.md)
