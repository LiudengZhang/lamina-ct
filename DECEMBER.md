# Lamina CT 2.2.2

December 2026 Progress Prizes · [Offline example](START.md) · [Installation](README.md#use-your-own-mesh) · [Reproduction instructions](benchmark/README.md)

Lamina estimates missing regions of a papyrus surface from its traced boundary and local CT profiles. A repair that crosses into a neighboring layer can mix two sheets in the flattened image. The offline editor lets an annotator inspect the proposed surface against CT sections and exclude uncertain vertices before exporting a copy of the mesh. The default fit runs on a CPU without a trained model or manual depth marks. The export step flags weak or missing CT signal, but a jump to a neighboring layer can go undetected.

## What the comparison shows

We evaluated 42 of the 80 [PHerc0139 tasks published by RectoLocalScrollSolvers](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). We withheld regions of registered surfaces on real CT and used one Lamina solver per mask layout. We ran Lamina using only CT and the supplied geometry. For the four other methods, we used published scores for identical input and target masks. Some methods also used auxiliary predictions.

**Table 1. Failed tasks by mask layout.** Each entry gives failures divided by tasks. A task failed if more than 10% of target vertices lacked a match or had an absolute error along the reference normal of at least half the local layer spacing. Locations recur across masks and overlap development.

| Mask on real CT | Lamina | GrowPatch → SurfNet | GrowPatch | SurfNet alone | Recto local solver |
| --- | ---: | ---: | ---: | ---: | ---: |
| [One-sided edge](results/edges.md) | 0/13 | 1/13 | 1/13 | 11/13 | 5/13 |
| [Scattered patches](results/context.md) | 0/5 | 2/5 | 3/5 | 3/5 | 2/5 |
| [Two strips](results/context.md) | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| [Small enclosed hole](results/match.md) | 0/12 | 0/12 | 2/12 | 0/12 | 0/12 |
| [Large enclosed hole](results/large.md) | 0/9 | 0/9 | 3/9 | 5/9 | 3/9 |
| **Total** | **0/42** | **3/42** | **9/42** | **22/42** | **10/42** |

Lamina and GrowPatch → SurfNet passed all 21 enclosed holes. Their failure counts differed on [three tasks](#where-the-outcomes-differed), all with incomplete boundaries. The default Lamina repair failed on [3 of 12 additional PHerc0139 holes](results/transfer.md). These comparisons measure surface geometry. No independent annotator has tested the tool. We have not measured time savings or gains in readable text.

## Other scrolls

### Enclosed holes

We evaluated 40 × 40 masks at 22 additional locations on 14 previously sampled scans. Each method received the same boundary and no manual marks. We scored all 1,600 hidden vertices per hole. A matched vertex receives full credit within two voxels of the reference along its normal. Credit then decreases linearly to zero at 61.1 µm, half the nominal layer spacing. Unmatched vertices receive zero credit.

**Table 2. Geometry scores and failures for 40 × 40 holes outside PHerc0139.** Scores range from 0 to 100 and weight each hole equally. Failure counts use the threshold in Table 1. Development and later locations are reported separately.

| Method | Mean score, later | Failures, later | Failures, development |
|---|---:|---:|---:|
| Lamina (Adaptive) | 96.02 | 0/22 | 9/90 |
| Papyrus Fill CT | 94.04 | 0/22 | 12/90 |
| Thin plate | 85.72 | 4/22 | 34/90 |

Lamina scored higher than Papyrus Fill CT at 12 of the 22 locations. Papyrus Fill CT scored higher at the remaining 10. The paired score difference (Lamina minus Papyrus Fill CT) had a mean of 1.98 points and a median of 0.27 points. The mean difference came largely from PHerc1447. Without its five holes, the means were 97.01 for Lamina and 97.22 for Papyrus Fill CT. In the worst Lamina repair, 8.125% of vertices were unmatched or reached the error cutoff. [Paired results](results/auto.md) · [Later locations](results/auto.csv) · [Development locations](results/auto_dev.csv)

The [homepage figure](results/enclosed.png) uses the reference, Adaptive and Papyrus Fill CT columns from rows 2 and 4 of the [full figure](results/auto.jpg). The thin plate scored higher than Adaptive on PHerc1447 Next 00.

Lamina failed on [2 of 12 holes at 80 × 80](results/visible.md#automatic-fits) and [1 of 4 at 160 × 160](results/large.md#two-further-scrolls). In the latter case, PHerc1667 w030, window 1, large errors or misses affected 21.12% of the target.

### Incomplete boundaries

The following studies reuse locations and differ in the amount of traced surface available. We report each separately.

- **Two-sided bridge.** Before balancing, the [unshifted fit](results/bridge_drift.csv) (`shift=0`) failed on 9/20 development and 1/8 later windows (10/28 overall).
- **Span (experimental).** Six of 12 tasks failed. All six failures occurred among the first eight tasks, which later informed development. For example, in the [two-site comparison](results/context.md#two-additional-locations), both layouts passed on PHerc1667 and both failed on PHerc1447. To reproduce the overall count, select Span rows with empty `cut` in [context](results/context.csv), [stiffness](results/span_stiff.csv) and [sparse CT](results/span_sparse.csv), then count each case once.
- **One-sided extension (experimental).** The default fit failed on 17 of 20 windows of 80 × 80 vertices, including 10/10 on PHerc1447 and 7/10 on PHerc1667. In the [case records](results/cross_side.csv), exclude PHerc0139 and count rows with `base_bad / cells > 0.10`.

## Where the outcomes differed

Lamina passed all 39 tasks that GrowPatch → SurfNet passed. Each method reconstructed the target independently.

**Table 3. The three PHerc0139 tasks with different failure outcomes.** Percentages give the fraction of all target vertices with large errors or no match.

| PHerc0139 task | GrowPatch → SurfNet | Lamina |
|---|---:|---:|
| [Winding 059, one edge](results/edges.csv) | 20.72% | 6.72% |
| [Winding 057, scattered patches](results/context.csv) | 14.17% | 1.32% |
| [Winding 058, scattered patches](results/context.csv) | 41.25% | 1.98% |

[![From left to right, the approved edge, a thin plate crossing windings, Lamina following the bend and the withheld reference on PHerc0139.](results/edges.jpg)](results/edges.md)

**Figure 1. Extension from one traced edge on PHerc0139, winding 059.** The orange trace is our thin-plate control. The other teams’ meshes were unavailable for display. The green trace uses the V1 edge solver unchanged since Lamina CT 2.2.1. This case had the highest fraction of large errors or misses among Lamina’s 13 edge extensions.

GrowPatch → SurfNet scored higher on [seven of the 13 extensions](results/edges.md#when-another-method-works-better). Both methods passed all 21 enclosed holes. On the nine large holes, mean geometry scores were 90.35 for the combined method and 90.18 for Lamina.

## Reproduce the edge example

From the repository root with Python 3.11+, install the dependencies and replay the 13 extensions offline. The replay scores saved Lamina coordinates, checks the thin-plate control and reads published scores for the other methods.

```sh
python -m pip install -r requirements.txt
python -m benchmark.edge_score
```

Expect `78 verified rows`. Under `all 13 cases`, the V1 line reports `worst 6.720 failed 0`. The command prints group summaries. To check the pictured patch alone, [recount both traces offline](results/edges.md#check-the-two-percentages-in-the-figure).

To fit the pictured extension from CT, run `python -m benchmark.edge_demo --fetch --out work/w059` with curl and a fresh output directory. This downloads up to 264 MiB. [Rebuild instructions](results/edges.md#replay-or-rebuild) · [Other layouts](benchmark/README.md)

## Review of an existing gap on PHerc0814

[![Two existing gaps on PHerc0814, with boundary-only and CT fits on the same slices.](results/natural.jpg)](TRIAL.md)

**Figure 2. Two existing gaps in the PHerc0814 mesh.** In the top row the green trace crosses a dark interval. The original auto-grown mesh has no reference surface inside this 1,158-point gap. The example below leaves this region open.

In the [offline demo](START.md), choosing **Leave weak area open** excludes 271 weak points and 21 detached points. The new copy retains 866 candidates. We verified that all 1,428,486 grid entries outside the gap stayed unchanged and checked coordinates and triangle connectivity with VC3D. This tests [export and full-mesh replay](results/roundtrip.md). The correct path inside this gap remains unknown.

[Run the comparisons](benchmark/README.md) · [Earlier December experiments and negative results](EXPERIMENTS.md) · [Software license](LICENSE) · [Data attribution](ATTRIBUTION.md)
