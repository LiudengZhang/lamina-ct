# Lamina CT · December 2026

**Can a surface follow the same papyrus sheet around a bend?** Lamina extends trusted mesh coordinates through a gap using local CT intensity profiles on a CPU. It requires no trained model or manual depth marks.

[Reproduce the edge example](#reproduce-the-edge-example) · [Try a real gap offline](START.md) · [Install the CPU tools](README.md#use-your-own-mesh)

## What the comparison shows

We ran Lamina on **42 of 80 tasks** from the [PHerc0139 subset80](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). The other three columns use published results from that revision. Each cell counts **failed tasks / tasks**. A task fails when more than 10% of target points lack a match or deviate by at least half the local winding spacing along the reference normal.

| Mask on real CT | Lamina | GrowPatch → SurfNet | GrowPatch | SurfNet alone |
| --- | ---: | ---: | ---: | ---: |
| [One-sided edge](results/edges.md) | 0/13 | 1/13 | 1/13 | 11/13 |
| [Scattered patches](results/context.md) | 0/5 | 2/5 | 3/5 | 3/5 |
| [Two strips](results/context.md) | 0/3 | 0/3 | 0/3 | 3/3 |
| [Small enclosed hole](results/match.md) | 0/12 | 0/12 | 2/12 | 0/12 |
| [Large enclosed hole](results/large.md) | 0/9 | 0/9 | 3/9 | 5/9 |
| **Total** | **0/42** | **3/42** | **9/42** | **22/42** |

**Scope.** We masked registered surfaces on real CT. Locations repeat and overlap development. Each comparison uses the same known and target masks. Lamina takes raw CT and trusted geometry. Other methods can use additional predictions. We used one solver per layout across all cases. The linked reports give coverage, worst cases and timing limitations.

**Where it breaks.** On [two further scrolls](results/context.md#two-additional-locations) both span layouts passed at the PHerc1667 site and both failed at the PHerc1447 site. On [12 additional small holes](results/transfer.md) the default failed three. No independent annotation team acceptance, human time savings or improvement in legible text has been measured.

## Where the outcomes differed

Lamina passed all 39 tasks that GrowPatch → SurfNet passed. The other three are below. Percentages count large errors and misses over the **entire target**. Each method starts from the same task independently.

| PHerc0139 task | GrowPatch → SurfNet | Lamina |
|---|---:|---:|
| [Winding 059, one edge](results/edges.csv) | 20.72% | 6.72% |
| [Winding 057, scattered patches](results/context.csv) | 14.17% | 1.32% |
| [Winding 058, scattered patches](results/context.csv) | 41.25% | 1.98% |

[![From left to right, the approved edge, a thin plate crossing windings, Lamina following the bend and the withheld reference on PHerc0139.](results/edges.jpg)](results/edges.md)

The orange trace is our thin-plate control. The other teams’ meshes were unavailable for display. The green trace uses the V1 edge solver shipped in Lamina CT 2.2.1. This case had the highest fraction of large errors or misses among Lamina’s 13 edge extensions.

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
