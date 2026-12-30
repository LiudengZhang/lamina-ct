# One point away from the center

With an isolated point on the far edge, the old extension could grow a second front around a point with no local orientation. **Fitting that point together with the approved strip cut failures from seven to three in eight paired trials.** Each pair used the same simulated point and the same scan. These are two trials on each of four new locations, all on previously studied scrolls.

[Export the examples](#try-the-same-cases) · [All 156 fits](edge_offset.csv) · [Four window origins](../benchmark/edge_offset.json) · [VC readback](edge_offset_native.log)

![Four additional windows. Read across from the automatic fit to upper and lower points, each before and after the change.](edge_offset.png)

**Look at the second row.** With an upper point, errors fell from 788 to 440. With a lower point they rose from 1,083 to 1,518. Both joint fits had zero sharply bent quads. A smooth mesh can still end up on the wrong layer. The first row stayed above the failure line for both points.

## What changed

For an 80 × 80 square, the old tracer used overlapping bands when the unsupported distance beyond the known convex hull exceeded 48 cells. A single point at row 10 or 69 of the last column still triggers that path. It starts the first band around both the strip and the isolated point. A point at row 40 already takes the joint path.

Now `lamina.extend` fits from all approved coordinates together when pins form a separate component from the strip. A warning locates the first bent or degenerate quad if either triangulation produces opposing or zero normals. This check cannot establish layer identity. Unpinned tracing, the generic mask CLI and the historical solver are unchanged. No reference data or scoring is needed to select the path.

## Same point, different solver

We simulated a blank extension on registered CT geometry. The tracer received a left strip of width 40 or 64 and exactly one supplied XYZ taken at the prescribed grid index. We fitted both positions separately on every window, with no skips or per-case selection. All 6,400 positions were returned in each trial. The score excludes rows 10, 40 and 69 of the far column for every layout, leaving 6,397 vertices. A missing match or normal distance of at least half a winding counts as a large error. Over 10% fails. Coverage measures finite matches. Largest is the maximum four-connected error count. CPU seconds are means excluding CT reads and review.

Each row compares eight trials. Rescues use old failures as denominator and losses use old passes. Fixed and added count individual scored vertices. Arrows run from the old pinned solver to the joint fit.

| Group | Failures | Rescued / lost | Fixed / added | Coverage | Worst error rate | Largest | Bent quads | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PHerc0139 development | 7 → 1 | 6/7 · 0/1 | 8,554 / 535 | 85.60 → 99.30% | 39.27 → 13.01% | 2,295 → 297 | 2,472 → 0 | 7.07 → 2.67 |
| Pilot 0–1 | 8 → 4 | 4/8 · 0/0 | 10,466 / 3,096 | 66.52 → 81.02% | 71.31 → 74.75% | 4,061 → 4,161 | 2,393 → 88 | 6.41 → 2.34 |
| Previous 2–3 | 8 → 6 | 2/8 · 0/0 | 10,766 / 1,972 | 81.44 → 96.64% | 58.62 → 26.32% | 3,673 → 1,556 | 1,793 → 0 | 5.80 → 2.30 |
| New 4–5 | 7 → 3 | 4/7 · 0/1 | 8,065 / 1,448 | 77.62 → 91.07% | 57.03 → 43.55% | 3,648 → 2,764 | 2,002 → 0 | 6.35 → 2.31 |

The first three groups are [development data](edge_pins.md). PHerc0139 includes overlapping masks. The pilot’s worst region grew on PHerc1447 window 0. On PHerc0139 w059 L2 the upper point still failed with 832 errors, versus 430 without a point. The [matched automatic comparison](edges.md) uses published GrowPatch, SurfNet and combined rows. None of those scores applies to a solver given extra XYZ.

The last group uses PHerc1447 w062 and PHerc1667 w030. We fixed the locations and the two off-center trials locally before fitting. Seed 2026122918 repeats the [strip sampling procedure](edge_pins.md#reproduce), also excluding all eight earlier strip windows. CT context can overlap. No blind human annotation, real tear or time savings were measured.

## What if the point is wrong?

We displaced each point along its own automatic normal in selected-level voxels. Both solvers received the same rounded float32 XYZ. Each sign has eight paired trials on the four new windows, zero skips. These repeated perturbations are sensitivity checks. They do not model actual annotation frequencies.

| Shift | Failures | Rescued / lost | Fixed / added | Coverage | Worst error rate | Largest | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|
| −1 | 8 → 3 | 5/8 · 0/0 | 11,381 / 1,112 | 72.26 → 91.26% | 68.34 → 43.24% | 4,352 → 2,744 | 6.83 → 2.25 |
| +1 | 7 → 3 | 4/7 · 0/1 | 8,409 / 1,153 | 73.68 → 90.90% | 52.98 → 44.35% | 3,386 → 2,814 | 5.77 → 2.12 |
| −8 | 8 → 3 | 5/8 · 0/0 | 7,570 / 998 | 77.95 → 92.68% | 56.68 → 42.74% | 3,625 → 2,523 | 6.27 → 2.23 |
| +8 | 7 → 5 | 2/7 · 0/1 | 5,574 / 1,889 | 73.84 → 87.92% | 65.73 → 53.79% | 4,205 → 3,429 | 6.08 → 2.22 |

Compared with exact joint fits, +8 lost two passes, both with the upper point. At +8 the old pinned solver had only one passing trial. No layout can verify its own input.

## How much input helps?

On the same four new masks, a separate comparison against automatic tracing used exact simulated points. The two outer points alone rescued the same two failures as all three. On previous windows 2–3, the outer pair rescued only one of four versus three of four for all three points. Do not infer a universal two-point rule.

| Layout | Failures | Rescued / lost | Fixed / added | Remaining | Coverage | Worst | Largest | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Automatic | 3 | — | — | 5,953 | 88.10% | 42.68% | 2,527 | 6.98 |
| Center | 3 | 0/3 · 0/1 | 3,107 / 967 | 3,813 | 93.57% | 32.73% | 1,001 | 2.22 |
| Both outer | 1 | 2/3 · 0/1 | 3,030 / 267 | 3,190 | 94.15% | 38.56% | 2,388 | 2.71 |
| All three | 1 | 2/3 · 0/1 | 3,519 / 335 | 2,769 | 95.24% | 29.23% | 1,751 | 3.20 |

## Try the same cases

After [setup](../benchmark/README.md#setup), these commands use only bundled coordinates.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.edge_offset
python -m benchmark.edge_offset_demo --out work/outer
python -m benchmark.edge_offset_demo --figure work/outer.png
d=work/outer/pherc1447_w062__side_5
python -m lamina.extend --sheet "$d/Input.tifxyz" --at 8 48 --direction right \
  --size 80 --strip 40 --pins "$d/bottom.csv" --preview
```

Open `auto.tifxyz`, `bottom.tifxyz` (old) and `direct_bottom.tifxyz` (joint) in the same volume. Compare against `Reference.tifxyz` only after inspection. Repeat with `top`. Each folder contains both simulated CSVs in level-zero XYZ. To fit the lower point again, replace `--preview` with `--volume "$CT" --level 0 --out "$d/new_bottom.tifxyz"` using the full PHerc1447 Zarr level. Use level 2 and the corresponding array for PHerc1667.

The [ledger](edge_offset.csv) records the baseline of every row. Each `direct_*` row compares to the preceding band fit at the same shift. Other rows compare to the automatic mesh. We checked the eight live CLI exports against the archived joint fits after level conversion. All float32 coordinates agreed. The [native converter](edge_offset_native.log) read 28 offline meshes and eight live exports exactly.

To rerun CT inference from the bundled development inputs and public source data, use a new output folder and allow several GiB for a partial Zarr cache. The replay checks CT slab digests, point coordinates and metrics, excluding CPU time.

```sh
python -m benchmark.edge_offset --build work/mesh work/ct --folder work/rebuilt
```

[Data credit and CC BY-NC 4.0](../ATTRIBUTION.md#far-edge-constraints)
