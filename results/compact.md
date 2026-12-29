# Can several depth corrections stay local?

**If two marks pull in opposite directions, inspect the surface between them.** A correction that fixes a pin can push a neighboring area onto a different layer. [Make a second review](../REVIEW.md#compare-shorter-reach-for-several-marks) to see how a shorter reach changes that area. Keep the standard panel for a broad bend.

## One failure on PHerc1667

On w030 window 03, **236 of 6,400** proposal normals never reach the hidden surface within ±16 voxels. Only 66 fall outside ±24. A wider range would admit a second mark at −17.5. On the same five requests this hypothetical change cut missing matches from 699 to 337 but increased newly introduced errors from 419 to 864. We kept the original range. [Geometry diagnostic](compact_range.log)

With the usual range, the five simulated answers were +4, unavailable, −3, −16 and −2. Both methods pin all four answers exactly. The shorter reach reduces errors but leaves a larger connected error region. Both still fail.

| Window 03 | Corrected | Introduced | Remaining | Missing within remaining | Largest connected error |
|---|---:|---:|---:|---:|---:|
| Standard | 286 | 419 | 1,275 | 699 | 511 |
| Short | 210 | 117 | 1,049 | 547 | 628 |

## What happens on other holes?

We tested the same five sites on each starting mesh. Two requests use the first two. We exclude all five from every score. The methods keep every target. Corrected and introduced counts compare with the unedited surface. A failure means more than 10% missing or at least half a winding spacing away. [All 979 rows](compact.csv) include coverage counts, largest connected errors, overflows, depths and scores.

| Set and requests | Introduced, standard → short | Corrected | Remaining | Failures | Mean score |
|---|---:|---:|---:|---:|---:|
| PHerc1447 and 1667, 12 holes, 5 | 960 → 214 | 1,329 → 1,085 | 2,344 → 1,842 | 1 → 1 | 92.05 → 91.57 |
| Same 12, 2 | 313 → 34 | 741 → 360 | 2,285 → 2,387 | 2 → 2 | 90.89 → 90.15 |
| PHerc0139, 12 holes, 5 | 172 → 11 | 2,510 → 1,717 | 569 → 1,201 | 0 → 0 | 95.65 → 94.34 |
| Same 12, 2 | 348 → 1 | 2,113 → 758 | 1,142 → 2,150 | 0 → 1 | 93.71 → 92.06 |
| Earlier 87, 5 | 312 → 229 | 1,421 → 1,294 | 1,419 → 1,463 | 3 → 3 | 97.10 → 97.01 |
| Earlier 87, 2 | 201 → 88 | 977 → 791 | 1,752 → 1,825 | 3 → 3 | 95.55 → 95.61 |

There were no recoveries against standard. The only newly failed case was PHerc0139 w058 fresh 00 with two requests. Both marks pointed the same way. The ordinary response left 388 large errors and the short response left 855. In the [w057 browser exercise](compact_browser.log) with two relocated sites, short reach added zero errors but left 947, compared with [598 for standard](visible.md). **Do not switch automatically.**

On the first 12 holes with five requests and simulated ±1 voxel noise, introduced errors fell from 1,005 to 215 and remaining errors from 2,376 to 1,839. The other two panels again had higher remaining errors with short reach. When answers exceed two voxels in both directions, the ledger also includes the existing opposed option. For five unperturbed requests on the four such holes in the first set it left 2,358 errors versus 1,806 with short reach. On the 12 such holes among the earlier 87, opposed left 457 versus 726 with short reach.

## Reproduce

These are retrospective experiments on simulated holes. We tried Gaussian widths of 8, 12, 20 and 32 grid cells on the first 12, then compared 8 and 20 on the other panels. The short panel uses 8 everywhere. It multiplies each covariance column by a Gaussian centered at its site and rebuilds the matrix at the pins before solving. Zero in the sigma column denotes standard. No fit sees the reference. Half-voxel replies use reference intersections after site selection. Jitter uses the first eight hex digits of SHA-256 of the case name as the random seed and clips to ±16.

The [first 12](visible.md) use half-step and skip low-signal requests. The [PHerc0139 transfer cases](transfer.md) use half-step and allow simulated answers even in the dark. The [earlier 87](../benchmark/REVIEW.md) use Adaptive and the same geometry-only answer rule. A missing answer consumes a request. No human speed or accuracy is estimated.

Run from a checkout with the project requirements. The first two commands use bundled data. For the full replay first [rebuild the transfer inputs](transfer.md#rebuild-the-full-experiment). The last command additionally uses Playwright, Chromium and the optional VC converter.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.compact_range
python -m benchmark.compact_replay
python -m benchmark.compact_replay --transfer work/fresh work/estimates
python -m benchmark.compact_check --out work/check --chromium /path/to/chromium --tool /path/to/vc_tifxyz2obj
```

[Source data, credits and reuse terms](../ATTRIBUTION.md)
