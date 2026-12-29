# Can the repair command handle an irregular outline?

We copied the outline of the [893-vertex gap](../TRIAL.md) onto intact public traces, removed the coordinates inside it, and tried to recover them. The test reuses all 22 locations in the [square-gap comparison](auto.md). It asks what happens when the shape changes. These sites do not add independent evidence about new scrolls.

| Source | Locations | Thin plate | Papyrus Fill CT | Lamina with Polish |
|---|---:|---:|---:|---:|
| PHerc1447 | 5 | 96.76 | 86.90 | **96.86** |
| PHerc0814 | 5 | 93.88 | 95.86 | **98.37** |
| ATLAS-15k | 12 | 98.04 | **99.22** | 99.19 |
| All | 22 | 96.80 | 95.66 | **98.47** |
| Excluding PHerc1447 | 17 | 96.82 | 98.24 | **98.95** |

[All 66 results](irregular.csv) · [Source regions and hashes](../benchmark/region_manifest.json) · [Runner](../benchmark/irregular.py)

**Interpretation.** Polish beat Papyrus Fill in 16 of 22 locations, with a mean paired gain of 2.81 points and a median gain of 0.52. The largest gain was 18.54 on PHerc1447 region 01, where the thin plate still scored 2.00 points higher than Polish. The largest loss to Papyrus Fill was 2.21 points on PHerc0257. Much of the total gain came from one scan. Excluding PHerc1447 reduced the mean advantage to 0.71. On the 12 ATLAS patches Papyrus Fill was slightly ahead on average. Polish beat the thin plate in 18 of 22 locations.

## What was measured

Each input has 3,040 fixed coordinates and 893 hidden vertices. The 39 × 27 outline is translated in chart coordinates without resizing or rotating. With the 15-vertex collar, the crop spans zero-based rows 0–68 and columns 6–62 of each prior 70 × 70 window. All targets fall inside the earlier hidden square. The 1,158-vertex outline is too tall to fit with the same collar. This tests a single shape on 14 scan identifiers, with 19,646 targets per method. Adjacent vertices are correlated.

The repair command receives a tifxyz with missing XYZ set to −1 and a registered Zarr CT crop. It infers the component from a single seed and exports a new tifxyz. The runner rereads it and checks that fixed coordinates did not move. Papyrus Fill 0.5.0 uses CT mode. Thin plate uses the upstream routine in [build_holdouts.py](../benchmark/build_holdouts.py), which differs from the editor's rim-only overlay. No human or simulated marks enter these results.

The [geometry score](../benchmark/guided_test.py) gives full credit for normal error up to two CT voxels. Credit decreases linearly to zero at half the nominal layer spacing. Missing intersections receive zero. The score is averaged over every hidden vertex, then equally over locations. It measures agreement with an existing surface on a 0–100 scale. It does not measure time saved, ink readability or the probability that a gap should be filled.

| Diagnostic | Thin plate | Papyrus Fill CT | Lamina with Polish |
|---|---:|---:|---:|
| Mean coverage | 100% | 99.934% | 100% |
| Mean of each case's 90th percentile absolute error, µm | 21.47 | 21.67 | 16.54 |

The error percentile uses covered vertices only. **The two gaps in the trial kits have no reference and no score.** Those kits show default Adaptive proposals. This separate test enables [Polish](../POLISH.md). The two native gaps may be physically different from the intact regions used here.

## Reproduce

Use the [benchmark environment](../benchmark/README.md#setup), including the specified Papyrus Fill revision. Complete the [new-region preparation](../benchmark/NEW_REGIONS.md#reproduction) through the CT cache and Papyrus Fill run. From the repository root, obtain the PHerc0814 source using the first command below if absent. Skip that command if you already built both trial cases.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.natural --gap 893
python benchmark/irregular.py work/natural/meshes/PHerc0814_20250929040153.tifxyz ../prospective --out work/replay.csv
```

Use `--save work/predictions` to retain each predicted array in selected-level XYZ. Compare the CSV by case and method. [Licenses and attribution](../ATTRIBUTION.md)
