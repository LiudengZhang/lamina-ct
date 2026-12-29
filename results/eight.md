# Eight new windows with one irregular gap outline

We took the 1,158-vertex outline of the [larger gap on PHerc0814](../TRIAL.md), placed it on eight intact areas on two other scans and removed the coordinates inside it. Each area has a published trace for scoring. The original PHerc0814 hole has no such reference.

**The geometry gate barely changed the primary result.** Compared with Polish it gained 0.088 points on PHerc1447 site 01 and tied on the other seven sites, for a mean difference of +0.011. Blend had the best overall score and the fewest large errors. The gated proposal beat Papyrus Fill CT at all eight locations. That comparison measures the full method, including the earlier Adaptive and Polish stages.

[Eight fixed locations](../benchmark/eight.json) · [Selection and comparisons](../benchmark/eight_plan.md) · [All 56 rows](eight.csv) · [Solver and site hashes](../benchmark/eight.sha256)

| Method | PHerc1447, 4 windows | PHerc1667, 4 windows | Mean score | Large error or missing | Coverage |
|---|---:|---:|---:|---:|---:|
| Thin plate | 99.782 | 85.713 | 92.747 | 2.850% | 99.029% |
| Papyrus Fill CT | 96.873 | 92.659 | 94.766 | 0.712% | 99.860% |
| Adaptive | 98.654 | **96.212** | 97.433 | 0.443% | 99.968% |
| Polish | 99.921 | 95.611 | 97.766 | 0.604% | 99.957% |
| Blend | 99.486 | 96.183 | **97.835** | **0.378%** | **100%** |
| Gate | **99.943** | 95.611 | 97.777 | 0.604% | 99.957% |
| Gate + Papyrus Fill | **99.943** | 95.611 | 97.777 | 0.604% | 99.957% |

For the secondary comparison, the [paired gate](../GATE.md) trailed [Blend](../BLEND.md) by 0.058 points on average, with four gains, two losses and two ties. Changes ranged from −1.827 at PHerc1667 site 01 to +1.381 at PHerc1447 site 02. On all eight inputs the gate assigned zero weight to Papyrus Fill, so both gated proposals coincided. There were no Papyrus Fill export warnings. The small number of charts and the high scores on one scan limit what can be inferred.

## Quick replay without CT

Use Python 3.11+ from a source checkout. The [compact data](../examples/eight.npz) contain the common gap mask and, separately for each location, the fixed rim, withheld reference and the Thin Plate, Adaptive, Polish and Papyrus Fill CT predictions. [Replay](../benchmark/replay_eight.py) computes Blend and both gated solutions before reading each reference. It checks the 56 scores, large-error fractions and coverage rates to 0.001 point. This skips the expensive CT-based stages.

```sh
python -m pip install -r requirements.txt
python -m benchmark.replay_eight --out work/eight-patches
```

Omit `--out` for scores only. Export requires a new directory. Each case folder contains the input, seven proposed meshes, the reference, two binary masks and the CT path and crop location. The tifxyz files use global level-zero XYZ. Each is a small inspection patch. Do not use one as a replacement for a full sheet. The [native readback test](native.md) covers these exports.

To rebuild the bundle after running the full procedure with `--save`, use `python -m benchmark.replay_eight --build work/eight --bundle work/rebuilt.npz`.

## Where the fit is difficult

![The lowest-scoring Adaptive result on each scan, shown against the same reference and CT plane](eight_hard.jpg)

The white outline on PHerc1667 site 02 marks a connected region of 130 weak-signal vertices. This was the only Adaptive warning in the eight cases and the only Adaptive patch with missing or large errors. Its large-error or missing rate was 3.54%. The warning and the error refer to the same patch. This does not establish that the pixels coincide, that a tear is present or that the check detects wrong layers in general. A published mesh may also span a physical discontinuity.

![The fourth draw on each scan with the matching XY slice for each surface](eight.jpg)

The second comparison shows site 03 on each chart, chosen by draw order before seeing those two results. The methods produce similar images here. Each image uses the same contrast range across the surface panels of one row and the same XY plane at the rounded median reference depth. A three-sample slab follows each surface. The gold outline marks the target boundary in the surface view. Gold lines on XY indicate fixed geometry. Section intersections use the 01–10 diagonal. The numerical scores use the original comparison harness unchanged.

## Protocol and reproduction

The [runner](../benchmark/eight.py) places the outline without rotation or scaling in grid coordinates. A 42 × 31 bounding rectangle and 15 fixed grid cells on each side give a 72 × 61 window. It excludes all 16 earlier PHerc1447 windows and the five subsequent locations. On PHerc1667 it excludes the five original placement boxes, twelve follow-up windows and the full 180 × 180 quilt. New windows on a chart are disjoint, including collars. This does not guarantee that the CT crops or nearby physical layers are independent. The two scans were previously studied.

Each method receives the same 3,234 known coordinates and 1,158 withheld targets per location. The latter are used as a mask for prediction. The hidden coordinates and normals are reserved for evaluation. No simulated marks are used. All 9,264 targets per method enter the [geometry score](../benchmark/guided_test.py), with equal weight for each location. Full credit extends to two CT voxels of normal error, then decreases linearly to zero at half the nominal 122.2 µm spacing. A normal error at or beyond this cutoff or a missing intersection counts toward the large-error rate. Coverage measures geometrically matched reference points and cannot establish CT support or correct sheet identity.

Use the [benchmark setup](../benchmark/README.md#setup), including the pinned Papyrus Fill package. From the repository root, give the script a new work directory. The first command checks the fixed methods and manifest. The second verifies the mask and location hashes using public meshes alone. The third fetches CT one case at a time, discarding temporary blocks after each case. The two figure commands retrieve the selected crops again.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
sha256sum -c benchmark/eight.sha256
python benchmark/eight.py work/eight --prepare-only
python benchmark/eight.py work/eight --save --out work/eight/table.csv
python benchmark/eight_figure.py work/eight --scores work/eight/table.csv --out work/eight/fourth.jpg
python benchmark/eight_figure.py work/eight --scores work/eight/table.csv --hard --out work/eight/hard.jpg
```

The tables include SHA-256 hashes of each local CT crop, measured in raw uint8 ZYX order. We reused matching cached public blocks and prefetched missing blocks before solving. Where the source has sparse chunks, the [reader](../benchmark/scroll_cache.py) verifies the S3 missing-key response and fills according to the Zarr metadata. Sparse padding can contribute to low signal. The meshes, CT and derived materials follow [the data credits and licenses](../ATTRIBUTION.md).
