# How far should one depth correction travel?

[Try the two CT views](../EXTEND.md#check-one-depth-on-a-large-span) · [390 paired rows](span_mark.csv) · [Draw and offsets](../benchmark/span_mark.json) · [Source terms](../ATTRIBUTION.md#scattered-patches-and-two-strip-spans)

A local correction helped when a fitted sheet ran through a dim band and returned to the intended layer nearby. It did little when the whole proposal was displaced. **Keep the original gap if you cannot follow the layer.** The optional command writes a separate copy. The default span fit is unchanged.

## One development case

On PHerc1447 w062 in the earlier stiffness study, the two-strip fit went off course. After site selection, a simulated reading of **+11 voxels** at the suggested point gave the following results. We excluded the central and suggested points from every score.

| Copy | Bad or missing / 25,598 | Missing | Largest connected group | Fixed / newly bad |
|---|---:|---:|---:|---:|
| Original Span | 3,118 | 1,221 | 1,889 | — |
| Center, simulated −5 | 3,089 | 1,218 | 1,892 | 32 / 3 |
| Suggested point, round spread | 2,594 | 1,189 | 1,296 | 557 / 33 |
| Same point, guarded spread | **2,383** | 1,101 | 1,135 | 754 / 19 |

The last copy passed the 10% cutoff at +10, +11 and +12. It still contains a contiguous error covering 1,135 cells. A human may read another depth. The correction changed 7,425 stored coordinates, including 2,709 by at least one voxel. Volume Cartographer's native converter read back all 32,000 vertices exactly at float32 precision and produced 63,282 triangles. This verifies file compatibility. Layer identity still needs review.

On the later PHerc1667 development crop identified by `__sparse_between`, widening the correction whenever CT got brighter added 134 errors at +4. Keeping that small correction local added none. This observation informed the guard. We had already run the two new locations with the brightness-only rule. Treat the guard as a follow-up comparison.

## Trial design

These are simulated gaps on registered CT surfaces. Each fit uses just two opposing strips, the blank mask and the scan. The review uses that fit reopened at float32 precision. It does not use the hidden surface to select a site or choose how far to spread the answer.

* **Center** asks in the middle of the target. **Raw** looks for low agreement with the mean intensity profile of the approved strips over ±8 voxels, smoothed with an eight-cell Gaussian. Proximity to the strips reduces priority.
* **Near** seeks the closest candidate within 12 cells, at least 14 cells from the strips, with 17 of 33 samples nonzero and range above 20% of the scan sample's 5th to 95th percentile range. These three methods use a round Gaussian with a 12-cell standard deviation. Raw and Near gave the same aggregate exact-answer results here.
* At the Near site, **Along** uses 8 cells across and 24 along the span. **Gain** uses Along if a 9 × 9 neighborhood brightens by at least 20% of the percentile range, averaged over five depths. Otherwise it uses a 6-cell round spread. **Guarded** also requires a move of at least eight voxels and a starting neighborhood at or below the intensity floor. This is the CLI rule. Every field tapers near the strips and dark traces, and ends at four standard deviations.

Only after freezing all sites do we intersect the fitted normal with hidden triangles within ±16 voxels and round the nearest crossing. We test offsets of 0, −1, +1, −8 and +8 independently. The requested depth must have a sample within two voxels above the floor (5th percentile plus 15% of the range). A missing site, unavailable crossing or rejected answer leaves the entire baseline in the denominator. A missing crossing is known only in simulation. The CLI cannot detect that failure for you.

The [forward test](context.md#matched-tasks-on-pherc0139) counts a miss or absolute normal error of at least half the winding spacing. More than 10% bad fails a task. Every proposal retains all 25,600 target coordinates. Scoring removes the union of requested sites even when unused, leaving 25,598 per task. **Used** includes accepted zero-depth answers. **Net** is fixed minus newly bad. Coverage counts matched queries. Worst is the largest task error fraction. Group is the largest four-connected error count. Each row compares with the same unmarked fit. Trials at different offsets are correlated.

## Nine development locations

Three [matched PHerc0139 two-strip tasks](context.md) and six previously examined PHerc1447 and PHerc1667 windows. Guarded used four exact answers. Two crossings were missing, two answers were dark and one site lacked suitable nearby contrast. Bad queries fell from 30,664 to 29,809. Coverage rose from 89.63% to 89.69%. The worst masked PHerc1667 span remained unchanged. A +8 mistake made the group worse overall.

| Method and offset | Used | Rescued | Lost | Fixed / added | Net | Coverage | Worst | Group |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| center +0 | 8/9 | 0/3 | 0/6 | 55 / 9 | +46 | 89.63% | 84.93% | 20411 |
| raw +0 | 4/9 | 0/3 | 0/6 | 768 / 202 | +566 | 89.65% | 84.93% | 20411 |
| near +0 | 4/9 | 0/3 | 0/6 | 768 / 202 | +566 | 89.65% | 84.93% | 20411 |
| along +0 | 4/9 | 1/3 | 0/6 | 1035 / 382 | +653 | 89.68% | 84.93% | 20411 |
| gain +0 | 4/9 | 1/3 | 0/6 | 874 / 153 | +721 | 89.69% | 84.93% | 20411 |
| guarded +0 | 4/9 | 1/3 | 0/6 | 874 / 19 | +855 | 89.69% | 84.93% | 20411 |
| guarded -1 | 4/9 | 1/3 | 0/6 | 863 / 17 | +846 | 89.68% | 84.93% | 20411 |
| guarded +1 | 5/9 | 1/3 | 0/6 | 887 / 28 | +859 | 89.69% | 84.93% | 20411 |
| guarded -8 | 4/9 | 0/3 | 0/6 | 394 / 343 | +51 | 89.63% | 84.93% | 20411 |
| guarded +8 | 4/9 | 0/3 | 0/6 | 8 / 256 | -248 | 89.63% | 84.93% | 20411 |

On these same nine tasks at −8 and +8 combined, Near added 1,846 bad queries, Gain added 1,558 and Guarded added 599. The guard also fixed fewer than Gain (402 vs 670). Neither offset rescued a failure with Guarded.

## Two further locations, four fits

Seed 2026123013 selected one 200-square window each on PHerc1447 and PHerc1667. The targets exclude the previous study windows enumerated in the [draw](../benchmark/context_other.py). Surrounding bands and CT may overlap. Both left/right and top/bottom strips were tried at **each** site. These are the same scans as development. All four unmarked fits failed, leaving zero passing controls. Only PHerc1667 with top/bottom strips had an in-range crossing at the suggested site. At +7, Guarded cut errors there from 5,310 to 5,134. Center had a larger overall net improvement across the four fits. No method rescued a task at offset zero.

| Method and offset | Used | Rescued | Lost | Fixed / added | Net | Coverage | Worst | Group |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| center +0 | 3/4 | 0/4 | 0/0 | 386 / 36 | +350 | 78.76% | 82.90% | 20898 |
| raw +0 | 1/4 | 0/4 | 0/0 | 324 / 6 | +318 | 78.76% | 82.90% | 20898 |
| near +0 | 1/4 | 0/4 | 0/0 | 324 / 6 | +318 | 78.76% | 82.90% | 20898 |
| along +0 | 1/4 | 0/4 | 0/0 | 252 / 79 | +173 | 78.75% | 82.90% | 20898 |
| gain +0 | 1/4 | 0/4 | 0/0 | 252 / 79 | +173 | 78.75% | 82.90% | 20898 |
| guarded +0 | 1/4 | 0/4 | 0/0 | 176 / 0 | +176 | 78.75% | 82.90% | 20898 |
| guarded -1 | 1/4 | 0/4 | 0/0 | 166 / 0 | +166 | 78.75% | 82.90% | 20898 |
| guarded +1 | 1/4 | 0/4 | 0/0 | 184 / 0 | +184 | 78.75% | 82.90% | 20898 |
| guarded -8 | 1/4 | 0/4 | 0/0 | 0 / 22 | -22 | 78.75% | 82.90% | 20898 |
| guarded +8 | 1/4 | 0/4 | 0/0 | 204 / 24 | +180 | 78.74% | 82.90% | 20898 |

After scoring, we extended only the diagnostic search to ±64 voxels. The PHerc1447 horizontal ray still missed. The vertical crossing at +17.40 had a local peak of 53.92 against a floor of 53.84. The PHerc1667 horizontal crossing at −20.57 had a stronger peak of 109.43 against 46.96. Neither contributed a correction. Use `--diagnose` to repeat this check.

## Scope and cost

The [unmarked matched comparison](context.md#matched-tasks-on-pherc0139) used published GrowPatch, SurfNet and GrowPatch → SurfNet rows from [54435f4](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). On the three two-strip tasks the CPU fit rescued 0/0, 3/3 and 0/0 failures respectively, losing 0/3, 0/0 and 0/3 passes. Those scores use the entire square. No equivalent competitor rows exist here for the additional input or the new positions. The [12 small enclosed holes](match.md) are a separate comparison.

Median CPU time to compute normals, sample profiles and select a site was 0.41 s in development and 0.38 s on the four further fits. New fits took 13.0–23.7 CPU seconds each. These exclude CT reads, hashing, downloads, rendering and operator time. No human timing, official scoring or adoption is implied.

## Reproduce

Install the [project](../README.md) and benchmark dependencies. Use a new output directory. The first command rebuilds the worked example and checks 30 rows. The second checks all 390 rows. The replay reuses five archived unmarked fits and reconstructs the others from public sources. Downloads can require several GB. The word `stiff` in the case name identifies the draw. All fits here use the default penalty.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m benchmark.span_mark --mesh work/mesh --cache work/ct \
  --case pherc1447_w062__stiff_between --out work/mark
python -m benchmark.span_mark --mesh work/mesh --cache work/ct --diagnose
```

Follow the [view and apply steps](../EXTEND.md#check-one-depth-on-a-large-span) with the exported Span copy. Use `--csv` with a new path to examine any differences. The published table omits site coordinates. The replay checks the two window digests locally. The hidden reference never enters the exported input.
