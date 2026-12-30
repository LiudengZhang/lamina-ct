# When CT falls to zero inside a repair

**Keep the original gap if you cannot see the sheet.** In a heavily masked part of PHerc1667, using only lit centers for phase matching cut the largest error cluster from 20,413 to 10,469 across two layouts. Both repairs still failed. On a separate test with artificial clipping the option increased errors. It is an experimental second copy, off by default.

[Try the command](../EXTEND.md#when-part-of-the-scan-reads-zero) · [All paired results](span_sparse.csv) · [Locations and masks](../benchmark/span_sparse.json) · [Native readback](span_sparse_native.log)

## One difficult location, two inputs

At the [development site](span_stiff.md#two-later-locations) on winding 030, 20,394 of 25,600 withheld positions read zero along the entire ±18 voxel reference profile. We used this finding to develop the option. At inference the only input points are those in the approved band. These are simulated gaps on registered real surfaces.

| Input | Zero anchors | Bad or missing | Fixed / added | Largest group | Sharp bends | CPU seconds |
|---|---:|---:|---:|---:|---:|---:|
| Patches | 3,281/4,427 | 20,828 → 16,439 | 5,566 / 1,177 | 18,728 → 10,469 | 62 → 0 | 18.41 → 19.05 |
| Two strips | 1,876/6,400 | 21,743 → 18,414 | 4,110 / 781 | 20,413 → 9,769 | 0 → 0 | 16.82 → 14.35 |

The first case loses all sharp-bend flags even though **64.2% of the square is still wrong or unmatched**. A smooth shape gives weak evidence here. The CLI fit on patches returned 25,600 vertices and matched the replay coordinates and mask exactly.

## Did the result transfer?

Arrows compare Span with the optional fit. A task fails above 10% missing or severe errors using the [same forward metric](context.md) throughout. Every target counts, including unmatched positions. Coverage measures matches within three lateral voxels. Recovery and loss denominators are default failures and passes. Largest is the largest four-connected bad region. CPU means exclude volume reads and downloads. No tasks were skipped.

| Group | Active | Recoveries | Losses | Bad cells | Fixed / added | Coverage | Worst task | Largest | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Earlier controls | 0/12 | 0/2 | 0/10 | 12,578 → 12,578 | 0 / 0 | 98.55 → 98.55% | 15.42 → 15.42% | 1,329 → 1,329 | 17.41 → 17.42 |
| Development | 2/4 | 0/4 | 0/0 | 48,700 → 40,982 | 9,676 / 1,958 | 59.81 → 68.60% | 84.93 → 71.93% | 20,413 → 10,469 | 16.06 → 15.61 |
| Later locations | 0/4 | 0/0 | 0/4 | 2,050 → 2,050 | 0 / 0 | 99.63 → 99.63% | 4.89 → 4.89% | 792 → 792 | 15.49 → 15.52 |
| Simulated median cut | 6/6 | 0/6 | 0/0 | 69,191 → 70,060 | 14,942 / 15,811 | 65.22 → 72.77% | 52.63 → 52.93% | 11,205 → 12,193 | 16.16 → 15.33 |
| Simulated 80th percentile cut | 4/4 | 0/4 | 0/0 | 53,177 → 51,332 | 6,104 / 4,259 | 62.91 → 64.96% | 66.27 → 63.54% | 11,449 → 11,485 | 17.14 → 15.60 |

**Controls.** We replayed the 12 [original fits](context.md) and resampled their anchors. For any inactive option we reuse the default prediction and add measured preview CPU. The eight matched PHerc0139 tasks therefore have the same comparisons with the [published G, S5 and GF4CmedK rows](../benchmark/context_cases.json). Across three strip tasks, recoveries and losses are 0/0 and 0/3 against GrowPatch, 3/3 and 0/0 against SurfNet, 0/0 and 0/3 against GrowPatch → SurfNet. On five patch tasks these are 3/3 and 0/2, 3/3 and 0/2, 2/2 and 0/3. There are no published comparisons for our additional tasks or artificial cuts.

**Later locations.** We fixed the rule and [draw](../benchmark/context_other.py) before scoring. Seed 2026123012 selected 200-square origins (570,479) on PHerc1447 and (740,112) on PHerc1667. Each 160-square target excludes earlier chart windows, though bands and CT may overlap. The masks share a target on each scroll. All four had zero unlit anchors. These tests check the inactive path only. The two PHerc1447 development cases also stayed unchanged.

**Clipping.** To test active behavior we zeroed CT slices below the floor of the median approved Z on six earlier tasks before interpolation. In a follow-up we applied the same cut at the 80th percentile to the four later tasks after seeing their ordinary results. We fixed that stress level before scoring the clipped fits. The percentages describe anchor depth quantiles, not the fraction of the hidden surface masked. All these tests reuse sites. No clipped scores are pooled with natural scans.

On the six median cuts, coverage increased while the number of bad cells rose by 869. On PHerc1447 patches alone the largest error group grew from 6,117 to 12,193. In the heavier clipping follow-up, three tasks improved, but PHerc1447 patches added 58 net errors. Recover missing scan data first. The method has yet to recover a failed task and lacks an independent natural example of improvement.

## What the option changes

A jump from tissue to zero can look like a sharp feature. In the two difficult PHerc1667 development tasks the default even did worse than a thin plate interpolated from the approved cells alone. The thin plate on the full temporary rectangle had 17,727 bad cells on patches and 19,162 on strips. Enforcing local grid spacing by alternating a rigid frame fit and a position solve made both worse in exploration.

The new option samples only approved points at their selected CT level before deciding whether to activate. We chose a 10% zero fraction after seeing the development examples. This input check is independent of the 10% geometric failure definition.

When active, every phase pass takes the following steps.

1. Sample normal profiles at the current fit. Estimate relative displacement and normalize confidence only among edges with nonzero center samples at **both** ends.
2. On all other edges, favor equal displacement with unit weight. Keep the bending penalty at 6. Exclude zero centers from the approved template and from matching against it. Without a lit template, the template shift is zero.
3. Keep the usual tangent updates and final half registration step. That residual still uses the full profiles. This limits the influence of a mask boundary during phase matching. It does not remove all effects of missing CT.

No reference coordinates or normals enter inference. Both fits use the same anchors and return all 25,600 target vertices. The option adds no marks and cannot be combined with `--stiff`. It changes no default behavior.

## Reproduce

After [installation](../README.md), the following commands fetch public inputs as needed, compare every recorded column except variable timing and export separate surfaces for one difficult task. Use new output directories. The cache is partial, so use it only with the benchmark loader.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m benchmark.span_sparse --group development --mesh work/mesh --cache work/ct \
  --case pherc1667_w030__stiff_patches --out work/sparse
python -m benchmark.span_sparse --group development --mesh work/mesh --cache work/ct
python -m benchmark.span_sparse --group later --mesh work/mesh --cache work/ct
python -m benchmark.span_sparse --group control --cache work/ct
python -m benchmark.span_sparse --group clipped --cache work/ct
python -m benchmark.span_sparse --group severe --mesh work/mesh --cache work/ct
```

Open `work/sparse/development/pherc1667_w030__stiff_patches/` and compare Input, Span and Aware. The case name identifies the [earlier draw](span_stiff.md). Both methods here use the standard penalty. Keep Reference separate until after review. With the complete matching scan, set `CT_L2` to the PHerc1667 array ending in `20251217075048-2.399um-0.2m-78keV-masked.zarr/2` and run the live fit.

```bash
src=work/sparse/development/pherc1667_w030__stiff_patches/Input.tifxyz
python -m lamina.span --sheet "$src" --at 20 20 --level 2 --volume "$CT_L2" --zero-aware --out work/alternative1667.tifxyz
```

[Data attribution and licensing](../ATTRIBUTION.md#scattered-patches-and-two-strip-spans). The software is MIT licensed. Derived scan data and exports retain CC BY-NC 4.0.
