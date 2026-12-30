# Lamina CT

Lamina CT reconstructs small, enclosed gaps in papyrus surface meshes from the traced boundary and local CT data. The fit runs on a CPU. Annotators can review it offline, leave uncertain regions open and save a new `tifxyz` mesh.

[Offline demo](#try-the-offline-demo) · [Install](#use-your-own-mesh) · [Results](DECEMBER.md)

<a href="results/auto.jpg"><picture>
  <source media="(max-width: 760px)" srcset="results/enclosed-mobile.png">
  <img src="results/enclosed.png" alt="Two 40 × 40 holes on PHerc1447 and PHerc0483A. Each shows the withheld surface, Lamina and Papyrus Fill CT above the matching CT section.">
</picture></a>

**Figure 1. Reconstruction of two simulated 40 × 40 gaps.** Gold boxes mark the regions withheld from each fit. The CT sections below each surface show the reference in cyan and the prediction in pink. Numbers give the [geometry score](results/auto.md) over all 1,600 hidden vertices (0–100, higher is better). Lamina scored higher in panel a and Papyrus Fill CT in panel b. Scale bars, 0.5 mm.

## Evaluation

We masked parts of existing surfaces and compared each reconstruction with the withheld geometry. We counted a task as a failure if more than 10% of target vertices were unmatched or deviated from the reference by at least half the local layer spacing along the surface normal.

At [22 additional locations on 14 previously sampled scans](results/auto.md), neither method exceeded the failure threshold. Lamina scored higher at 12 locations and Papyrus Fill CT at 10. Individual vertices can still lie on an adjacent layer.

### Matched tasks on PHerc0139

| Method | Failed tasks |
|---|---:|
| Lamina CT | 0/42 |
| GrowPatch → SurfNet | 3/42 |
| GrowPatch | 9/42 |
| Recto local solver | 10/42 |
| SurfNet alone | 22/42 |

We ran Lamina without manual marks on 42 of the 80 published tasks and used [published results for the other methods](DECEMBER.md#what-the-comparison-shows). Locations recur and overlap development. Lamina and GrowPatch → SurfNet both passed all 21 enclosed holes. The combined method failed on one edge and two scattered masks. The default Lamina repair failed on [3 of 12 additional PHerc0139 holes](results/transfer.md).

### Other scrolls

| Simulated gap | Failures | Comparison or subgroup |
|---|---:|---|
| [40 × 40, later locations](results/auto.csv) | 0/22 | Papyrus Fill CT 0/22 |
| [40 × 40, development](results/auto_dev.csv) | 9/90 | Papyrus Fill CT 12/90, thin plate 34/90 |
| [80 × 80](results/visible_auto.csv) | 2/12 | Both failures on PHerc1667 |
| [160 × 160](results/large_other.csv) | 1/4 | 21.12% large errors or misses in the worst case |
| [Two-sided bridge](results/bridge_drift.csv) | 10/28 | 9/20 development, 1/8 later |
| [Span, experimental](DECEMBER.md#other-scrolls) | 6/12 | Two layouts per location |
| [One-sided extension, experimental](results/cross_side.csv) | 17/20 | PHerc1447 10/10, PHerc1667 7/10 |

The failure column reports the default Lamina fit for that layout. The [studies](DECEMBER.md#other-scrolls) reuse locations, so their counts should be interpreted separately.

## Try the offline demo

On PHerc0814, a real gap in the mesh crosses a dark interval in the scan. The [CT sections](TRIAL.md) do not resolve the path of the sheet through this interval. The following steps leave it open.

1. Extract the [example ZIP · 4.9 MiB](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip) and open `gap_1158.html` in a desktop browser. No installation needed.
2. In **XY slices**, toggle **Proposal**. Choose **Inspect on surface** → **Leave weak area open**.
3. Choose **Download partial tifxyz**. Keep the edit ZIP and HTML together to [apply the decision to a full copy](START.md#put-your-decision-on-a-full-copy).

| Proposed surface | After leaving the weak area open |
|---|---|
| <img src="results/weak.png" width="210" alt="Orange highlights a weak area across the gap."> | <img src="results/excluded.png" width="210" alt="Stripes show where the reviewer withheld geometry."> |

The exported mesh retains 866 of 1,158 candidate vertices and leaves 292 unfilled. [VC3D readback](results/roundtrip.md) confirmed that the saved coordinates and connectivity matched the export. The gap has no reference surface, so its reconstruction accuracy remains unknown.

## Use your own mesh

Download the [2.2.2 source ZIP · 102 KiB](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/downloads/lamina-ct-2.2.2.zip). Run these commands in a Python 3.11+ virtual environment to install Lamina and list eligible gaps.

```sh
python -m pip install ./lamina-ct-2.2.2.zip
lamina-repair --sheet original.tifxyz --list
```

Use registered Zarr v2 or OME-Zarr levels. Check scale and origin first. For dense scans, [require complete CT blocks](results/chunks.md). The offline editor supports [small enclosed gaps](START.md#work-on-your-own-scroll) up to 80 × 80 with a complete 15-cell rim. Low-signal warnings leave the proposed geometry intact. Noise and jumps to adjacent sheets can pass the check.

## Experimental one-sided extension

[![PHerc0139 winding 059. The same CT slice shows the approved strip, thin-plate extrapolation, Lamina and the withheld reference.](results/edges.jpg)](results/edges.md)

**Figure 2. One-sided extension on PHerc0139, winding 059.** In this section, Lamina (green) follows the bend while the thin plate (orange) crosses layers. The proportions of unmatched vertices or large errors were [6.72% and 59.59%](results/edges.md#follow-the-turn-on-winding-059), respectively.

On PHerc1447 and PHerc1667, 17 of 20 one-sided extensions failed. Inspect [extensions and spans](EXTEND.md) in CT, starting with the 20 cells nearest the traced edge and continuing through the entire proposal.

<details>
<summary>More workflows and implementation notes</summary>

[Retrace a suspect patch](REPAIR.md#retrace-a-suspect-square) · [Explicit masks and XYZ pins](STUDIES.md#use-your-own-mesh) · [Preserve ink channels](CHANNELS.md) · [Solver](STUDIES.md#what-changed-in-the-solver) · [All experiments](benchmark/README.md)

</details>

[MIT software](LICENSE) · [Data credits and CC BY-NC 4.0](ATTRIBUTION.md)
