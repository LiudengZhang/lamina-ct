# When a review point falls in the dark

Lamina can use the initial CT profiles to move review points out of low-signal regions. The starting surface and all target vertices stay the same. **This option is off by default.** On two other scrolls it increased the number of requests with usable simulated depths. The main two-request comparison changed very few errors. Under a large artificial obstruction the extra answers could make the fit worse.

[Try the two-mark example](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/visible_w057.zip) · [Original layout](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/depth_w057.zip) · [Frozen test plan](../benchmark/VISIBLE_PLAN.md) · [Review trials](visible_review.csv)

## A worked example on PHerc0139

Extract the new ZIP and open `visible_w057.html` locally. Inspect sites 1 and 2 in both curved sections before selecting **Apply simulated marks**. The first site is faint. The button supplies depths from the hidden reference, +4 and +5 voxels. Check the displacement of the green curve from the dashed white starting trace. Reset before trying your own depths. To score the XYZ values from **Download tifxyz**, run `python -m benchmark.visible_demo --patch Lamina_patch.zip`.

On this development case the first two original sites lack signal. For a stronger comparison, we let the original layout skip them and use its first two qualifying sites, 3 and 4. Both layouts get two simulated answers. Each row excludes the same eight unique candidate points and scores the remaining 6,392 vertices.

| Two answers on w057 | Corrected | Added | Large errors left | Largest connected error | Failed |
|---|---:|---:|---:|---:|---:|
| Starting surface | 0 | 0 | 1,109 | 1,098 | Yes |
| Original sites 3 and 4 | 230 | 63 | 942 | 942 | Yes |
| Relocated sites 1 and 2 | 539 | 28 | 598 | 419 | No |

With ±1 voxel added independently to the two answers, the new layout left **745, 673, 566 and 459** large errors. Two of four combinations failed. All four failed with the old layout. We tried several relocation rules here before fixing the one tested below. This example shows what an edit can change. It cannot establish that a reader can see or place either depth. [Ten Chromium exports, full-copy merges and native VC readbacks](visible_browser.log) agreed with the Python replay.

## Twelve other positions on two scans

We [fixed the locations, rule and primary comparison before fitting](https://github.com/LiudengZhang/lamina-ct/commit/dc3a6ae5fc489b3a9d66c5ee036202a704b80cea). Six windows each on PHerc1447 w062 and PHerc1667 w030 use a hidden 80 × 80 square, a 15-cell approved rim and public CT. The new windows are separate in chart coordinates. These scans have been studied before and CT context can overlap. All 12 were retained. The hidden geometry was used for scoring and simulated responses after site selection.

### Automatic fits

We ran all four methods here, including Papyrus Fill 0.5.0 in CT-only mode. No export warnings were reported. Each fit was scored on all 6,400 targets. The mean score gives each hole equal weight. Failure means more than 10% unmatched or at least half the nominal 122.2 µm layer spacing away along the reference normal. Full score extends to two selected-level voxels.

| Method | PHerc1447 score | PHerc1667 score | Overall | Coverage | Large or missing | Worst hole | Mean CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Papyrus Fill CT | 91.58 | 82.05 | 86.82 | 98.27% | 3,705 | 27.00% | 7.34 |
| Adaptive | 88.28 | 85.97 | 87.13 | 98.94% | 3,347 | 18.52% | 4.18 |
| Half-step | 90.52 | 86.91 | 88.72 | 98.97% | 2,716 | 17.88% | 4.70 |
| Polish | 92.38 | 86.84 | 89.61 | 98.97% | 2,559 | 17.44% | 4.70 |

All four methods failed on PHerc1667 sites 00 and 03. Against Papyrus Fill each Lamina variant recovered 0/2 and lost 0/10. There are no corresponding published GrowPatch or SurfNet rows here. Times are single-run process CPU seconds. Lamina starts with CT in memory, Papyrus Fill reads through a cached volume. I/O differs, so avoid timing ratios. [Automatic predictions and per-case measurements](visible_auto.csv)

### Review on the original CT

We always started from the half-step. A request counts even if the local signal falls below the threshold or the hidden surface has no crossing within ±16 voxels. This differs from the two **answered** points in the worked example. All scores for a case exclude the union of the two complete site lists. That leaves 76,736 scored vertices and 2,713 starting large errors in this panel. A correction and an addition are each measured against the same unedited proposal.

| Requests per case | Above threshold, usual → moved | Answered | Corrected | Added | Remaining | Failed cases |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 11 → 12 | 11 → 12 | 633 → 633 | 352 → 356 | 2,432 → 2,436 | 2 → 2 |
| **2, primary** | **22 → 24** | **21 → 23** | **741 → 741** | **313 → 309** | **2,285 → 2,281** | **2 → 2** |
| 5 | 56 → 60 | 55 → 59 | 1,329 → 1,349 | 960 → 858 | 2,344 → 2,222 | 1 → 1 |

At two requests PHerc1447 stayed at 394 errors. PHerc1667 went from 1,891 to 1,887. All four saved errors came from site 04. Neither failed hole changed status. With five requests both layouts brought site 00 under 10%. On site 03 both made the hole worse, from 1,142 to 1,275 errors, including 699 missing matches. More marks can move a coherent section away from the sheet.

### Separate stress test

We blocked access to the same 2,256 positions per preview using a [fixed footprint](../benchmark/visible_shadow.bin) from w057. The CT used by the tracer stayed intact. This is simulated loss of access during review. The common evaluation region for this panel contains 76,706 vertices with 2,711 starting errors.

| Requests per case | Answered, usual → moved | Corrected | Added | Remaining | Failed cases |
|---|---:|---:|---:|---:|---:|
| 1 | 0 → 12 | 0 → 743 | 0 → 1,514 | 2,711 → 3,482 | 2 → 3 |
| 2 | 7 → 24 | 192 → 965 | 21 → 930 | 2,540 → 2,676 | 2 → 2 |
| 5 | 25 → 59 | 1,316 → 1,428 | 1,864 → 986 | 3,259 → 2,269 | 3 → 1 |

After two requests PHerc1447 improved from 552 to 282 errors while PHerc1667 worsened from 1,988 to 2,394. At PHerc1667 site 00, +7 and +6 moved a wide area and created 628 new errors. Five requests recovered 2/3 failures and introduced 0/9 versus the usual layout, with a much larger number of answered sites. These secondary gains do not remove the risk from the first two edits.

### Response errors

With deterministic ±1 jitter and two requests the remaining counts were 2,323 → 2,319 on raw CT and 2,581 → 2,723 under obstruction. With a deliberate ±8 voxel error in the first slot, both signs contributed 24 paired raw trials. Errors rose from 11,231 to 11,581, with eight failures for either layout. Under obstruction the counts were 4,698 → 9,363 with four failures → three. One sign of the PHerc1447 site 04 pair would exceed the allowed depth range, leaving 23 pairs. A blocked slot has no depth to perturb. This stress therefore compares the consequences of requesting edits, with different amounts of exposure to bad answers. It does not isolate performance conditional on a reader making the same mistake.

[Earlier second-mark experiments](second_mark.md) also show why the existing order remains the default.

## Reproduce

For the option on your own scan, add `--signal-sites` to a [review command](../REVIEW.md). A point qualifies when the raw peak over ±2 voxels exceeds 35% of the median rim peak. An all-black rim cannot calibrate the cutoff. Replacements retain spacing, with an eight-cell minimum on an 80 × 80 target. When the first site needs replacement, the new order uses disagreement with the rim interpolation. Low-signal fallbacks may remain if the region has too few alternatives. An illuminated profile can still belong to another winding.

Run from the repository root with Python 3.11+. The [compact replay bundle](../examples/visible.npz) stores the rim, withheld coordinates, automatic predictions, profile peaks and timings. The replay chooses both layouts before reading each reference and verifies 48 automatic rows and 570 review rows, excluding timing. The browser check additionally needs Playwright and Chromium.

```sh
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.visible_demo
python -m benchmark.visible_replay --workers 2
python -m benchmark.visible_check --out work/visible-exports
python -m benchmark.native_readback --tool /path/to/vc_tifxyz2obj --edits work/visible-exports/*.zip
```

To rebuild from public scans, follow the [benchmark setup](../benchmark/README.md#setup) including the pinned Papyrus Fill version. The fitting step uses a temporary CT cache per case. For the w057 exercise, first [rebuild the transfer meshes and predictions](transfer.md#rebuild-the-full-experiment).

```sh
python -m benchmark.visible_sites work/visible
PYTHONPATH=.:benchmark python -m benchmark.visible_fit work/visible --out work/visible-fits --papyrus-fill
python -m benchmark.visible_replay --build work/visible work/visible-fits --bundle work/visible.npz --workers 2
python -m benchmark.visible_demo --build work/visible_w057.zip --fetch
```

[Source data and licenses](../ATTRIBUTION.md)
