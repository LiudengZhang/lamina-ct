# How far should a mark travel across a smooth span?

[Try the wrong-depth example](../SPREAD.md) · [All paired edits](span_spread.csv) · [Probe comparisons](span_spread_sites.csv) · [Previous bend check](span_guard.md)

**A smooth edit can move onto the wrong winding.** In a PHerc1667 vertical span the hidden sheet crossed the selected normal at −3.60 voxels. We simulated a reading of +4 instead of −4. The surface had zero sharp quads before and after. The ordinary edit added 88 serious errors. The optional `--adaptive-spread` preserved the full +4 at the probe, moved fewer neighbors and added 29. **Both edits were wrong.** The correctly rounded −4 fixed 37 queries and added none with either method.

## When to expand

On another PHerc1667 window, neighboring CT supported a wider correction at +11. Increasing the Gaussian standard deviation from six to twelve cells moved 1,709 points by at least one voxel, up from 502. The largest connected error group shrank from 15,049 to 14,134. The fit remained far above the failure threshold.

| Development example | Reading | Fixed / added with bend protection | Fixed / added with adaptive spread |
|---|---:|---:|---:|
| PHerc1667 confirm, vertical | +11 | 235 / 1 | 1,045 / 0 |
| PHerc1667 wide, horizontal | −8 | 206 / 0 | 507 / 16 |
| PHerc1667 guard, vertical | +4, wrong by +8 | 0 / 88 | 0 / 29 |
| PHerc1447 wide, vertical | +5, wrong by +8 | 0 / 236 | 0 / 26 |
| PHerc0139 w059, horizontal | +6, wrong by +8 | 0 / 35 | 0 / 6 |

The rule uses only the approved strips, the existing fit and its CT profiles. Wide view and bend protection stay on. A mark must pass the same checks as before. If the initial edit would create a sharp quad, the original bend check takes priority. Only ordinary six-cell round spreads can change.

* Compare mean CT intensity in five samples at the requested depth and at zero over visible rays within twelve cells. A gain must reach 5% of the view’s 5th–95th percentile interval.
* At one to six voxels, narrow to three cells unless the gain passes and the requested direction is brighter than its reflection.
* At seven to twelve voxels, widening also requires improved agreement with the approved strips. Compare each 17-sample profile at the proposed rounded shift with the same ray at zero. More than half the displacement weight must improve, and mean gain must exceed 0.10 on the normalized correlation scale. For deeper marks keep the previous spread.
* Preserve the signed reading, the original visibility mask and the full target. Reject the alternative spread if either triangulation gains a sharp or degenerate quad after rounding to float32. The CLI reports how many points move by at least one selected-level voxel before rounding.

## Development replay

All 21 previous fits were available while designing the rule. We tried local intensity and profile agreement separately during development. A brighter neighborhood alone could spread a wrong answer farther. Treat these as development comparisons. The [147 original requests](span_guard.csv) matched on status, counts, coverage, connected errors, bends and displacement counts.

| Simulated offset | Used / skipped | Net fixes before → after | Recovered / lost vs previous | Fixed / added vs unmarked | Moves ≥1 voxel before → after |
|---|---:|---:|---:|---:|---:|
| 0 | 13 / 8 | 2,964 → 4,060 | 1,112 / 16 | 4,194 / 134 | 11,583 → 13,578 |
| −1 | 14 / 7 | 3,118 → 4,183 | 1,081 / 16 | 4,349 / 166 | 12,298 → 14,362 |
| +1 | 14 / 7 | 2,896 → 4,076 | 1,284 / 104 | 4,197 / 121 | 11,314 → 14,367 |
| −8 | 12 / 9 | 366 → 425 | 98 / 39 | 863 / 438 | 5,947 → 7,186 |
| +8 | 11 / 10 | 41 → 353 | 312 / 0 | 687 / 334 | 4,114 → 3,306 |

The gain at offset zero came from two PHerc1667 fits. **Fifteen more queries became bad relative to unmarked input.** At −8 the PHerc1667 confirm vertical fit lost 39 useful corrections. At +8 the improvement came entirely from limiting spread. Neither absolute stress request at ±20 changed. These are deterministic perturbations of simulated readings, with no human timing or error model.

All windows use real CT and registered geometry with simulated 160 × 160 gaps between two facing strips. Fit and site selection precede reference use. The replay computes every allowed edit before intersecting the selected normal with the hidden triangles. Every method omits the union of center, low-agreement and nearby visible probes. Refusals retain the original shape. Coverage measures matched forward queries. Every copy includes all 25,600 target coordinates.

A fit fails when over 10% of queries are missing or at least half a winding off. At offset zero both methods rescued 2/11 failures and lost 0/10 passes vs unmarked input. Adaptive spread alone rescued 0/9 and lost 0/12 against bend protection. Pooled coverage rose from 88.19% to 88.21%. Worst bad fraction remained 84.93% and largest group remained 20,898.

## One new PHerc1667 location

We fixed the rule and [window checksum](../benchmark/span_spread.py) before scoring seed 2026123017. The [draw](../benchmark/context_other.py) excludes earlier chart windows from the target. The CT and surrounding band can overlap. PHerc1447 had no remaining eligible window. The two orientations share one location on a familiar scroll.

**Vertical.** At the rounded +8 reading, the unedited proposal had 1,382 bad queries. Bend protection alone left 1,152. Adaptive spread left 977, recovering 175 more with zero losses. The price was 1,885 moves of at least one voxel instead of 481. The largest group of 698 errors remained. **Horizontal.** The selected normal had no crossing in range. We kept all 75 errors in the denominator.

| Method | Used / skipped at 0 | Net at 0 | −1 | +1 | −8 | +8 |
|---|---:|---:|---:|---:|---:|---:|
| Center ±16 | 2 / 0 | 0 | 0 | 0 | −114 | −36 |
| Weak agreement ±16 | 1 / 1 | 230 | 225 | 234 | 0 | 0 |
| Nearby visible ±16 | 1 / 1 | 230 | 225 | 234 | 0 | 0 |
| Wide with bend protection | 1 / 1 | 230 | 225 | 234 | 0 | 0 |
| Wide with adaptive spread | 1 / 1 | **405** | **405** | **405** | 0 | 0 |

At +8 offset, center used one of two readings and the other methods used neither. The shifted vertical reading was dark. At −8 the visible vertical request became zero, so the copy stayed unchanged. Both proposals already passed. At zero offset each method using the visible probe rescued 0/0 failures and lost 0/2 passes. Pooled coverage stayed at 99.71% and worst bad fraction fell from 4.50% with bend protection to 3.82% with adaptive spread.

### What if a reviewer gives a depth anyway?

After the horizontal miss we added a separate stress test of every nonzero integer from −24 through +24 on both fits. Of 96 requests, 48 were applied, 32 blocked and 16 dark. Compared with bend protection, the horizontal edits recovered 114 queries but lost 11. Across the 28 applied horizontal readings the adaptive copies still **added 1,070 errors and fixed only 20** relative to leaving the fit alone. Keep an ambiguous layer unedited. The 20 applied vertical readings recovered 806 and lost zero against bend protection. These totals count repeated edits of the same points and include depths used above. They cannot estimate operator performance.

## Reproduce

Use a source checkout with the benchmark dependencies. The CT cache needs several GB of free space. [The practice run](../SPREAD.md) rebuilds only the earlier wrong-depth example.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for group in old new sites; do
  python -m benchmark.span_spread --mesh work/mesh --cache work/ct --group "$group"
done
```

The [main table](span_spread.csv) records seven trials per fit and 96 new sweep trials. A zero radius override keeps the prior spread. Fixed and added refer to the unmarked mesh. Recovered and lost compare the two marked copies. The [sites table](span_spread_sites.csv) runs the original seven probe and spread choices at the new location.

The two new fits took 31.7 and 27.5 CPU seconds excluding CT reads. Median per-fit mean overhead on the 20 older fits with accepted requests was about 10 ms per accepted depth, after bend protection. These are machine times. The [published PHerc0139 comparisons](context.md#matched-tasks-on-pherc0139) use unmarked input. No matched GrowPatch or SurfNet scores exist here with a depth reading. [Source and data license](../ATTRIBUTION.md#scattered-patches-and-two-strip-spans).
