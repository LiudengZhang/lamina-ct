# Can a few patches constrain a large repair?

At PHerc0139 winding 058 site 2, a 160 × 160 square is blank. Only 4,329 cells survive in scattered patches around it. With that input, the published GrowPatch → SurfNet result had **41.25%** large errors or misses. The CPU span had **1.98%** (508 of 25,600). Of those, 410 still form a single connected region. Inspect the proposed sheet before accepting it.

[Run the repair](../EXTEND.md#span-a-large-square) · [All 84 rows](context.csv) · [Original scores and links](../benchmark/context_cases.json) · [Offline arrays](../examples/context) · [Credits](../ATTRIBUTION.md)

![Input patches in gold and severe errors in red. The right side shows the corresponding CT sections for two PHerc0139 sites and one PHerc1447 site.](context.png)

**Read down the figure.** The top row shows the biggest net improvement over Plain on the matched panel. The middle is the worst remaining matched case. It gains a new error cluster near the bottom. The last row shows a failure on another scroll. Each CT strip spans ±22 voxels along the withheld normals on the row with the most Plain errors. Lines show signed forward errors, with breaks for unmatched samples. The reference enters only after fitting. These are simulated masks on real registered geometry. No competitor meshes are shown.

## Matched tasks on PHerc0139

We used every two-strip and scattered-patch task in the [pinned subset80](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/results/subset80.txt). **Eight tasks share five centers. All five appeared in earlier hole or extension studies.** Treat them as development data. The two-strip sites also appear in the patch group. The [12 smaller enclosed holes](match.md) and [nine large enclosed tasks](large.md) remain separate.

All methods have the same target and known geometry by task, plus local CT for CT-based methods. Two 20 × 160 strips face each other or scattered patches sit in a 20-cell band. The [mask replay](../benchmark/context_cases.py) calls the original generator and checks every bit, placement and count. Lamina receives only the approved float32 XYZ, binary masks and CT. It requests no new marks. Hidden coordinates and normals never plan a CT read during inference.

We ran Lamina and the thin plate locally. G (GrowPatch), S5 (SurfNet alone), GF4CmedK (GrowPatch → SurfNet), RF and E are **published rows**, including the rivals’ own timing where available. A rescue means Span passes a task the other method failed. A loss means Span fails a task the other passed. There is no second pass on the other method’s output. A zero denominator means no opportunity. Counts overlap across methods.

| Input | Method | Rescues | Losses | Mean score | Coverage | Mean bad | Worst task | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Two strips (3) | G | 0/0 | 0/3 | 89.89 | 99.84% | 2.28% | 4.98% | 84.50 |
| | S5 | 3/3 | 0/0 | 74.54 | 94.12% | 17.90% | 20.61% | 65.30 |
| | GF4CmedK | 0/0 | 0/3 | 91.04 | 99.80% | 1.90% | 4.13% | 99.83 |
| | Span | — | — | 93.38 | 99.92% | 0.97% | 1.39% | 14.42 |
| Patches (5) | G | 3/3 | 0/2 | 75.56 | 93.36% | 15.28% | 45.81% | 117.58 |
| | S5 | 3/3 | 0/2 | 77.00 | 95.38% | 14.65% | 32.81% | 81.88 |
| | GF4CmedK | 2/2 | 0/3 | 81.20 | 93.96% | 12.58% | 41.25% | 134.62 |
| | Span | — | — | 91.88 | 99.65% | 2.59% | 9.52% | 18.41 |

Span passed all eight. GF4CmedK scored higher at w056 L0 (85.79 vs 81.68) and w057 L1 (98.60 vs 97.06), both patches. The largest four-connected error groups were 144 cells on strips and 948 on patches. Published aggregate rows cannot tell us competitor cluster sizes. Lamina times are mean process CPU seconds excluding volume reads, hashing and downloads. [Upstream times](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/results/ways.json) include downloads on different hardware. These are unsuitable for a speedup or human time estimate.

**Scoring.** The [forward geometry metric](../benchmark/harness.py) uses the nearest local triangle. A query with no match within three lateral voxels counts as missing. Missing or absolute normal error at least half the winding spacing counts as bad. A task fails strictly above 10% bad, i.e. more than 2,560 of 25,600. Score gives full credit through two voxels, then falls linearly to zero at half spacing. All cells count, including misses. We compared the recomputed thin plate with E. Coverage and score match at published precision, and the largest bad-rate discrepancy is 0.02 percentage points with no changed failure calls. The CPU implementation and upstream GPU calculation can differ near ties. This benchmark does not determine prize awards.

## What changed

Plain is a research baseline on the supplied domain using phase periods 9, 12, 16 and curvature penalty 4. Direct uses periods 13, 17, 23, penalty 6 and a half registration step on that same domain. Span uses the Direct settings and temporarily solves the empty part of the bounding rectangle too. It discards those auxiliary coordinates. On strips there are no extra cells, so Direct reuses Span exactly. The existing closed-hole command still rejects open rims.

Across the eight matched tasks, **Plain → Span reduced bad cells from 6,426 to 4,065** (3,429 fixed, 1,068 added). Misses fell from 832 to 500. CPU cost increased from 12.58 to 16.91 seconds. All three variants passed every task, including Plain at exactly 10% on w056. There were no skipped tasks or withheld predictions.

Isolating just the extra context on five patch tasks, **Direct → Span** went from 4,303 to 3,320 bad cells (1,441 fixed, 458 added). Misses increased from 432 to 442. The change hurt w056 L0 by 166 cells and w059 L1 by four. On w058 L2 it reduced 1,278 to 508. The same rule runs everywhere. We also checked full residual updates during development. On the eight tasks they reduced bad cells slightly further to 4,043 but lowered mean score from 92.44 to 89.55. We retained the half step.

## Two additional locations

We froze [two new chart positions](../benchmark/context_other.json) and the same half-step rule before checking transfer errors. [Seed 2026123007](../benchmark/context_other.py) selects a valid 200 × 200 window per scan after excluding prior chart windows with a 15-cell buffer. Each window reuses the first matched patch mask and the first strip mask. These are four tasks at **two** sites. Normals use local coordinate differences and the assumed spacing is 122.2 µm divided by the CT pitch. No published competitor rows exist here.

| Chart and input | Plain bad | Span bad | Fixed / added | Span missing | Largest group | Outcome |
|---|---:|---:|---:|---:|---:|---|
| PHerc1447 patches | 4,098 | 2,822 | 1,514 / 238 | 1,291 | 1,139 | fail → fail |
| PHerc1447 strips | 4,495 | 3,947 | 798 / 250 | 2,444 | 1,329 | fail → fail |
| PHerc1667 patches | 2,526 | 1,219 | 1,591 / 284 | 53 | 781 | pass → pass |
| PHerc1667 strips | 448 | 525 | 93 / 170 | 160 | 176 | pass → pass |

Both layouts had 0/1 rescues and 0/1 losses against Plain. Overall coverage rose from 94.38% to 96.14% and mean CPU cost from 14.38 to 18.40 seconds. The worst task fell from 17.56% to 15.42% bad. Every task was attempted. The PHerc1447 strip failure had no all-black profiles or bend warning. An unflagged proposal can still miss a large region. Next, examine the 2,444 unmatched queries there and the 77 net extra errors on PHerc1667 strips. Both sites are now development data.

## Reproduce

After [installation](../README.md), run the first command offline. Add a new output path to export four tifxyz meshes per case. The second command checks a fresh CPU fit on real CT, including the ordered digest of the sampled slabs. It fetches public Zarr chunks into a partial cache. Do not use that cache as a full scan.

```bash
python -m benchmark.context_replay --out work/spans
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m benchmark.context_replay \
  --case 0139_w058__13_context_patches_k20_s160__L2 --fit Span --cache work/ct
```

For source verification, use a checkout of [RectoLocalScrollSolvers at 54435f4](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9) and install PyYAML. The first check reconstructs masks. The second verifies anchors, withheld XYZ and normals against the source meshes. The last command uses Matplotlib and reads CT for the figure only.

```bash
python -m benchmark.context_cases ../RectoLocalScrollSolvers --mesh work/mesh
python -m benchmark.context_replay --mesh work/mesh
python -m benchmark.context_figure --cache work/ct --out work/context.png
```

[Native readback](context_native.log) checked all 12 Span exports using Volume Cartographer. The CT scans and derived surfaces retain [CC BY-NC 4.0](../ATTRIBUTION.md).

## Local expansion

A smooth but stretched mesh can escape the sharp-bend check. The span command now prints a grid location when the peak 11 × 11 mean area reaches 1.5 times the median vertex area of the proposed square. Area is the magnitude of the cross product of the two grid derivatives. The window reflects at the square edges. This check uses only the exported geometry. Inspect the printed location in CT before accepting the copy.

On the same 12 development tasks, the bend check flagged one of the two failures. Adding expansion flagged both, with no alerts on the ten passes. Both failures share **one** PHerc1447 site. We chose the threshold after seeing these ratios. Rerun with `python -m benchmark.span_stretch`.

| Input | Peak ratio | Crop row, column | Bad or missing within 10 rows and columns |
|---|---:|---|---:|
| PHerc1447 patches | 2.10 | 44, 179 | 182/231 |
| PHerc1447 strips | 1.62 | 49, 176 | 196/294 |

Neighborhoods stop at the target edge. The largest ratio among passes was 1.085. The w056 patch with 9.52% bad cells produced no warning. This is a review cue with about 4 ms mean CPU cost here. It changes no coordinates, coverage or scores and rescues no failed tasks.
