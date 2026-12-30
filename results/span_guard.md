# Keep the depth without creasing the mesh

[Try the command](../EXTEND.md#if-a-depth-edit-creates-sharp-bends) · [Paired results](span_guard.csv) · [New site comparisons](span_guard_sites.csv) · [Original study](span_wide.md)

**One depth reading created six sharp bends.** On the PHerc1667 horizontal span that failed the previous confirmation check, neighboring CT profiles ended at different depths. Several had just under 17 nonzero samples out of 33. The ordinary spread moved some vertices by eight voxels and left others beside them fixed.

The optional `--bend-guard` checks the copy before saving it. It compares **locations** of sharp or degenerate quads with the unedited span, on both triangulations at level-zero float32 precision. If a new one appears, it retries with a six-cell Gaussian radius (standard deviation). The probe still needs the original CT evidence. Spread can reach neighbors with at least nine nonzero samples and range above 20% of the scan window’s 5th–95th percentile interval. Flat or all-zero profiles stay fixed. The retry must keep the signed mark and introduce no new flagged quad. Otherwise the ordinary edit and warning remain.

## One development failure

The selected normal crossed the hidden surface at +8.12 level-two voxels. All edits below used +8 on the same vertex. Each copy contains the entire square. The score omits all three candidate sites.

| Copy | Bad / 25,597 | Missing | Sharp quads | Fixed / added vs unmarked | Moved ≥1 voxel |
|---|---:|---:|---:|---:|---:|
| Unmarked | 11,409 | 6,007 | 5 | — | 0 |
| Wide, checked | 11,476 | 6,142 | 11 | 55 / 122 | 625 |
| Partial profiles alone | 11,439 | 6,095 | 5 | 155 / 185 | 1,077 |
| Local radius alone | 11,383 | 6,023 | 7 | 31 / 5 | 33 |
| Local with partial profiles | **11,282** | **6,007** | **5** | **132 / 5** | 215 |

Relative to Checked the retry recovered 212 queries and lost 18. It moved fewer points by at least one voxel, but corrected more. Of those 215 moves, **187 relied on partial profiles**. Review them in CT. The largest error group remained 3,505 and the fit still failed. Partial profiles alone removed the six new bends but added 30 net errors relative to leaving the surface untouched. On this example the original center probe did better still (11,065 bad). A different probe asks for a different depth.

Volume Cartographer read back all 32,000 vertices at float32 precision and 63,282 triangles. All coordinates outside the square and the input mask matched the unedited copy.

## Paired replay on 19 previous fits

These are **development results**. We selected the rule after inspecting the example above. Real registered meshes have simulated 160 × 160 gaps between two approved strips. All fits use the same CT inputs as the [wide study](span_wide.md#same-input-same-score). We first fix the sites and run the candidate edits without the hidden sheet. The simulator then uses the hidden intersection to select a signed reading for scoring. The center, weak-agreement and nearby visible probes are all omitted from every score. Refusals retain the unedited fit. Every original Checked result matched the frozen table.

| Offset | Used / skipped | Net fixes, Checked → guard | Recovered / lost vs Checked | Guard fixed / added vs unmarked |
|---|---:|---:|---:|---:|
| 0 | 12 / 7 | 2,733 → 2,927 | 212 / 18 | 3,046 / 119 |
| −1 | 13 / 6 | 2,980 → 3,074 | 97 / 3 | 3,225 / 151 |
| +1 | 13 / 6 | 2,656 → 2,865 | 228 / 19 | 2,970 / 105 |
| −8 | 11 / 8 | 328 → 328 | 0 / 0 | 742 / 414 |
| +8 | 10 / 9 | −169 → 129 | 320 / 22 | 687 / 558 |

At offset zero, pooled forward coverage rose from 86.96% to 86.99%. Worst bad fraction remained 84.93% and the largest connected group stayed at 20,898. A query is bad if it is missing or off by at least half a winding. A fit fails if more than 10% of queries are bad. Both methods rescued 2/11 unmarked failures and lost 0/8 passes. The guard alone rescued 0/9 remaining failures and lost 0/10 passes.

Across all 912 nonzero integer requests through ±24, 545 were allowed. Fourteen created at least one new sharp quad, all on the **same PHerc1667 window**. The retry avoided all 123 new flags counted across those 14 edits. The vertical −19 trial illustrates why counts alone can mislead. The ordinary edit reduced the total from 17 to 16 while creating one new flag. The retry kept the original 17. It still added 150 errors compared with leaving the fit alone. The sweep reuses depths from the offset trials. Do not add the two sets together.

## New position after fixing the rule

Seed 2026123016 reserved a further PHerc1667 target disjoint from the previous chart windows. The surrounding band and CT can overlap. PHerc1447 had no qualifying window left. The [generator](../benchmark/context_other.py) and [window checksum](../benchmark/span_guard.py) identify the draw. Both orientations passed unmarked. No new sharp quad arose in 50 allowed nonzero readings out of 96. **No retry fired here**, so this draw cannot establish that the fix transfers.

| Probe and depth limit | Used / skipped at 0 | Net at 0 | −1 | +1 | −8 | +8 |
|---|---:|---:|---:|---:|---:|---:|
| Center ±16 | 2 / 0 | 0 | 0 | 0 | −71 | −105 |
| Weak agreement ±16 | 1 / 1 | 37 | 44 | 31 | 38 | −88 |
| Nearby visible ±16 | 1 / 1 | 37 | 44 | 31 | 38 | −88 |
| Checked ±24, with or without guard | 1 / 1 | 37 | 44 | 31 | 38 | −88 |

The same requests were used or skipped throughout each row. The horizontal visible probe had no crossing in range. The vertical one fixed 37 and introduced zero at the simulated depth. At −8 it fixed 79 and introduced 41. At +8 it introduced 88 without fixing any. A smooth edit can still land on the wrong layer. At zero offset, coverage was 99.66%, worst bad fraction 2.78%, largest group 338, rescues 0/0 and losses 0/2. Both absolute ±20 requests were blocked in both orientations.

## Reproduce

From the checkout with the benchmark dependencies installed, use a writable public CT cache with several GB free.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for group in old new sites; do
  python -m benchmark.span_guard --mesh work/mesh --cache work/ct --group "$group"
done
```

The main table contains seven paired requests per fit plus one sweep row for each depth that produced a new flag. The repeated allowed, risky and retry totals describe the whole fit. The sites table reruns the seven original methods at the new window. New fits took 22.9 and 16.8 CPU seconds excluding CT reads. Across 20 fits with accepted readings, the median of per-fit median guard times was 15 ms per edit. These are machine timings.

[Published PHerc0139 comparisons](context.md#matched-tasks-on-pherc0139) use unmarked input. No same-site GrowPatch or SurfNet scores with these marks are available. [Data credit and license](../ATTRIBUTION.md#scattered-patches-and-two-strip-spans).
