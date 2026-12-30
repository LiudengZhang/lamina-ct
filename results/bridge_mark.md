# One depth check on a fitted bridge

**On twelve further windows one simulated mark recovered one of eight failures and lost none of four passes.** The mark had a usable simulated answer in just six windows. A wrong depth can create hundreds of errors. Check the CT in both planes and keep the original mesh.

[Try two copies offline](../EXTEND.md#check-one-depth-on-a-fitted-bridge) · [CT at window 21](mark21.png) · [CT at window 23](mark23.png) · [All trials](bridge_mark.csv) · [Locations](../benchmark/bridge_mark.json)

![Same location before and after a single simulated depth. Maroon marks large errors or misses. Teal shows corrections and orange marks newly bad vertices.](bridge_mark.png)

**PHerc1667 window 21.** At crop row 31, column 88, a simulated −11 voxel correction reduced large errors or misses from 817 to 627 and the largest connected error from 815 to 285. The result still contains a substantial error. With a one-voxel offset either way it had 612 or 639 errors, close to the 640 that would fail.

**PHerc1667 window 23.** At row 49, column 88, the +11 correction fixed 172 vertices and caused 144 new errors. The largest cluster grew from 517 to 518. A net improvement of 28 hides a sizeable new defect.

## Which point to check

We started with the [transverse fit](cross_bridge.md) on simulated 80 × 80 blanks on real CT. We used all 40 previous windows for development. We tried extra CT samples between mesh vertices there. In a preliminary normal-projection check those automatic phase updates increased the error count, so we did not deploy them.

We fixed the locations and review rule locally before evaluating corrections on windows 20–25 of each chart. We used seeds 2026123004–06 with the prior exclusions and width 128. Both scans were already familiar. The 12 new fits used 40 approved columns and eight opposite columns. No hidden XYZ entered the fit or point selection. There are no published matched GrowPatch or SurfNet scores with these inputs. The separate [one-sided](edges.md) and [closed-hole](match.md) comparisons use the published reference rows.

1. Measure residual phase drift across each travel line on the reopened tifxyz. Compare the center with column 40 of the line with the greatest smoothed absolute drift.
2. Search within 12 grid cells of that second point for the closest profile with at least 17 nonzero values in the central 33 samples and a range above 20% of the local 5th–95th percentile span. Use row-major order for ties. Within two voxels of the requested depth, at least one sample must exceed the 5th percentile plus 15% of that span. Contrast cannot identify a winding.
3. Apply a Gaussian displacement along the local normals. Taper within 14 cells of either strip and fade toward unsupported profiles. Never move a profile failing the contrast test. Compare fixed width 9 with the shipped width of 4 to 9 grid cells, increasing linearly with drift up to 16 voxels. Both versions apply the full requested depth at the point. Neither drops any output vertex.

Only after selection do we simulate a mark from the nearest intersection with the hidden surface along the proposed normal within ±16 voxels. Round to the nearest integer before adding any perturbation. Check only the supplied depth for CT support. No answer, weak signal or a depth outside the range keeps the original proposal. The simulation assumes a reviewer could identify that intersection. Neither visibility to a human nor time savings have been measured.

## Same scoring region for every method

Remove the union of all requested points from every score, even for skipped windows. The 40 earlier windows have 255,919 scored vertices and the 12 further windows have 76,776. Use the same forward normal test and omit the extra strip from scoring triangles as in [the bridge comparison](edge_span.md). A missing intersection or an error of at least half the winding spacing counts against the repair. More than 10% fails. Coverage measures finite matches. Each copy retains all 6,400 target vertices. This is a local geometry check.

| Windows | Method | Used | Failed | Recovered / lost | Large or missing | Fixed / added | Coverage |
|---|---|---:|---:|---|---:|---|---:|
| Earlier | Unedited | 0 | 11 | — | 22,365 | — | 95.71% |
| | Center | 37 | 11 | 0/11 · 0/29 | 21,163 | 1,463 / 261 | 95.88% |
| | Drift or nearby, fixed | 32 | 10 | 1/11 · 0/29 | 20,685 | 1,830 / 150 | 95.75% |
| | Nearby, bounded | 32 | 10 | 1/11 · 0/29 | 20,798 | 1,677 / 110 | 95.75% |
| Further | Unedited | 0 | 8 | — | 18,121 | — | 85.82% |
| | Center | 7 | 8 | 0/8 · 0/4 | 17,865 | 483 / 227 | 85.87% |
| | Drift or nearby, fixed | 6 | 7 | 1/8 · 0/4 | 17,662 | 709 / 250 | 86.09% |
| | Nearby, bounded | 6 | 7 | 1/8 · 0/4 | 17,894 | 471 / 244 | 86.08% |

The nearby search gave **no additional usable answers** over the raw drift site. The two fixed-width variants produced identical error counts. With bounded reach, three further windows improved and nine tied. Five had no in-range intersection and one had no eligible site. One accepted answer was zero. The earlier PHerc1667 window 16 and the further window 25 lacked a suitable nearby profile. Both stayed under review. The worst window and largest connected error remained 60.99% and 3,174 earlier, 67.01% and 4,063 further. Moving the three new outermost no-hit probes four rows inward in a follow-up yielded one answer on an already passing window. Both failing windows still lacked an intersection.

## What happens with a misplaced mark

These are repeated trials on the same windows. Only the mark moves. Skips stay in the denominator. Rows show the bounded rule against the unedited fit.

| Windows | Offset | Used / skipped | Fixed / added | Net reduction | Recovered / lost | Coverage |
|---|---:|---:|---:|---:|---|---:|
| Earlier | −1 | 32 / 8 | 1,683 / 93 | 1,590 | 1/11 · 0/29 | 95.75% |
| | +1 | 32 / 8 | 1,679 / 134 | 1,545 | 1/11 · 0/29 | 95.75% |
| | −8 | 27 / 13 | 604 / 1,616 | −1,012 | 0/11 · 0/29 | 95.66% |
| | +8 | 29 / 11 | 957 / 2,958 | −2,001 | 0/11 · 0/29 | 95.64% |
| Further | −1 | 6 / 6 | 489 / 237 | 252 | 1/8 · 0/4 | 86.09% |
| | +1 | 6 / 6 | 465 / 256 | 209 | 1/8 · 0/4 | 86.05% |
| | −8 | 3 / 9 | 3 / 191 | −188 | 0/8 · 0/4 | 85.82% |
| | +8 | 5 / 7 | 78 / 218 | −140 | 0/8 · 0/4 | 85.91% |

With identical points and skips, shortening reach reduced new errors at ±8 from 6,562 to 4,574 earlier and **861 to 409** further. With accurate answers it also gave up 238 corrections on the further windows. The fixed width and center both removed more errors overall with accurate answers. The bounded rule remains optional and neither ±8 direction improved on leaving the bridge alone.

## Reproduce

After [setup](../benchmark/README.md#setup), run the offline replay and regenerate the maps. The archive stores selected profiles, support masks, drift and sites for all 52 windows plus new geometry. Replay uses the existing bridge archives for earlier fits. The CSV contains four methods × five offsets × 52 windows. Row and column are relative to the 80-cell target. A site of −1 means no selection.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p work
python -m benchmark.bridge_mark
python -m benchmark.bridge_mark_maps --out work/marks.png
```

To rebuild from the public data, use a new output file and allow several GiB for cached blocks. The build reuses the previous fits, reruns the 12 new ones and samples all 52 from CT.

```sh
python -m benchmark.bridge_mark --build work/mesh work/ct --bundle work/marks.npz --csv work/marks.csv
```

The new initial fits averaged 2.38 CPU seconds before transverse refinement and excluding CT reads. Selection averaged 21 ms after sampling and the six accepted edits averaged 8 ms for displacement. These timings exclude I/O, display, human inspection and export. [CLI checks](mark_cli.log) verified all twelve reopened fits and eleven test copies, including arbitrary supported depths for smoke tests where no simulated answer existed. The remaining window declined a view. [VC readback](mark_native.log) verified all 23 meshes. [Data and license](../ATTRIBUTION.md#far-edge-constraints).
