# Lamina CT · December 2026

**Lamina repairs small enclosed gaps in a papyrus mesh on a CPU.** It follows local CT profiles from a trusted rim. The default fit uses no trained model or manual depth marks.

[Compare small holes](results/auto.md) · [Try a real gap offline](START.md) · [Install the CPU tools](README.md#use-your-own-mesh)

## What the comparison shows

We ran Lamina on **42 of 80 tasks** from the [PHerc0139 subset80](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). The other four columns use published results from that revision. Each cell counts **failed tasks / tasks**. A task fails when more than 10% of target points lack a match or deviate by at least half the local winding spacing along the reference normal.

| Mask on real CT | Lamina | GrowPatch → SurfNet | GrowPatch | SurfNet alone | Recto local solver |
| --- | ---: | ---: | ---: | ---: | ---: |
| [One-sided edge](results/edges.md) | 0/13 | 1/13 | 1/13 | 11/13 | 5/13 |
| [Scattered patches](results/context.md) | 0/5 | 2/5 | 3/5 | 3/5 | 2/5 |
| [Two strips](results/context.md) | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| [Small enclosed hole](results/match.md) | 0/12 | 0/12 | 2/12 | 0/12 | 0/12 |
| [Large enclosed hole](results/large.md) | 0/9 | 0/9 | 3/9 | 5/9 | 3/9 |
| **Total** | **0/42** | **3/42** | **9/42** | **22/42** | **10/42** |

**Scope.** We masked registered surfaces on real CT. Locations repeat and overlap development. Each comparison uses the same known and target masks. Lamina takes raw CT and trusted geometry. Other methods can use additional predictions. We used one solver per layout across all cases. The linked reports give coverage, worst cases and timing limitations.

**Where it breaks.** On [two further scrolls](results/context.md#two-additional-locations) both span layouts passed at the PHerc1667 site and both failed at the PHerc1447 site. On [12 additional small holes](results/transfer.md) the default failed three. No independent annotation team acceptance, human time savings or improvement in legible text has been measured.

## Other scrolls

Without PHerc0139, the strongest evidence is for **40 × 40 enclosed holes**. At [22 later locations](results/auto.csv) on previously sampled scans, Adaptive and Papyrus Fill CT each failed 0/22. The worst Adaptive patch still had 8.125% large errors or misses. On the separate [90 development cases](results/auto_dev.csv) the counts were 9, 12 and 34 for Adaptive, Papyrus Fill CT and the thin plate respectively. Both tables use `bad_pct > 10`. The [homepage figure](results/enclosed.png) uses the reference, Adaptive and Papyrus Fill CT columns from rows 2 and 4 of the [full figure](results/auto.jpg). The thin plate scored higher than Adaptive on PHerc1447 Next 00.

- Adaptive failed [2/12 larger 80 × 80 holes](results/visible.md#automatic-fits). The default Large fit failed [1/4 holes at 160 × 160](results/large.md#two-further-scrolls). Large errors or misses affected **21.12%** on PHerc1667 w030, window 1.
- The [two-sided bridge](results/bridge_drift.csv) failed 10/28 with `shift=0`, before balancing. This includes 9/20 development and 1/8 later windows.
- **Experimental Span** failed 6/12. Use the Span rows from [context](results/context.csv), [stiffness](results/span_stiff.csv) and [sparse CT](results/span_sparse.csv), excluding cropped trials (nonempty `cut`). Count each case once. The first eight tasks later used for development had six failures. The last four had none.
- **Experimental one-sided extension** failed **17/20** on earlier 80 × 80 windows, including 10/10 on PHerc1447 and 7/10 on PHerc1667. Count [base_bad / cells](results/cross_side.csv) above 0.10, excluding PHerc0139. The three passes do not establish reliability on another scroll.

These are simulated masks with different amounts of surrounding geometry. Locations recur across studies. Keep these counts separate from the matched PHerc0139 table.

## Where the outcomes differed

Lamina passed all 39 tasks that GrowPatch → SurfNet passed. The other three are below. Percentages count large errors and misses over the **entire target**. Each method starts from the same task independently.

| PHerc0139 task | GrowPatch → SurfNet | Lamina |
|---|---:|---:|
| [Winding 059, one edge](results/edges.csv) | 20.72% | 6.72% |
| [Winding 057, scattered patches](results/context.csv) | 14.17% | 1.32% |
| [Winding 058, scattered patches](results/context.csv) | 41.25% | 1.98% |

[![From left to right, the approved edge, a thin plate crossing windings, Lamina following the bend and the withheld reference on PHerc0139.](results/edges.jpg)](results/edges.md)

The orange trace is our thin-plate control. The other teams’ meshes were unavailable for display. The green trace uses the V1 edge solver unchanged since Lamina CT 2.2.1. This case had the highest fraction of large errors or misses among Lamina’s 13 edge extensions.

**Where the combined method did better.** It scored higher on [seven of the 13 extensions](results/edges.md#when-another-method-works-better). Both methods passed all 21 enclosed holes. On the nine large holes the combination averaged 90.35 versus Lamina’s 90.18 on the local geometry score.

## Reproduce the edge example

From the repository root with Python 3.11+, install the dependencies and replay the 13 extensions offline. The replay scores saved Lamina coordinates, checks the thin-plate control and reads published scores for the other methods.

```sh
python -m pip install -r requirements.txt
python -m benchmark.edge_score
```

Expect `78 verified rows`. Under `all 13 cases`, the V1 line reports `worst 6.720 failed 0`. The command prints group summaries. To check the pictured patch alone, [recount both traces offline](results/edges.md#check-the-two-percentages-in-the-figure).

To fit the pictured extension from CT, run `python -m benchmark.edge_demo --fetch --out work/w059` with curl and a fresh output directory. This downloads up to 264 MiB. [Rebuild instructions](results/edges.md#replay-or-rebuild) · [Other layouts](benchmark/README.md)

## A real decision on PHerc0814

[![Two existing gaps on PHerc0814, with boundary-only and CT fits on the same slices.](results/natural.jpg)](TRIAL.md)

In the top row the green trace crosses a dark interval. The original auto-grown mesh has no reference surface inside this 1,158-point gap. We would leave the uncertain region open pending wider inspection.

In the [offline demo](START.md), choosing **Leave weak area open** excludes 271 weak points and 21 detached points. The new copy retains 866 candidates. We verified that all 1,428,486 grid entries outside the gap stayed unchanged and checked coordinates and triangle connectivity with VC3D. This tests [export and full-mesh replay](results/roundtrip.md). The correct path inside this gap remains unknown.

[Run the comparisons](benchmark/README.md) · [Earlier December experiments and negative results](EXPERIMENTS.md) · [Software license](LICENSE) · [Data attribution](ATTRIBUTION.md)
