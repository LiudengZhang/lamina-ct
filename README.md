# Lamina CT

**Repair small, enclosed gaps in a papyrus surface mesh using local X-ray CT.**

A single jump to a neighboring sheet can mix two layers in the flattened image. When the rim of a gap is already traced, Lamina uses it to reconstruct just the missing patch. The fit runs on a CPU without a trained model or manual marks.

[Try the offline demo](#try-the-offline-demo) · [Install](#use-your-own-mesh) · [View results](#evaluation)

## How can we follow the same sheet across a gap?

A line through the rolled papyrus crosses several sheets, each visible as a peak in CT intensity. The peaks can look nearly identical, yet they shift together as the sheets bend. **Lamina uses the traced rim to identify the sheet and the shift between neighboring profiles to estimate its slope.**

<picture>
  <source media="(max-width: 760px)" srcset="results/phase-mobile.svg">
  <img src="results/phase.svg" alt="Two neighboring profiles A and B cross a stack of curved sheets. Their intensity peaks shift by Δz. Combining local shifts with a fixed rim recovers the bend across the gap.">
</picture>

**Figure 1. From CT profiles to a surface (schematic).** Lamina samples CT perpendicular to a smooth initial surface at neighboring points A and B. It estimates their relative depth shift Δz from differences in Fourier phase, then fits a surface to the shifts across the gap while keeping the rim fixed.

<details>
<summary>How the traced rim guides the fit</summary>

Along the known rim, we can measure how much the estimated shifts disagree with the trace. If they suggest large corrections along a smooth rim, Lamina penalizes bending more strongly inside the gap.

The [solver](lamina/flow.py) combines shifts at three spatial periods in a weighted least-squares fit. At fine scales it also compares the local CT profile with a template from the rim. The [adaptive bending penalty](lamina/alternative.py) uses only the traced rim and its CT profiles. [Method and development history](STUDIES.md#what-changed-in-the-solver)

</details>

## Reconstruction on real CT

We hid a 40 × 40 patch on each of two published surfaces and reconstructed it with Lamina and Papyrus Fill CT. The CT sections show how closely each prediction follows the withheld trace.

<a href="results/auto.jpg"><picture>
  <source media="(max-width: 760px)" srcset="results/enclosed-mobile.png">
  <img src="results/enclosed.png" alt="Two 40 × 40 holes on PHerc1447 and PHerc0483A. Each shows the withheld surface, Lamina and Papyrus Fill CT above the matching CT section.">
</picture></a>

**Figure 2. Two simulated gaps on different scrolls.** Gold boxes outline the hidden regions. Cyan marks the reference and pink the prediction. Lamina scored higher in panel a and Papyrus Fill CT in panel b. [Geometry scores](results/auto.md) range from 0 to 100. Scale bars, 0.5 mm.

## Try the offline demo

[Download ZIP (4.9 MiB)](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip) · [Full walkthrough](START.md)

Try repairing an existing gap in the **PHerc0814** mesh. The proposed trace crosses a dark interval where the path of the sheet is unclear. Leave that part open and export the rest to a new `tifxyz` mesh.

1. Extract the ZIP and open `gap_1158.html` in a desktop browser. No installation is required.
2. In **XY slices**, toggle **Proposal** to compare the trace with the underlying CT.
3. Choose **Inspect on surface**, then **Leave weak area open**.
4. Select **Download partial tifxyz**. Keep the ZIP and HTML together to [update a full copy](START.md#put-your-decision-on-a-full-copy).

[![Three views of the same PHerc0814 repair. The green trace stops across the striped area after 292 vertices are left open.](results/partial-repair.gif)](results/roundtrip.md)

**Figure 3. Partial repair of an existing gap.** The green trace stops at the excluded region. The stripes cover 271 vertices with weak signal (orange) and 21 disconnected vertices. The export retains **866 of 1,158** proposed vertices. [Still images and controls](PARTIAL.md)

On the full mesh, all 1,428,486 grid entries outside the gap stayed unchanged. [VC3D readback](results/roundtrip.md) verified the saved coordinates and triangle connectivity. The true surface inside this gap is unknown.

## Evaluation

To measure accuracy, we masked parts of published surfaces on real CT and compared each reconstruction with the withheld geometry. A task failed if more than 10% of target vertices were unmatched or deviated along the surface normal by at least half the local layer spacing.

### Small enclosed gaps across scans

At [22 additional locations on 14 previously sampled scans](results/auto.md), Lamina and Papyrus Fill CT both passed every 40 × 40 repair. Each score covers all 1,600 hidden vertices (100 is best).

| Method | Mean score | Failures |
|:---|---:|---:|
| **Lamina CT** | **96.02** | **0/22** |
| Papyrus Fill CT | 94.04 | 0/22 |
| Thin plate | 85.72 | 4/22 |

Lamina scored higher at 12 locations and Papyrus Fill CT at 10. Most of the mean difference came from PHerc1447. Excluding its five gaps, the means were 97.01 and 97.22, respectively.

<details>
<summary>What did adapting the bending penalty change?</summary>

On these same 22 gaps, the [fixed-penalty solver](results/auto.md#paired-score-changes) averaged 94.86 points. The adaptive fit averaged 96.02. Nine scores rose, ten stayed the same and three fell. Both fits passed all 22 tasks.

</details>

### Matched tasks on PHerc0139

Lamina passed **42 of 42 tasks**. GrowPatch → SurfNet passed 39, with [one edge and two scattered masks](DECEMBER.md#where-the-outcomes-differed) accounting for the difference. Both methods passed all 21 enclosed holes.

| Method | Passed | Failed |
|:---|---:|---:|
| **Lamina CT** | **42** | **0** |
| GrowPatch → SurfNet | 39 | 3 |
| GrowPatch | 33 | 9 |
| Recto local solver | 32 | 10 |
| SurfNet alone | 20 | 22 |

We tested 42 of the 80 tasks in the published subset80 benchmark. Lamina used one solver per mask layout and no manual marks. The other rows come from [published results on the same masks](DECEMBER.md#what-the-comparison-shows). Locations recur across layouts and overlap development.

[Results by case](DECEMBER.md) · [Reproduction guide](benchmark/README.md)

## Use your own mesh

Download the [2.2.2 source ZIP (102 KiB)](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/downloads/lamina-ct-2.2.2.zip). In a Python 3.11+ virtual environment, install the package and list eligible gaps in your mesh.

```sh
python -m pip install ./lamina-ct-2.2.2.zip
lamina-repair --sheet original.tifxyz --list
```

Choose a listed gap and [open it in the editor](START.md#work-on-your-own-scroll). Use a registered Zarr v2 array or a specific OME-Zarr level. Check the scale and origin first. For dense scans, [require complete CT blocks](results/chunks.md).

## Scope and limitations

The offline editor supports enclosed gaps up to 80 × 80 with a complete 15-cell rim. Default repair failed on [3 of 12 additional PHerc0139 holes](results/transfer.md). Weak-signal warnings leave proposed coordinates intact and can miss layer jumps. Check the surface against CT before using it.

<details>
<summary>Results by gap size and boundary type</summary>

The following studies on other scrolls reuse locations. Each row reports failures for the default fit of that layout.

| Simulated gap | Failures | Subgroup |
|:---|---:|:---|
| [40 × 40, development](results/auto_dev.csv) | 9/90 | Papyrus Fill CT 12/90, thin plate 34/90 |
| [40 × 40, later](results/auto.csv) | 0/22 | Papyrus Fill CT 0/22 |
| [80 × 80](results/visible_auto.csv) | 2/12 | Both failures on PHerc1667 |
| [160 × 160](results/large_other.csv) | 1/4 | 21.12% large errors or misses in the worst case |
| [Two-sided bridge](results/bridge_drift.csv) | 10/28 | 9/20 development, 1/8 later |
| [Span, experimental](DECEMBER.md#other-scrolls) | 6/12 | Two layouts per location |
| [One-sided extension](results/cross_side.csv) | 17/20 | PHerc1447 10/10, PHerc1667 7/10 |

</details>

### Experimental one-sided extension

One-sided extension failed on [17 of 20 tests](results/cross_side.csv) on PHerc1447 and PHerc1667. Inspect [extensions and spans](EXTEND.md) in CT, starting with the 20 cells nearest the traced edge and continuing through the entire proposal.

<details>
<summary>See a successful extension on PHerc0139</summary>

[![The same CT slice shows the approved strip, thin-plate extrapolation, Lamina and the withheld reference.](results/edges.jpg)](results/edges.md)

**Figure 4. PHerc0139, winding 059.** Lamina (green) follows the bend while the thin plate (orange) crosses layers. The proportions of unmatched vertices or large errors were [6.72% and 59.59%](results/edges.md#follow-the-turn-on-winding-059), respectively.

</details>

## Documentation

[Repair an existing patch](REPAIR.md#retrace-a-suspect-square) · [Masks and XYZ pins](STUDIES.md#use-your-own-mesh) · [Preserve ink channels](CHANNELS.md) · [Earlier experiments](EXPERIMENTS.md)

[MIT software](LICENSE) · [Data credits and CC BY-NC 4.0](ATTRIBUTION.md)
