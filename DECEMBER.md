# Lamina CT · December 2026

**A CPU tool for repairing a local papyrus surface while preserving the work around it.** Start from an approved edge, a rim or scattered patches. Lamina follows CT intensity profiles across the missing surface. For small gaps, a reviewer can inspect the proposal in an offline browser, change a depth, leave part open and replay the decision on a full tifxyz copy.

[**Try the real gap**](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip) · [Step-by-step instructions](START.md) · [Download the CPU tools](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/downloads/lamina-ct-2.2.1.zip)

## A real decision on PHerc0814

The original auto-grown surface has an untraced region of 1,158 vertices. The proposed sheet crosses a dark interval. We would leave this area open pending wider inspection. The exercise below shows what happens to a partial decision all the way through mesh export.

| Starting proposal | After choosing **Leave weak area open** |
|---|---|
| [![Orange marks a region of weak CT signal.](results/weak.png)](results/weak.png) | [![Stripes mark the area that will remain open.](results/excluded.png)](results/excluded.png) |

The action excluded 271 weak points and 21 detached points. The new copy retained 866 candidates. **All 1,428,486 grid entries outside the gap stayed unchanged.** We reopened the full mesh with the VC3D converter and checked coordinates and triangle connectivity. [Reproduce the full round trip](results/roundtrip.md). This checks file integrity. There is no reference inside the gap.

## What the comparison shows

We ran Lamina on five groups below from the [PHerc0139 subset80](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). Each cell counts **failed tasks / tasks**. Other methods use their published results. A task fails when more than 10% of queries are missing or at least half a winding away along the reference normal. This is a local geometry benchmark.

| Mask on real CT | GrowPatch | SurfNet alone | GrowPatch → SurfNet | Lamina |
|---|---:|---:|---:|---:|
| [One-sided edge](results/edges.md) | 1/13 | 11/13 | 1/13 | 0/13 |
| [Scattered patches](results/context.md) | 3/5 | 3/5 | 2/5 | 0/5 |
| [Two strips](results/context.md) | 0/3 | 3/3 | 0/3 | 0/3 |
| [Small enclosed hole](results/match.md) | 2/12 | 0/12 | 0/12 | 0/12 |
| [Large enclosed hole](results/large.md) | 3/9 | 5/9 | 0/9 | 0/9 |

The combined pipeline failed once on edges and twice on scattered patches. Lamina passed those three tasks and lost no combined-pipeline passes in these groups. Both methods passed every enclosed hole. The combined method had a slightly higher mean geometry score on large holes, 90.35 versus 90.18.

**Scope.** These are simulated masks on registered surfaces. Centers repeat across groups and overlap development. The table covers 42 tasks out of 80. Each comparison uses the same known and target masks. Lamina uses raw CT and known geometry without marks. Competitors can use additional predictions. We used one method per layout across all cases, as documented in each row. The linked reports include coverage, worst cases and timing limitations.

[![PHerc0139 extension from one edge with the matching XY section.](results/edges.jpg)](results/edges.md)

**Where it breaks.** On [two further scrolls](results/context.md#two-additional-locations) both span layouts passed at the PHerc1667 site and both failed at the PHerc1447 site. On [12 additional small holes](results/transfer.md) the default failed three. No independent annotation team acceptance, human time savings or improvement in legible text has been measured.

[Run the comparisons](benchmark/README.md) · [Earlier December experiments and negative results](EXPERIMENTS.md) · [Software license](LICENSE) · [Data attribution](ATTRIBUTION.md)
