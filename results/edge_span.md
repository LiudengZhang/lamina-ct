# A gap with two known sides

**When the same sheet resumes across a gap**, `lamina.extend --bridge` can use the opposite strip without asking for individual XYZ points. On four additional masked windows the bridge recovered two of three one-sided failures. It also recovered two of three failures of a thin plate given both strips. Those two comparisons have different baselines. One window still failed and one geometric pass includes missing CT signal.

[Run it locally](../EXTEND.md#bridge-two-strips) · [All fits](edge_span.csv) · [Offset tests](edge_span_stress.csv) · [Signal checks](edge_span_signal.csv) · [Native readback](edge_span_native.log)

![The same CT and coordinates within each row. Orange is a one-sided fit, green uses the opposite strip too and blue is the withheld mesh.](edge_span_ct.jpg)

**Inspect row three before trusting the score.** On PHerc1667 window 8, the reference itself runs near the scan mask. The bridge had 449 large errors or misses, below the 640 allowed, but three of 6,400 normal profiles were zero throughout ±18 voxels. The largest connected weak area contained 428 vertices. The [live command](edge_span_cli.log) warned at row 10, column 127. Treat this as unresolved for reading. The other recovery, PHerc1447 window 9, passed the signal check. This does not establish legibility.

The panels show triangle intersections at the median target z on each scan level. The reference sets the display plane and crop after inference. Images share bounds, orientation and grayscale limits within each row. Below, the whole square is scored, including the weak area.

![All four test windows. The wider gold strip on the left supplies the original input. The narrow gold strip on the right is the extra input.](edge_span.png)

[Follow-up on eight more windows](bridge_drift.md) tests a correction that needs no extra points, with a CT section export and a stress test of misplaced strips.

## What a bridge costs

All methods return all 6,400 target vertices, with no simulated pins, exclusions or skips. One-sided tracing sees 40 approved columns. The bridge needs **eight additional approved columns** on the opposite side, already registered in the same chart. A two-sided thin plate uses the same 3,840 known coordinates without CT. The CT bridge uses the existing CPU phase solver. Previously this selection needed explicit masks because the extension command correctly rejected the unapproved contact. The old behavior remains the default.

We also tested wider phase periods and curvature weighting estimated from the two strips (`adapt`). It reduced errors on the new four but increased them on both earlier groups. We kept the existing solver for every bridge. No choice depends on the reference. These are simulated blanks on registered real scans, with no human timing. Published GrowPatch, SurfNet and combined measurements cover [different one-sided tasks](edges.md). No competitor result is transferred here.

## Paired results

We used the [same normal-distance test](edges.md#what-the-comparison-measures) throughout. A missing match or distance at least half the winding spacing counts as a large error. More than 10% fails. The opposite strip supplies no extra triangles for scoring. Coverage is the fraction of finite matches. Worst is the highest window error fraction. Largest counts four-connected errors. CPU seconds are mean fitting times excluding CT reads, signal checks, file handling and review. Earlier one-sided times came from previous runs.

| Group | Method | Failed | Large or missing | Coverage | Worst | Largest | CPU s |
|---|---|---:|---:|---:|---:|---:|---:|
| Earlier 0–5 | One side + CT | 10/12 | 20,212 | 86.01% | 75.12% | 4,628 | 5.68 |
| | Two sides, plate | 10/12 | 27,188 | 80.12% | 62.62% | 2,585 | 0.08 |
| | Two sides + CT | 4/12 | 7,154 | 96.03% | 23.17% | 968 | 2.37 |
| Pilot 6–7 | One side + CT | 4/4 | 10,882 | 79.84% | 69.95% | 4,408 | 6.37 |
| | Two sides, plate | 4/4 | 12,481 | 68.71% | 65.28% | 1,915 | 0.07 |
| | Two sides + CT | 4/4 | 5,229 | 91.52% | 33.77% | 2,161 | 2.54 |
| Test 8–9 | One side + CT | 3/4 | 4,182 | 95.43% | 35.34% | 2,235 | 6.08 |
| | Two sides, plate | 3/4 | 5,169 | 97.03% | 32.86% | 1,721 | 0.09 |
| | Two sides + CT | 1/4 | 1,677 | 99.53% | 16.30% | 709 | 2.40 |

| Bridge compared with | Recovered failures | Lost passes | Fixed vertices | Added errors |
|---|---:|---:|---:|---:|
| Earlier one side | 6/10 | 0/2 | 14,681 | 1,623 |
| Earlier plate | 6/10 | 0/2 | 23,580 | 3,546 |
| Pilot one side | 0/4 | 0/0 | 6,076 | 423 |
| Pilot plate | 0/4 | 0/0 | 8,666 | 1,414 |
| Test one side | 2/3 | 0/1 | 2,625 | 120 |
| Test plate | 2/3 | 0/1 | 4,763 | 1,271 |

The pilot failed in all four windows despite fewer errors. On PHerc1447 window 9 the plate made just 71 errors against 185 with CT. Window 8 still had 1,043 with CT. These results are for two familiar scrolls. The four [test origins](../benchmark/edge_span_test.json) were fixed locally before fitting, with seed 2026122920, two per chart, 80 × 128 footprints and a 15-cell separation from earlier chart boxes. CT context can overlap. [Pilot origins](../benchmark/edge_span.json) used seed 2026122919 and the original 80 × 120 draw. We inspected the pilot during development.

## If the opposite side is wrong

We displaced all 640 far vertices along their own strip normals, with the near side unchanged. Each sign uses all four test windows. Offsets are selected-level voxels. Counts are relative to the exact-strip bridge.

| Shift | Failures | Recovered / lost | Fixed / added | Coverage | Worst | Largest | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|
| −1 | 1/4 | 0/1 · 0/3 | 79 / 191 | 99.36% | 18.72% | 1,183 | 2.39 |
| +1 | 1/4 | 0/1 · 0/3 | 98 / 134 | 99.59% | 16.11% | 694 | 2.23 |
| −8 | 4/4 | 0/1 · 3/3 | 400 / 4,345 | 97.71% | 33.58% | 2,064 | 2.18 |
| +8 | 4/4 | 0/1 · 3/3 | 1,000 / 5,051 | 98.07% | 26.52% | 1,661 | 2.05 |

All eight large shifts failed without a sharp bend. The weak-signal warning fired on only one of these eight. We rejected another screen based on nonpositive correlation of mean CT profiles over ±6 voxels on the nearest eight columns of each strip. It flagged 9/20 unshifted pairs and only 19/40 pairs shifted by ±8. The [signal ledger](edge_span_signal.csv) leaves fit diagnostics empty for shifts where we checked only the input strips. **Always verify that the strips belong to the same layer before bridging.**

## Why the point layout stayed unchanged

A separate [development sweep](edge_layouts.csv) used the four earlier PHerc0139 long extensions and windows 0–7 on the other two scans. No opposite strip was used. We excluded the union of all eleven candidate sites from each score, leaving 6,389 positions per case. The original three simulated points on the far column failed in 7/20. Moving only the middle point halfway back failed in 9/20. Insetting all three by 20 cells failed in 10/20, with outer-quarter errors rising from 3,398 to 5,167. Adding two interior points reduced total errors from 14,414 to 10,960 but still failed in 7/20. It rescued PHerc1447 window 7 and lost PHerc1667 window 7. These inputs are simulated exact XYZ, with no visibility guarantee.

## Replay

After [setup](../benchmark/README.md#setup), run offline from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.edge_span
python -m benchmark.edge_span_stress
python -m benchmark.edge_span_demo --out work/bridge
python -m benchmark.edge_span_demo --figure work/maps.png
```

To rerun the additional CT fits and display crops, use fresh output names and a public Zarr cache with several GiB free. The earlier one-sided fits come from [previous archives](edge_offset.md). CT digests cover requested boxes and raw bytes. CPU times are excluded from replay checks.

```sh
python -m benchmark.edge_span --build work/mesh work/ct --bundle work/span.npz
python -m benchmark.edge_span_stress --build work/ct --bundle work/stress.npz
python -m benchmark.edge_span_stress --signal work/ct > work/signal.csv
python -m benchmark.edge_span_ct --cache work/ct --out work/sections.jpg
python -m benchmark.edge_layouts --cache work/ct
```

[Native VC readback](edge_span_native.log) reproduced all 16 offline meshes and four fresh CLI outputs at float32 precision. The level-zero CLI outputs and archived predictions agreed exactly on PHerc1447. On PHerc1667 each export differed in five coordinate components after conversion from level two, by at most 0.001954 level-zero voxels. All coordinates outside the target were preserved.

[Source data and attribution](../ATTRIBUTION.md#far-edge-constraints)
