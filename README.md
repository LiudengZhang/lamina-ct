# Lamina CT

**Repair small, enclosed holes in papyrus surfaces on a CPU.** Lamina uses the trusted rim and local CT to propose a patch. Inspect it offline, leave uncertain areas open and save a new tifxyz mesh.

[**Try offline**](#try-the-offline-demo) · [**Install**](#use-your-own-mesh) · [**Results & replay**](DECEMBER.md)

[![Two 40 × 40 holes on PHerc1447 and PHerc0483A. Each shows the withheld surface, Lamina and Papyrus Fill CT above the matching CT section.](results/enclosed.png)](results/auto.jpg)

Gold boxes outline the hidden areas. Cyan is the withheld reference and pink is each prediction. **Left, Lamina scored higher. Right, Papyrus Fill CT scored higher.** Across [22 later locations on 14 previously sampled scans](results/auto.md), both had **0 failures**. Individual points can still land on the wrong layer.

## PHerc0139 · 42 matched tasks

| Method | Failed tasks |
|---|---:|
| **Lamina CT** | **0 / 42** |
| GrowPatch → SurfNet | 3 / 42 |
| GrowPatch | 9 / 42 |
| Recto local solver | 10 / 42 |
| SurfNet alone | 22 / 42 |

We ran Lamina without manual marks and used [published results for the four comparisons](DECEMBER.md#what-the-comparison-shows). A task fails when **more than 10%** of target points are unmatched or off by at least half the local winding spacing. This is a local geometry check.

These simulated gaps on real CT cover **42 of 80 tasks**. Locations repeat and overlap development. The default repair failed on [3 of 12 additional PHerc0139 holes](results/transfer.md).

## Outside PHerc0139

| Task | Lamina failures | Comparison or limit |
|---|---:|---|
| [40 × 40 hole, later locations](results/auto.csv) | 0/22 | Papyrus Fill CT 0/22 |
| [40 × 40 hole, development](results/auto_dev.csv) | 9/90 | Papyrus Fill CT 12/90, thin plate 34/90 |
| [80 × 80 hole](results/visible_auto.csv) | 2/12 | Both failures on PHerc1667 |
| [160 × 160 hole](results/large_other.csv) | 1/4 | Worst patch 21.12% large errors or misses |
| [Two-sided bridge](results/bridge_drift.csv) | 10/28 | 9/20 earlier, 1/8 later |
| [Span, experimental](DECEMBER.md#other-scrolls) | 6/12 | Two layouts per location |
| [One-sided extension, experimental](results/cross_side.csv) | **17/20** | PHerc1447 10/10, PHerc1667 7/10 |

Each row uses the default fit for that layout on simulated gaps. The studies reuse locations. [How we counted](DECEMBER.md#other-scrolls)

## Try the offline demo

On PHerc0814, a real gap in the mesh crosses a dark interval in the scan. The [CT sections](TRIAL.md) leave the sheet’s path uncertain. Try leaving that part open.

1. Extract the [example ZIP · 4.9 MiB](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip) and open `gap_1158.html` in a desktop browser. No installation needed.
2. In **XY slices**, toggle **Proposal**. Choose **Inspect on surface** → **Leave weak area open**.
3. Choose **Download partial tifxyz**. Keep the edit ZIP and HTML together to [apply the decision to a full copy](START.md#put-your-decision-on-a-full-copy).

| Proposed surface | After leaving the weak area open |
|---|---|
| <img src="results/weak.png" width="210" alt="Orange highlights a weak area across the gap."> | <img src="results/excluded.png" width="210" alt="Stripes show where the reviewer withheld geometry."> |

The export retains 866 candidates and leaves 292 points open. The gap has no reference surface. The [VC3D check](results/roundtrip.md) verifies the saved geometry and connectivity.

## Use your own mesh

Download the [2.2.2 source ZIP · 102 KiB](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/downloads/lamina-ct-2.2.2.zip). In a Python 3.11+ virtual environment, run

```sh
python -m pip install ./lamina-ct-2.2.2.zip
lamina-repair --sheet original.tifxyz --list
```

Use registered Zarr v2 or OME-Zarr levels. Check scale and origin first. For dense scans, [require complete CT blocks](results/chunks.md). The offline editor supports [small enclosed gaps](START.md#work-on-your-own-scroll) up to 80 × 80 with a complete 15-cell rim. Low-signal warnings leave the proposed geometry intact. Noise and jumps to adjacent sheets can pass the check.

## Experimental one-sided extension

[![PHerc0139 winding 059. The same CT slice shows the approved strip, thin-plate extrapolation, Lamina and the withheld reference.](results/edges.jpg)](results/edges.md)

On PHerc0139 the green trace follows the bend while the orange thin plate crosses layers. Large errors or misses affected [6.72% versus 59.59%](results/edges.md#follow-the-turn-on-winding-059). **On two other scrolls, 17 of 20 one-sided extensions failed.** For [experimental extensions and spans](EXTEND.md), inspect the entire fit in CT. Start with the first 20 cells from the trusted edge.

<details>
<summary>More workflows and implementation notes</summary>

[Retrace a suspect patch](REPAIR.md#retrace-a-suspect-square) · [Explicit masks and XYZ pins](STUDIES.md#use-your-own-mesh) · [Preserve ink channels](CHANNELS.md) · [Solver](STUDIES.md#what-changed-in-the-solver) · [All experiments](benchmark/README.md)

</details>

[MIT software](LICENSE) · [Data credits and CC BY-NC 4.0](ATTRIBUTION.md)
