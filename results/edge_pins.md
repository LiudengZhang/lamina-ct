# When the far edge can be identified

**Three simulated XYZ points brought three of four later extensions under the failure threshold.** In the fourth, 755 of 6,397 other vertices still missed or strayed too far. Start with the automatic output and compare before replacing any part of your working mesh.

[Try the PHerc1667 example offline](../EXTEND.md#add-verified-points-at-the-far-edge) · [Every trial](edge_pins.csv) · [Locations](../benchmark/side_transfer.json) · [Coordinate checks](edge_pins_native.log)

![All four later windows with the approved strip to the left. Large errors in red and supplied points in gold. One point makes the bottom row worse.](edge_pins.png)

For a single point away from the center, see [the joint fit and four more windows](edge_offset.md). The center and three-point layouts here already used that path.

## What the points supply

We masked 80 × 80 squares on registered meshes. A 40- or 64-column strip to the left was visible. The same CPU tracer received either no additional input, the XYZ of the far column at row 40 or that point plus rows 10 and 69. Rows start at zero within the target. The points change the boundary conditions, including whether the tracer needs its moving front. This can change the entire surface.

The supplied positions come from the hidden mesh at those grid indices only. The simulation assumes a reviewer can establish that correspondence. It does not measure visibility, human accuracy or time. If the trace is ambiguous, leave the constraint out. These are simulated gaps on real CT.

All methods return the full square. We exclude the same three locations from every score. A large error means a missing match or a normal distance at least half the local winding spacing. More than 10% fails. [Geometry definition](edges.md#what-the-comparison-measures). Scores and CPU seconds are case means. CPU excludes volume reads, review and the initial automatic fit if a user runs both. The historical timings and the new runs used different environments.

## Three groups of four

The first four windows on PHerc1447 and PHerc1667 helped develop the layouts. We fixed the same layouts before testing windows 2 and 3 on each chart. Those four later windows were drawn with a separate seed. The locations were fixed locally before fitting, without public preregistration. All eight are on familiar scans. Windows are separated in chart coordinates but CT context can overlap. The four PHerc0139 tasks are the previously studied 80-cell extensions from [the 13-task comparison](edges.md).

| Group | Points | Failures | Corrected / added | Remaining | Coverage | Worst window | Largest connected error | Score | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pilot | 0 | 3 | — | 8,322 | 74.68% | 75.11% | 4,625 | 54.91 | 4.77 |
| Pilot | 1 | 2 | 3,303 / 579 | 5,598 | 86.36% | 47.51% | 1,540 | 66.13 | 2.08 |
| Pilot | 3 | 2 | 5,538 / 971 | 3,755 | 90.69% | 29.20% | 853 | 73.24 | 2.17 |
| Later | 0 | 4 | — | 5,915 | 95.29% | 33.77% | 1,916 | 53.87 | 5.29 |
| Later | 1 | 2 | 3,106 / 1,053 | 3,862 | 97.15% | 30.20% | 1,255 | 67.54 | 2.12 |
| Later | 3 | 1 | 4,104 / 427 | 2,238 | 98.82% | 11.80% | 537 | 73.99 | 2.06 |
| PHerc0139 | 0 | 0 | — | 1,220 | 99.35% | 6.72% | 208 | 82.89 | 9.18 |
| PHerc0139 | 1 | 1 | 290 / 336 | 1,266 | 99.18% | 10.55% | 253 | 83.00 | 2.35 |
| PHerc0139 | 3 | 0 | 514 / 238 | 944 | 99.79% | 7.39% | 225 | 84.99 | 2.54 |

Both layouts recovered 1/3 pilot failures and lost 0/1 passes. On the later group they recovered 2/4 and 3/4 respectively, with 0/0 passes available to lose. On PHerc0139 both recovered 0/0. One point lost 1/4 passes and three lost 0/4. Winding 059 L2 went from 430 large errors to 675 with one point and 473 with three. Even accurate coordinates can worsen a good trace.

GrowPatch, SurfNet and the combined path have no published rows for the eight other locations. The [matched automatic comparison](edges.md) uses the original full masks and published competitor rows. Adding XYZ gives Lamina more information, so we keep these trials separate.

## Perturbing the center point

Move only the center point by a signed number of selected-level voxels along the automatic surface normal. The two outer points, when supplied, remain exact. Every requested point was simulated, with zero skips. We did not screen for visible CT signal or use the reference normal to choose the direction. The signs are relative to the chart orientation.

| Group | Points | Failures at −1 / +1 | Failures at −8 / +8 | Added errors at −8 / +8 |
|---|---:|---:|---:|---:|
| Pilot | 1 | 2 / 2 | 3 / 3 | 1,533 / 2,348 |
| Pilot | 3 | 2 / 2 | 2 / 3 | 720 / 2,073 |
| Later | 1 | 3 / 2 | 3 / 2 | 2,932 / 482 |
| Later | 3 | 1 / 1 | 3 / 1 | 628 / 564 |
| PHerc0139 | 1 | 1 / 1 | 2 / 3 | 2,219 / 1,847 |
| PHerc0139 | 3 | 0 / 0 | 0 / 1 | 477 / 914 |

Each entry has four windows per sign. In the later group, the three-point fit left 2,319 and 2,215 large errors at −1 and +1. At −8 it left 3,665, at +8 it left 2,091. One direction still loses two of the three recoveries. The two outer points cannot guarantee a safe result when the center is wrong. The [per-window ledger](edge_pins.csv) includes all 132 fits, component sizes, missing matches, corrected and introduced errors and CPU time.

**Correction to the three-point stress test.** The [first run](https://github.com/LiudengZhang/lamina-ct/blob/03b8fc687bffa228ef7a979fee4bff676632aa9e/results/edge_pins.csv) moved the center along the upper point’s normal because the masked array was in row order. On w056 those directions differ by 78°. We kept [the original predictions](../examples/edge_stress.npz) for provenance and reran all 48 three-point perturbations using the center normal in [the corrected archive](../examples/edge_stress_center.npz). Group failure counts stayed the same, but the number of added errors at +8 on PHerc0139 rose from 517 to 914. The other 84 rows are identical.

## Why the automatic default stayed the same

An earlier experiment projected 5% of the difference to a thin plate onto the CT surface normal, limited the step to one voxel and weighted it by squared positive normal agreement. It changed only 80-cell extensions. On all 13 PHerc0139 tasks, large errors fell from 1,445 to 1,155, with 319 fixed and 29 introduced. On the pilot windows the total rose from 8,329 to 8,707, then from 5,923 to 6,294 on the later windows. These totals use every target cell. We rejected that correction. [Archive](edge_prior.csv)

## Reproduce

Use the [benchmark setup](../benchmark/README.md#setup). The bundled coordinates allow offline replay. The first command checks the rejected automatic correction and the second checks the point trials. Each CT run records a SHA-256 digest over the requested bounds and slab bytes. The scorer never receives modified reference normals.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.edge_prior
python -m benchmark.edge_pins
python -m benchmark.edge_check --out work/example
python -m benchmark.edge_check --figure work/edges.png
```

To rebuild from public data, allow several GiB for a partial Zarr cache. Do not use it as a complete scan. The [eight window origins](../benchmark/side_transfer.json) specify top left corners including the strip. We used NumPy default_rng with seeds 2026122916 and 2026122917 respectively. Each draw sampled two 80 × 120 rectangles per scan from finite positive geometry after two binary erosions, avoiding prior windows from the [visible](../benchmark/visible_sites.py) and [large](../benchmark/large_other.json) studies with a 15-cell gap. The second draw also excluded the first. Positions were selected before each batch of fits. For these crops we compute reference normals within the rectangle with one-sided differences at its boundaries.

```sh
mkdir -p work/fits
python -m benchmark.side_transfer --check --mesh work
for i in 0 1 2 3 4 5 6 7
do
  python -m benchmark.side_transfer --mesh work --cache work/ct --case "$i" --out "work/fits/$i.npz"
done
python -m benchmark.edge_prior --build work work/fits --bundle work/strips.npz
python -m benchmark.edge_pins --build work/ct --bundle work/pins.npz --stress-bundle work/stress.npz
```

The final command uses the bundled starting meshes and runs the pinned CT fits. To rebuild the original PHerc0139 automatic estimates see [the upstream comparison](edges.md#replay-or-rebuild). Input geometry and derived outputs retain [CC BY-NC 4.0](../ATTRIBUTION.md#far-edge-constraints).

[Native readback](edge_pins_native.log) checked all four offline meshes and both fresh pinned CLI exports on PHerc1667 window 1. Each OBJ agreed with its tifxyz exactly at float32 precision. The one-point CLI output matched the bundled example. The three-point export differed in four coordinate components by at most 0.003907 level-zero voxels after converting the stored float32 level-two prediction back to level zero.
