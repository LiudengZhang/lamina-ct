# Lamina · CT-guided repair of papyrus surfaces

**Extend an uneven edge, repair a hole or check an existing trace.** Lamina follows a papyrus sheet through local CT on a CPU. It saves a separate tifxyz mesh and keeps every coordinate outside the repair fixed. For small enclosed gaps, an offline editor lets you adjust depths or leave a possible tear open.

[Extend an edge](EXTEND.md) · [Bridge two strips](EXTEND.md#bridge-two-strips) · [Try a real gap offline](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_893.zip) · [Use your scan](REPAIR.md) · [Reproduce the results](benchmark/README.md)

[![PHerc0139 on the same CT slice. An approved strip, a thin-plate extension, Lamina and the hidden surface.](results/edges.jpg)](results/edges.md)

**Follow the turn in the bottom row.** Starting from the gold strip, the orange line cuts across neighboring layers. The green trace follows the bend. This was Lamina’s highest error rate in [13 small one-sided extensions](results/edges.md). Lamina passed all 13, including the 11 failures of standalone SurfNet and the one shared by GrowPatch and GrowPatch → SurfNet in their published results.

Those 13 tasks cover eight centers on PHerc0139. Five centers overlap earlier tests. GrowPatch scored higher on average at the other three. [See the largest loss](results/edges.md#when-another-method-works-better) or [rebuild the example](EXTEND.md#run-a-known-case) with `python -m benchmark.edge_demo --fetch --out work/w059` after installation.

**Only scattered patches left?** [Try a 160 × 160 repair offline](EXTEND.md#span-a-large-square). On PHerc0139 w058, large errors or misses affected 1.98% of the square with Lamina and 41.25% in the published GrowPatch → SurfNet result. [Inspect the same CT section](results/context.md) or [compare two fits where the default fails](results/span_stiff.md).

**Two strips on the same sheet?** [Export both CT-guided repairs offline](EXTEND.md#compare-neighboring-lines). Compare the same bend across neighboring rows. [See where the second copy helps and hurts](results/cross_bridge.md), including three windows that failed both ways. For a suspected layer jump, [inspect one point in two CT planes](EXTEND.md#check-one-depth-on-a-fitted-bridge) and try a local edit on a separate copy. On a 160 × 160 span, [check one depth](EXTEND.md#check-one-depth-on-a-large-span), [widen the view](EXTEND.md#when-the-sheet-leaves-the-depth-view) or [retry an edit that creates sharp bends](EXTEND.md#if-a-depth-edit-creates-sharp-bends).

**Have a point on the far side?** [Try a pinned extension offline](EXTEND.md#add-verified-points-at-the-far-edge). Fitting an isolated XYZ point with the strip reduced failures from seven to three in eight simulations on four additional windows. [Compare both point locations, including a regression](results/edge_offset.md).

<details>
<summary>Inspect an actual untraced edge on PHerc0814</summary>

![Same CT at the join and farther into the proposed extension on PHerc0814.](results/edges_native.jpg)

Lamina kept the 50 existing points inside the square and proposed 1,550 more. This edge has no hidden answer. [Check where the two extensions diverge](EXTEND.md#a-real-boundary-on-pherc0814).

</details>

<details>
<summary>Compare two enclosed holes on PHerc0139</summary>

[![PHerc0139. A masked input, a thin-plate fill, Lamina and the held-out reference. Follow each surface on the same CT slice.](results/match.jpg)](results/match.md#follow-the-sheet-through-the-gap)

**Follow the bend in the lower row.** The orange interpolation takes a shortcut through the winding. The green trace follows the curve. This is a favorable example on PHerc0139 with 6,400 deliberately hidden vertices. [See the hardest case](results/match_hard.jpg) and [two existing holes with no known answer](TRIAL.md).

**Where the automatic fit struggles**

![The lowest scoring default repair on the matched panel](results/match_hard.jpg)

Adaptive still missed the layer-spacing cutoff at 520 of 6,400 vertices. [Inspect the case and the alternative fits](results/match.md#follow-the-sheet-through-the-gap).

</details>

## Try one depth correction

[**Download a failed repair on w058**](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/depth_w058.zip) and open `w058.html` locally. Inspect site 1 and choose **Apply simulated marks**. One depth from the hidden surface fixes 561 large errors and creates none. Toggle **Limit this mark’s reach** to see the tradeoff. [Score your own export](results/transfer.md#try-either-failure-offline).

In the [second example](results/one_mark.md), the reference mark lies in a black area of the scan. The editor warns you and shows how much of the sheet would move. Limiting that mark reduces new errors from 158 to 24 but leaves more errors overall. Both examples use simulated depths. We have yet to measure how accurately people can place them.

[Try two replacement sites on w057](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/visible_w057.zip). Moving the questions toward visible CT signal helped here. In [12 separately selected windows on two other scrolls](results/visible.md), it saved only four errors with two requests per hole. The option stays off by default.

## Try a repair in your browser

1. Extract the [PHerc0814 example](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_893.zip) and open `gap_893.html` locally. Toggle **Proposal** and **Rim only**. Compare the same layer on the neighboring XY slices.
2. In **Surface**, choose **Inspect largest disagreement**. Inspect the row and column sections before moving a depth. You can correct up to five sites or undo the change.
3. Paint **Leave open** over a doubtful area. If the cut separates the repair, [edit each piece independently](PARTIAL.md#edit-separated-regions-independently). Download the patch and [merge it into a new copy](PARTIAL.md#review-first-on-your-own-data). Keep the original mesh.

[![The local editor shows surface texture and two CT sections at the same point](results/disagreement.png)](REVIEW.md)

[Open the harder gap](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip) · [Editor guide](REVIEW.md) · [Preserve a registered ink annotation](CHANNELS.md) · [Native VC3D converter checks](results/native.md)

## What works on published surfaces?

We ran Lamina on all **12 small enclosed holes** in the [SurfNet benchmark](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). Other methods use their published scores. The automatic repair uses local CT and a 15-cell rim, with no training, GPU or depth marks.

| PHerc0139 · 12 holes at 9 locations | Geometry score ↑ | Failures ↓ | Mean coverage |
|---|---:|---:|---:|
| GrowPatch | 82.28 | 2 | 99.59% |
| GrowPatch → SurfNet | 95.35 | 0 | 99.55% |
| SurfNet alone | 96.00 | 0 | 99.80% |
| **Lamina Adaptive** · default repair | **95.61** | **0** | **100%** |
| Lamina half-step · exploratory | 96.58 | 0 | 100% |

Adaptive scored higher than GrowPatch on all 12. It passed both holes where GrowPatch failed and introduced no failures on the other ten. **Both recoveries were at previously studied locations.** Standalone SurfNet scored higher than Adaptive on seven, lower on four and tied on one. The half-step was developed after seeing these results.

A failure means over 10% of target vertices are missing or deviate by at least half the sheet spacing along the reference normal. This measures geometry. Human editing time and gains in readable text remain unmeasured.

[Case-by-case scores and limitations](results/match.md) · [12 new positions](results/transfer.md) · [PHerc0211](results/match_0211.md) · [Papyrus Fill on two more scrolls](results/eight.md) · [All earlier studies](STUDIES.md)

**Larger holes.** [Try a 160 × 160 repair](results/large.md#inspect-a-repair) with `python -m lamina.repair --large`. It uses CPU and a local Zarr volume. Inspect the new tifxyz in a CT viewer. The HTML editor remains limited to smaller repairs.

On [nine published large holes](results/large.md) at seven previously studied centers, Lamina passed all three GrowPatch failures and all five standalone SurfNet failures. The combined path and Lamina both passed every task. Their mean scores were 90.35 and 90.18, respectively. Equal weighting by center changes the order to 90.78 and 90.85. [See where refinement made a fit worse](results/large.md#where-refinement-hurts) and [inspect a failed repair on another scroll](results/large.md#two-further-scrolls).

## Replay the comparison offline

From a source checkout with Python 3.11 or newer, install the dependencies once. The second command needs no network. It rescores the bundled meshes, checks all rows and exports 12 comparison folders with input gaps, repairs and reference surfaces. Each output is a local inspection crop.

```sh
python -m pip install -r requirements.txt
python -m benchmark.match_score --out work/matched
```

For a fresh solve, [rebuild the matched panel from the public CT](results/match.md#rebuild-from-the-public-ct) or [run a single downloadable example](#try-it-on-pherc0139).

## Use your own mesh

For an existing gap inside a verified surface, first list the eligible holes. Use coordinates from the listing in the second command. These example coordinates refer to the [larger PHerc0814 gap](PARTIAL.md#review-first-on-your-own-data).

```sh
python -m lamina.repair --sheet original.tifxyz --list
python -m lamina.repair --sheet original.tifxyz --at 450 1332 \
  --volume scan.zarr/2 --level 2 --fast --review inspect.html
```

The command creates an offline review page. It can also [retrace a suspected jump](REPAIR.md#retrace-a-suspect-square). Use a registered Zarr v2 or OME-Zarr array at roughly 9–10 µm per voxel, with about five voxels per mesh step. Repairs require a complete 15-cell rim and a gap at most 80 vertices wide and high. Use [explicit masks](STUDIES.md#use-your-own-mesh) for fine control.

**How the solver works.** Start with a minimum-bending surface. Sample CT intensities along its normals and estimate relative shifts from the Fourier phase of neighboring profiles. A sparse solve integrates these shifts while holding the rim fixed. Fine-scale alignment uses a template from the approved surface. [Algorithm and experiments](STUDIES.md#what-changed-in-the-solver)

`--fast` reuses computations within a repair. On the 12 matched cases it reduced aggregate solver CPU time by 22% with identical coordinates. The optional `--half-step` damps the [Polish](POLISH.md) correction. [Timings and exact checks](results/match.md#cpu-work-and-mesh-export)

## Try it on PHerc0139

```sh
python demo.py --case hole_1.9mm --review
```

This downloads approximately 150 MiB of public CT plus the approved mesh and masks. Open `demo_output/hole_1.9mm/review.html`. The demonstration checks that the other vertices stayed fixed. [Setup and coordinates](STUDIES.md#try-it-on-pherc0139)

## Data and software

[MIT software](LICENSE) · [Data attribution and CC BY-NC 4.0 terms](ATTRIBUTION.md) · [Report a trace or import problem](https://github.com/LiudengZhang/lamina-ct/issues/new?template=field-report.md) · [December project summary](DECEMBER.md)
