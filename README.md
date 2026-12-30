# Lamina CT

**Reconstruct missing sections of a papyrus sheet from CT on a CPU.** Start with a trusted edge, rim or set of patches. Lamina follows the sheet through the scan and writes a new tifxyz mesh.

[**Try offline**](#try-the-offline-demo) · [**Install**](#use-your-own-mesh) · [**Results & replay**](DECEMBER.md)

[![PHerc0139 winding 059. The same CT slice shows the approved strip, thin-plate extrapolation crossing layers, Lamina following the bend and the withheld reference.](results/edges.jpg)](results/edges.jpg)

**Look at the bend in the bottom row.** The orange thin-plate extrapolation crosses layers. Lamina’s green trace follows the same bend as the withheld reference. On this 80 × 80 patch, large errors or misses affected **6.72%** of the target with Lamina and **59.59%** with the thin plate. This was Lamina’s [worst of 13 edge extensions](results/edges.md#follow-the-turn-on-winding-059).

## PHerc0139 · 42 matched tasks

| Method | Failed tasks |
|---|---:|
| **Lamina CT** | **0 / 42** |
| GrowPatch → SurfNet | 3 / 42 |
| GrowPatch | 9 / 42 |
| SurfNet alone | 22 / 42 |

Lamina passed [one edge and two scattered-patch tasks](DECEMBER.md#where-the-outcomes-differed) where GrowPatch → SurfNet failed. Both passed the other 39. We ran Lamina without manual marks and used published results for the other methods. A task fails if over 10% of target points are unmatched or off by at least half the local winding spacing.

**Limits.** These are simulated gaps on real CT, covering 42 of 80 tasks. Locations repeat and overlap development. The default fit failed on [3 of 12 additional holes](results/transfer.md). Both tested layouts failed at [one PHerc1447 site](results/context.md#two-additional-locations).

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

Download the [2.2.1 source ZIP · 101 KiB](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/downloads/lamina-ct-2.2.1.zip). In a Python 3.11+ virtual environment, run

```sh
python -m pip install ./lamina-ct-2.2.1.zip
lamina-repair --sheet original.tifxyz --list
```

Use registered Zarr v2 or OME-Zarr levels. Check scale and origin first. For dense scans, [require complete CT blocks](results/chunks.md). The offline editor supports [small enclosed gaps](START.md#work-on-your-own-scroll) up to 80 × 80 with a complete 15-cell rim. Inspect [edge extensions and larger spans](EXTEND.md) in a CT viewer.

<details>
<summary>More workflows and implementation notes</summary>

[Retrace a suspect patch](REPAIR.md#retrace-a-suspect-square) · [Explicit masks and XYZ pins](STUDIES.md#use-your-own-mesh) · [Preserve ink channels](CHANNELS.md) · [Solver](STUDIES.md#what-changed-in-the-solver) · [All experiments](benchmark/README.md)

</details>

[MIT software](LICENSE) · [Data credits and CC BY-NC 4.0](ATTRIBUTION.md)
