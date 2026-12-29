# How often does a repair cross the failure threshold?

**All 12 small closed holes in the published SurfNet panel.** Lamina Adaptive returned a surface for every target and passed the geometric failure check on all twelve. GrowPatch failed on two. SurfNet alone and GrowPatch followed by SurfNet passed all twelve. These are paired comparisons of alternative repairs, not corrections applied to GrowPatch's output.

[Run the offline replay](#replay-without-ct) · [All 108 rows](match.csv) · [Upstream scores by case](../benchmark/match_reference.json) · [Another scroll, development only](match_0211.md)

## What passed, and what got worse?

The benchmark calls a case failed when **more than 10%** of its target vertices lack a match or have an absolute normal error of at least half the local winding spacing. This includes missing coverage. Passing can still leave a localized jump. The 0–100 geometry score gives full credit within two voxels and decreases to zero at the same half-spacing cutoff. Neither measure is a reading score or a prize criterion.

| Published comparator | Its failures | Lamina passed where it failed | Lamina failed where it passed | Adaptive higher / tied / lower by score |
|---|---:|---:|---:|---:|
| GrowPatch | 2 | 2 of 2 | 0 of 10 | 12 / 0 / 0 |
| SurfNet alone | 0 | None to recover | 0 of 12 | 4 / 1 / 7 |
| GrowPatch → SurfNet | 0 | None to recover | 0 of 12 | 5 / 0 / 7 |

**Both GrowPatch failures overlap earlier Lamina development.** Winding 056 site 1 contains an earlier, smaller extension target. Winding 059 site 2 is the exact earlier hole. On the ten remaining cases GrowPatch and the other two comparators all passed. The two recoveries provide no estimate of rescue frequency at unseen locations.

| Method | All 12 | Other 10 | Mean coverage | Mean missing or large error | Worst case, missing or large error |
|---|---:|---:|---:|---:|---:|
| Thin plate | 70.36 | 70.56 | 95.84% | 18.24% | 40.75% |
| GrowPatch | 82.28 | 84.45 | 99.59% | 5.28% | 20.69% |
| Recto local solver | 89.45 | 89.90 | 99.50% | 1.72% | 8.56% |
| GrowPatch → SurfNet | 95.35 | 97.27 | 99.55% | 1.74% | 8.28% |
| SurfNet alone | 96.00 | 96.92 | 99.80% | 0.89% | 3.30% |
| Lamina v1 | 94.27 | 94.96 | 100% | 0.88% | 8.48% |
| **Lamina Adaptive, default repair** | **95.61** | **96.82** | **100%** | **0.80%** | **8.13%** |
| Lamina Polish | 95.79 | 97.17 | 100% | 0.28% | 1.23% |
| Lamina half-step, exploratory | 96.58 | 97.85 | 100% | 0.62% | 5.83% |

The first two numeric columns are mean scores. All other columns use the full panel. Each case has equal weight. There are 62,400 target observations across **nine** winding and location pairs. Two w057 site 0 cases share the target and give Lamina the same local input. Two w058 sites each have nested 40 and 80 cell tests. Counting every published task preserves the upstream comparison but overstates the number of distinct sites. The upstream [SurfNet settings](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/results/surfnet_used_cases.txt) and [recto settings](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/results/recto_used_cases.txt) also used some of these cases.

## Follow the sheet through the gap

On w058 site 0, the 80-cell hole shows one of the largest gains over interpolation. Inspect the center of the texture and the same XY section below it. The rim-only surface leaves the sheet. Adaptive follows its bend. Thin plate scored 49.99, Adaptive 94.65 and standalone SurfNet 91.73. The reference comes from the registered t2 mesh.

![A masked gap, thin plate, Adaptive and the reference at w058 site 0](match.jpg)

**Where the default struggles.** On w056 site 1, Adaptive scored 81.07 and SurfNet 90.64. Adaptive passed, but 520 of 6,400 vertices still crossed the geometric cutoff. The full Polish update reduced that count to 79. Check consecutive slices before accepting any proposal. Both figures show local CT samples from the public masked scan. The rim interpolation is the thin plate. We do not have the other teams' predicted meshes for these figures.

![The same four views at the lowest-scoring Adaptive site on winding 056](match_hard.jpg)

## What changed after this comparison?

The full [Polish](../POLISH.md) update helps on w056 site 1 but drops the score on w057 site 1 from 99.18 to 95.77. The experimental `--half-step` applies half the normal displacement after rounding both endpoints to float32. It uses no reference labels or model weights. Against Adaptive it improved nine scores and reduced three. The largest loss was 0.37 points. Compared with standalone SurfNet it won eight and lost four, including an 8.11 point loss on w056 site 1. Compared with full Polish it has a higher mean score but more large errors.

We tried the midpoint **after inspecting this panel**, so its 96.58 is exploratory. We [locked 12 additional positions and the rule](https://github.com/LiudengZhang/lamina-ct/commit/af68baeac24e8082963ff3346ff41d77de4b6fbf) before predicting them. [Check how well the rule transferred](transfer.md). Each option uses one policy across all cases. No best-per-case selection.

## CPU work and mesh export

`--fast` reuses one factorization for the six tangential updates and skips interpolation at fixed vertices when their profiles are unnecessary or unchanged. In a paired test on the 12 holes it reproduced every Adaptive XYZ coordinate exactly and reduced summed solver CPU time from 51.98 s to 40.50 s (22%). Eleven fits were quicker and one was slower. One timed pair per case, alternating order, single-threaded numerical libraries, with CT in memory. These numbers exclude downloading, loading, scoring and inspection. They do not measure human time or compare hardware against the published methods. [Measurements and export hashes](match_speed.csv) · [Timing code](../benchmark/match_speed.py)

The [native converter](native.md) read all 84 local exports and recovered every vertex to float32 precision with the expected faces. [Conversion log](match_native.log). These are inspection crops in level-zero coordinates. Keep them separate from full working meshes.

## Replay without CT

From a source checkout with Python 3.11 or newer, choose a new output directory.

```sh
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.match_score --out work/matched
```

This rescores the [bundled coordinates](../examples/match.npz), reconstructs the midpoint, checks the published control and verifies the entire table against the CSV. Omit `--out` for a check without writing meshes. Each folder includes the input gap, thin plate (E), four Lamina outputs and reference. The optional native check uses the [VC3D converter](native.md).

```sh
python benchmark/native_readback.py --tool /path/to/vc_tifxyz2obj --surface work/matched/0139*/*.tifxyz
```

## Rebuild from the public CT

We ran Lamina locally. The other scores come from the pinned [80-case subset](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/results/subset80.txt) and published per-case rows, linked in the CSV. We did not rerun their models. The 12 cases include every 1.9–3.8 mm enclosed hole. Sixteen larger holes and 52 other tasks are outside this comparison. None are counted as Lamina successes.

Use the same Python environment and thread settings as above, Git, curl 7.76+ and a new work directory. Allow about 3 GiB for public CT chunks. To regenerate the figures also install the benchmark requirements.

```sh
git clone https://github.com/nestorvfx/RectoLocalScrollSolvers.git work/solvers
git -C work/solvers checkout --detach 54435f432b755469c4214105037507f667dd18f9
python -m benchmark.match_reference work/solvers
python -m benchmark.match_cases work/panel --upstream work/solvers
python -m benchmark.match_predict work/panel --cache work/ct --fetch --out work/predictions
python -m benchmark.match_score --mesh work/panel --predictions work/predictions --bundle work/rebuilt.npz
python -m benchmark.match_speed work/panel --cache work/ct --predictions work/predictions --out work/timing.csv
python -m pip install -r requirements-benchmark.txt
python -m benchmark.match_figure work/panel --cache work/ct --out work/figures
```

The [builder](../benchmark/match_cases.py) reconstructs the published chart locations and validates the thin plate. The solver receives only coordinates in the nearest 15 approved rows and columns around the target, within the available 20- or 64-cell collar. The larger rim is restored unchanged for evaluation. The local CT box comes from a minimum-bending estimate and a margin of 56 voxels. No reference depth, normal or spacing enters the fit. GrowPatch also uses m7 and normal grids. The comparison matches targets and scoring, while input requirements differ.

Our [CPU implementation](../benchmark/harness.py) follows the upstream forward triangle metric, using a float64 nearest-node search. All 12 thin-plate scores and coverage fractions match the published four-decimal values. Three thin-plate threshold counts differ by one vertex out of 6,400, changing no pass/fail decision. The supplied w059 example reproduces its upstream coordinates exactly. [Plan and limitations](../benchmark/MATCH_PLAN.md) · [Sources and licenses](../ATTRIBUTION.md)
