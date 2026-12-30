# When a sheet leaves the depth window

[Rebuild the two CT views](../EXTEND.md#when-the-sheet-leaves-the-depth-view) · [All 931 trials](span_wide.csv) · [Draw checksums](../benchmark/span_wide.json) · [Earlier depth checks](span_mark.md)

**One more development failure passed. No additional failures passed at the three later locations.** The optional `--wide` command shows ±32 voxels and accepts a signed reading up to ±24 with supporting CT evidence. It leaves the original mesh alone. Do not use a bright line by itself to identify the winding.

## The development rescue

In the PHerc1667 horizontal example from the previous study, the reference crossed the chosen normal at −20.57 level-two voxels. The standard view ended at −16. We simulated **−21** after fixing the site. These results include the taper near dark traces and the float32 round trip.

| Copy | Bad / 25,598 | Missing | Largest group | Fixed / added |
|---|---:|---:|---:|---:|
| Unmarked or standard | 3,736 | 2,591 | 3,279 | 0 / 0 |
| Wide, straight spread | 2,731 | 1,128 | 1,608 | 1,228 / 223 |
| Wide, checked slope | **2,452** | 1,139 | 1,705 | 1,378 / 94 |

Following the tilted band reduced the error count but left a larger connected group than the straight spread. Both −22 and −20 also passed. A reading of +20 at the same point added 39 errors. The wide correction moved 9,433 coordinates, 5,140 by at least one selected-level voxel. Volume Cartographer read back 32,000 vertices exactly at float32 precision and 63,282 triangles. On PHerc1447 the +17 answer from the previous diagnosis had insufficient signal within one voxel and did not change the fit.

## Same input, same score

Every task masks a 160 × 160 square on real registered geometry and supplies two facing 20 × 160 strips. These are simulated gaps. The fit uses approved coordinates and CT. The center, lowest-agreement site and nearest visible site are fixed from the original view. All methods omit their union from the score, including unanswered requests. This leaves 25,597 or 25,598 queries. All 25,600 coordinates remain in every proposal.

Only then does the simulator intersect the fitted normal with the hidden triangles. Each method uses its own depth limit. It rounds to the nearest voxel and independently adds 0, −1, +1, −8 or +8. Two further trials request −20 and +20 regardless of the reference. Those are stress tests, not estimates of human error. A refused or unavailable edit retains the original proposal in the denominator. The [forward metric](context.md#matched-tasks-on-pherc0139) counts missing queries and normal errors of at least half a winding. More than 10% bad fails a task.

* **Standard** uses the existing guarded spread at the visible site. **Center** and **Raw** use the same spread at their respective sites. All three have a ±16 limit.
* Beyond ±16, **Straight** and **Tilted** require a lit sample within one voxel, room on both sides of the probe and a majority of negative template agreement in a Gaussian neighborhood. **Open** omits the last two requirements. Straight uses standard deviations of 10 cells across the gap direction and 30 along it. Tilted estimates the slope of negative agreement by weighted least squares through the probe.
* **Checked**, the wide CLI, takes the same marks as Tilted. For each proposed displacement it compares a 17-sample CT profile with the mean profile of the approved strips. It weights by displacement magnitude. At least 60% of that weight must improve and the mean must beat both zero and the reflected displacement. Otherwise a six-cell round spread keeps the same mark local. A later synthetic isolated-spike test added a local contrast check before allowing broad spread. Replaying the affected cases gave the same real-data counts.

## Results at the simulated reference depth

The 13 development fits include the [previous four transfer failures](span_mark.md#two-further-locations-four-fits). A second draw added two sites and four fits. We saw their stress failures before developing Checked. A third draw reserved one more PHerc1667 site with two fits for confirmation. PHerc1447 had no eligible 160-square left under the exclusions. The [draw](../benchmark/context_other.py) excludes previous windows from the target. The surrounding bands and scan data may overlap. Orientations at one site are correlated.

Used counts accepted answers including zero. Rescued and lost compare to the unmarked fit, with zero opportunities shown explicitly. Coverage counts matched queries. Worst is the largest task error rate. Group is the largest four-connected set of bad queries.

| Draw | Method | Used | Rescued | Lost | Fixed / added | Coverage | Worst | Group |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| development | standard | 5 / 13 | 1/7 | 0/6 | 1050 / 19 | 86.32% | 84.93% | 20898 |
| development | checked | 6 / 13 | 2/7 | 0/6 | 2428 / 113 | 86.76% | 84.93% | 20898 |
| development | center | 11 / 13 | 0/7 | 0/6 | 53 / 12 | 86.28% | 84.93% | 20898 |
| development | raw | 5 / 13 | 1/7 | 0/6 | 1050 / 19 | 86.32% | 84.93% | 20898 |
| later | standard | 4 / 4 | 0/2 | 0/2 | 251 / 0 | 96.28% | 17.1% | 2538 |
| later | checked | 4 / 4 | 0/2 | 0/2 | 251 / 0 | 96.28% | 17.1% | 2538 |
| later | center | 4 / 4 | 0/2 | 0/2 | 223 / 34 | 96.31% | 17.27% | 2538 |
| later | raw | 4 / 4 | 0/2 | 0/2 | 251 / 0 | 96.28% | 17.1% | 2538 |
| confirm | standard | 2 / 2 | 0/2 | 0/0 | 290 / 123 | 69.63% | 62.04% | 15049 |
| confirm | checked | 2 / 2 | 0/2 | 0/0 | 290 / 123 | 69.63% | 62.04% | 15049 |
| confirm | center | 2 / 2 | 0/2 | 0/0 | 583 / 0 | 69.73% | 62.02% | 15046 |
| confirm | raw | 1 / 2 | 0/2 | 0/0 | 235 / 1 | 69.9% | 62.04% | 15049 |

On development tasks Checked skipped three absent crossings, two dark answers, one unavailable site and one blocked answer. Relative to Standard it fixed 1,378 additional queries and introduced 94. The 65 Standard geometry rows on the original tasks match the earlier guarded replay. The status column groups dark shifted answers with other dark answers.

On confirmation, the center did better. The horizontal visible-site correction raised the bad count by 67 and sharp or degenerate quads from 5 to 11. The vertical correction lowered the bad count by 234. Both still failed. The CLI now prints a warning for sharp quads in the proposed region.

## Perturbation cost

Each cell shows **accepted requests / net reduction in bad queries** for Checked. Negative means more errors. Neither eight-voxel perturbation rescued a failure in any group. The detailed table retains every skipped answer and each count of fixed and newly bad queries.

| Draw | −1 | +1 | −8 | +8 | Absolute −20 | Absolute +20 |
|---|---:|---:|---:|---:|---:|---:|
| development | 7 / +2474 | 7 / +2259 | 6 / +29 | 5 / -68 | 1 / +1216 | 1 / -39 |
| later | 4 / +264 | 4 / +228 | 3 / +251 | 3 / -257 | 1 / -302 | 1 / -147 |
| confirm | 2 / +242 | 2 / +169 | 2 / +48 | 2 / +156 | 1 / -150 | 1 / +328 |

On the second draw both absolute stress readings turned the **same** successful PHerc1447 fit into a failure with Tilted. Checked kept both readings and cut the newly bad counts from 1,664 to 302 and 2,474 to 147. Neither crossed the threshold after that change. There is a cost. On the final PHerc1667 vertical fit a forced +20 happened to help. Checked reduced the benefit from 1,109 to 328 net fixes. The other orientation declined both distant edits.

## Reproduce and compare

Install the benchmark dependencies and use a writable cache with several GB free. The [walkthrough](../EXTEND.md#when-the-sheet-leaves-the-depth-view) rebuilds just the worked example. To check the full [CSV](span_wide.csv), run each group with the same cache.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for group in development later confirm; do
  python -m benchmark.span_wide --mesh work/mesh --cache work/ct --group "$group"
done
```

The six new CPU fits took 12.8–25.0 seconds each, excluding CT reads. Wide profile sampling and site selection took a median 0.72, 0.76 and 0.74 CPU seconds in the three groups, excluding reads and rendering. Earlier fits were reused and identical fields were scored once. These are machine times. No operator timing or official prize score was measured.

The [unmarked comparison with published GrowPatch, SurfNet and sequential results](context.md#matched-tasks-on-pherc0139) uses equal inputs on PHerc0139. On its three two-strip tasks the default fit rescued 0/0, 3/3 and 0/0 failures, losing 0/3, 0/0 and 0/3 passes respectively. Those published rows have no extra depth input. They cannot measure a win for a marked copy or a different location. [Data attribution](../ATTRIBUTION.md#scattered-patches-and-two-strip-spans).
