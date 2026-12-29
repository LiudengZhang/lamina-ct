# Lamina · Earlier experiments and detailed setup

[Current project overview](README.md) · [Matched GrowPatch and SurfNet comparison](results/match.md)

**Check a disputed layer, correct the surface and leave a suspected tear open.** [Try the offline editor](REVIEW.md) or [compare three adjacent CT slices](TRIAL.md) directly on GitHub.

Lamina retraces a suspected layer jump or proposes a surface inside a small hole. Start from a **tifxyz** mesh and local **Zarr** CT. Check the proposal against the original surface, adjust up to five depths and export a new mesh. The solver runs on CPU and the editor works offline. Coordinates outside the selected region stay fixed.

**[Try the 893-vertex gap](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_893.zip)** · [Try the harder 1,158-vertex gap](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip) · [Repair your own surface](REPAIR.md) · [December results](DECEMBER.md)

Extract either ZIP and open the HTML in a desktop browser. Turn **Proposal** off to see the input gap. Toggle **Rim only** to compare a geometry-only fill. Follow the same layer through all 17 XY slices, then check the fibers in **Surface**. Each kit includes matching input and candidate tifxyz crops. No install or full scan download is needed.

![PHerc0814 input gaps, rim interpolation, Lamina CT surfaces and corresponding XY placements](results/natural.jpg)

In **Surface**, choose [**Inspect a point**](REVIEW.md) to see two CT sections anywhere on the grid. If a mark disagrees with its neighbors, **Compare without this mark** shows how the sheet would change before you edit it. A [registered ink annotation](CHANNELS.md) can travel with the full-size mesh.

Choose **Leave open** and paint over a doubtful area. Stripes mark excluded vertices. If the cut splits the repair, turn on [**Edit separated regions independently**](PARTIAL.md#edit-separated-regions-independently) to keep a mark from moving the other side. Recheck the green trace on **XY slices**. The [walkthrough](PARTIAL.md) shows how to export the remaining geometry and merge it into a copy of the original unfilled sheet.

| Weak CT signal in the starting fit | Explicitly left open | The edited trace in XY |
|---|---|---|
| ![Signal warning](results/weak.png) | ![Region left open](results/excluded.png) | ![Edited XY slice](results/section.png) |

The [signal hint](results/support.md) marks where to look. It missed three of five serious geometric failures in development. It never deletes vertices on its own. The [native Volume Cartographer converter](results/native.md) read 14 meshes, including four partial edits and two full rejections, with exact float32 XYZ and the expected faces. Local [Zarr window reuse](results/read_cost.md) reduced 12 array reads to one per example with identical editor files.

Both gaps already existed in this PHerc0814 mesh. Neither has a reference inside the hole. **We would leave the upper gap open** until the sheet can be followed through the dark region near z 3174. The two cases are for inspection. The fixed rim appears in gold, the geometry-only trace in pink and the CT proposal in green.

[Is a trace wrong or hard to import? Share the first doubtful slice or blocker.](https://github.com/LiudengZhang/lamina-ct/issues/new?template=field-report.md) A rejection is useful. Please omit private material.

## Where should I look first?

In the [smaller PHerc0814 example](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_893.zip), choose **Surface → Inspect largest disagreement**. The CT fit and the rim-only estimate diverge around row 141, column 1205. Inspect the orange projection against the green curve on both sections. **Locate on XY** takes you to the matching slice. [How the location is chosen and what it misses](benchmark/PRIORITY.md)

![Two sections through a disagreement with the rim-only fit on PHerc0814](results/disagreement.png)

After five marks, a blue hint may suggest rechecking one depth. **Compare without this mark** leaves the actual surface untouched. In 299 trials on 30 previously studied gaps, we displaced one simulated mark by eight voxels. Adding the hint raised correct localization from 146 to 194 trials and wrong-site prompts from five to six. In one case clearing the suggested mark would have increased bad vertices from 15 to 97. [All comparisons and the failed example](benchmark/ALERT.md)

## How much can a single bad mark change?

We displaced one of five simulated marks by 12 voxels in either direction at 30 previously studied locations. The optional **Limit spread of opposing marks** setting reduced the mean fraction of newly bad vertices from **4.89% to 4.26%**. Across 287 eligible perturbations it helped 220 times, tied 64 times and hurt 3 times. Every trial still had errors. Keep checking the CT.

| Question | Result from simulated marks |
|---|---|
| Do five depth checks help? | 57 of 87 gaps met the geometric threshold everywhere before corrections and 75 did afterward. The five sites are excluded from scoring. |
| Can we ask for fewer marks? | A simulated stop rule used 359 instead of 435 requests. With one voxel of noise, one previously clear gap crossed the error threshold. The rule stays out of the editor. |
| Can I trust the new setting by default? | Two gaps on PHerc1447 explain 200 of 209 fewer newly bad vertices in development. On the later 30 clean cases neither method had any bad vertices. The setting stays optional. |

The error threshold includes missed matches and normal errors of at least 61.1 µm. These are comparisons with published surfaces. We have no measured human time savings. [Protocol, failures and per-case data](benchmark/REVIEW.md) · [Editor walkthrough](REVIEW.md)

With [runtime dependencies](requirements.txt) installed, run `python -m benchmark.replay_review --stress` to recompute the 87 reviews and 586 perturbations offline from bundled meshes. No CT download or GPU is needed.

## Eight fresh locations on two scrolls

We copied the larger outline onto intact areas of two previously sampled meshes and hid 1,158 vertices at each new location. [All 56 method results, fixed site list and reproduction](results/eight.md)

| Mean geometry score out of 100 | Papyrus Fill CT | Adaptive | Polish | Blend | Experimental adjustment to Polish |
|---|---:|---:|---:|---:|---:|
| PHerc1447 and PHerc1667, four sites each | 94.77 | 97.43 | 97.77 | 97.83 | 97.78 |

Polish and Blend each outscored Papyrus Fill CT on all eight. Blend uses both Adaptive and Papyrus Fill as inputs. [The experimental adjustment](GATE.md) improved one Polish result and tied seven. These geometry scores cannot establish which real tears to leave open or how much annotation time is saved.

**Replay the eight patches offline** with `python -m benchmark.replay_eight --out work/eight-patches` after installing [the runtime dependencies](requirements.txt). The [690 KiB bundle](examples/eight.npz) includes the input repairs. The command rebuilds the combinations, checks all 56 scores and exports the gaps, proposals and reference meshes as tifxyz. [Rebuild the individual methods from CT](results/eight.md#protocol-and-reproduction) for a full comparison.

![Lowest Adaptive score on each of two scrolls, with reference surface, predictions and matched CT slices](results/eight_hard.jpg)

Shown here are the lowest-scoring Adaptive locations on each chart. The white contour on PHerc1667 marks the weak signal prompt. [See the fourth draw on each chart](results/eight.jpg), where the methods were much closer.

**Separate test with a known surface.** Transferring the smaller outline to 22 previously used regions gave mean geometry scores of 98.47 for Lamina with Polish, 96.80 for a thin plate and 95.66 for Papyrus Fill CT. Papyrus Fill was slightly ahead on the 12 ATLAS cases. [All cases, caveats and reproduction](results/irregular.md)

**Earlier editor users** should [replace the old offline example](results/column.md). Its column view could go black partway through a section. Recheck depth choices that depended on it. [Corrected worked example with five simulated marks](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/PHerc0814.zip) · [Walkthrough](GUIDE.md) · [All 57 simulations](results/guided.md)

## Automatic repair without depth marks

For a new gap, start with the approved rim and a CT crop. Use [one additional CT registration step](POLISH.md) to correct residual shifts, or [combine two existing fills](BLEND.md) when you also have a Papyrus Fill CT proposal on the same grid. Both options leave the original tracer available.

| Automatic method | Mean score on 22 new gaps |
|---|---:|
| Papyrus Fill CT | 94.04 |
| Lamina v1 | 94.86 |
| Adaptive | 96.02 |
| Adaptive with one more CT registration step | 96.27 |
| Arithmetic mean of Adaptive and Papyrus Fill | 95.62 |
| Geometric blend of Adaptive and Papyrus Fill | **96.94** |

All 22 gaps are new locations on 14 previously sampled scans. These scores cover **all 1,600 hidden vertices** per gap. The later methods used the 90 earlier patches for development. Keep these scores separate from the simulated review below.

The additional CT step improved 13 of 22 gaps relative to Adaptive. The blend improved 16 of 22 relative to Papyrus Fill CT, with a median gain of 0.61 points. Much of the mean difference came from PHerc1447. Excluding that scan reduced the mean gain over Papyrus Fill to 0.36 points and placed the blend below a simple average. On the 12 additional ATLAS patches Papyrus Fill scored 98.77 and the blend scored 98.66.

Run `python -m benchmark.replay_pairs` after installing [the Python dependencies](requirements.txt) to reproduce the blend and score all 22 pairs from the bundled meshes. Add `--out repairs` to keep the new tifxyz surfaces. No CT download or Papyrus Fill installation is needed for this step.

[All results and limits](results/auto.md) · [How to reproduce](benchmark/NEW_REGIONS.md) · [66 file round trips](results/auto_cli.csv)

![Best and worst changes for each automatic comparison, showing the same region on the surface and in an XY slice](results/auto.jpg)

Top two rows show the largest gain and loss of the additional CT step relative to Adaptive. Bottom two show the same extremes for the blend relative to Papyrus Fill CT. The thin plate alone scores highest on PHerc1447 region 00. Inspect several axial slices before accepting any fill.

## What five depth corrections can change

A trace sometimes follows a neighboring layer through the middle of a hole. Moving a few vertices independently leaves the surrounding sheet behind. Lamina moves the intervening surface along local normals while keeping the approved rim fixed. The editor updates from five precomputed response fields without rerunning the CT solver. The [timing study](results/edit_cost.md) measures computation separately from drawing and manual review.

We hid 40 × 40 squares in published traces from 15 scroll identifiers held out for this earlier study. Each method was scored at the same 1,595 unqueried vertices. **Simulated** marks came from intersections with the withheld trace, rounded to half a voxel. They represent information a reviewer might provide. They cannot tell us how often a person will recognize the right sheet.

| New panel | Gaps | Papyrus Fill CT | Lamina v1 | Adaptive | Adaptive + 5 simulated checks |
|---|---:|---:|---:|---:|---:|
| PHerc1447, about 1.38 mm | 16 | 83.42 | 84.67 | 87.63 | 92.12 |
| PHerc0814, about 1.92 mm | 15 | 93.02 | 92.92 | 93.19 | 97.46 |
| ATLAS, 13 identifiers | 26 | **97.90** | 95.59 | 95.65 | 97.95 |
| **Mean over 57 gaps** | **57** | **92.55** | **91.82** | **92.75** | **96.18** |

- **With feedback**, 49 gaps improved, seven regressed and one tied relative to Adaptive. Five simulated checks per gap yielded 281 usable depths in 285 requests. Pinning the same responses and rerunning v1 scored 95.64. The median difference between the two ways to apply the marks was only 0.045 points. Fixed grid sites worked about as well as the planner.
- **Without feedback**, Adaptive beat Papyrus Fill in 27 of 57 gaps. It lost 23 of 26 ATLAS comparisons and had five flagged failures overall, compared with four for v1. It remains optional. [Scores, failure counts and controls](results/guided.md)
- **For Papyrus Fill users**, the same editor took existing CT proposals from 92.55 to 94.94 in a follow-up simulation. The 43 gains and 14 losses use sites selected on those proposals. [Paired transfer results](results/external.md)
- **When a mark looks suspect**, the editor suggests one depth to inspect and leaves it unchanged. In a stress test the warning identified the displaced mark in 468 of 494 simulated single-layer errors. It also fired in four of 57 unperturbed cases. [Limits of this test](results/wrong_layer.md)

![Two reconstructions per scroll showing CT surface texture and matched axial slices for four methods beside the reference](results/guide.jpg)

These are the largest and smallest score changes from v1 to the five-check result on each of two scrolls. The worked example is the large gain on PHerc0814. Site 09 on the same scroll scored lower than v1 after review. The three remaining five-check failures on PHerc1447 were sites 05, 08 and 14. The full table includes them all.

### Nine repairs in a continuous field

![Matched surface renders and axial sections on the continuous PHerc1667 development field](results/guide_quilt.jpg)

PHerc1667 spans 8.64 mm across this field. Nine separate gaps cover about 33.15 mm² with shared fixed bands between them. This is a reused development example. Five simulated checks per gap require 45 requests across the field. Papyrus Fill CT, Adaptive and the five-check updates averaged 88.22, 93.31 and 98.11 over these tiles. The lower panels show the central tile at level-two z = 5026. [Field construction](benchmark/QUILT.md) · [Development scores](results/guided.md)

## Initial v1 study

The original solver remains the default. The following measurements use all 1,600 target vertices per gap. These two scrolls informed later development and are excluded from the 57 new cases.

**Where it helped.** On 24 deliberately hidden squares in two public Herculaneum surfaces, Lamina recovered the published geometry more closely than Papyrus Fill in CT mode on **17 of 24** sites. Mean surface scores were **85.42 vs 81.11** out of 100. This initial comparison used enclosed gaps about 1.9 mm across. Open edges remain experimental.

[Try it](#try-it-on-pherc0139) · [Use your own mesh](#use-your-own-mesh) · [All 24 comparisons](results/summary.md) · [Reproduce the experiments](benchmark/README.md)

![Surface texture of the published trace and two reconstructions, with a matched axial section through the centre repair](results/quilt.svg)

**One continuous field on PHerc1667.** Gold boxes mark nine separately hidden squares. The fixed bands between them are shared. In the centre tile's XY section, compare the pink prediction with the cyan reference and the yellow fixed rim. This separate test covers an 8.64 mm field with 33.15 mm² of hidden surface. Lamina scored 92.82 vs 88.21 on average, with seven gains and two losses. [Inspect the field and export all three meshes](benchmark/QUILT.md).

## Try it on PHerc0139

Use Python 3.11 or newer. In a source archive, start inside the project directory and skip the first two commands. To download a fresh copy from GitHub, run

```sh
git clone https://github.com/LiudengZhang/lamina-ct.git
cd lamina-ct
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python demo.py --case hole_1.9mm
```

For the interactive version add `--review` to the last command and open `demo_output/hole_1.9mm/review.html`. The default command runs v1.

The demo downloads the approved mesh, masks and 150 MiB of [public CT data](ATTRIBUTION.md). It verifies the inputs, repairs 1,600 vertices and checks that all other coordinates stayed fixed. The hidden reference is never downloaded by the demo. It prints the exact command for the saved CT crop.

1. Open `demo_output/hole_1.9mm/result.tifxyz` in VC3D against PHerc0139 volume `20250728140407` at 9.362 µm. The XYZ coordinates are global.
2. Compare the original `sheet.tifxyz` with the result in several consecutive XY sections. Start at the rim and follow the same papyrus layer through the repair. Check the surface render for interrupted fibers.
3. If a trace crosses a neighboring layer, supply a verified pin or reduce the target. Review each proposal before integrating it into a working segmentation.

For a one-sided example, run `python demo.py --case extension_1.9mm` (160 MiB). To repeat either download, use a new directory with `--work`.

## Use your own mesh

Choose a local region with approximately 9–10 µm isotropic CT voxels and about five CT voxels per mesh step. The strongest test used a 15-cell approved rim around a 40 × 40 target. Make two binary single-channel PNGs with the same rows and columns as the coordinate TIFFs. White means selected. Use a small, connected rim with verified coordinates in `known.png` and the missing vertices in `area.png`. The masks must be disjoint. Leave unrelated cells black in both.

```sh
python -m lamina --sheet input.tifxyz --known known.png --solve area.png \
  --volume scan.zarr/0 --out proposal.tifxyz
```

- **Coordinates.** Input and output meshes contain `meta.json` with two scale values and `x.tif`, `y.tif`, `z.tif` in level-zero XYZ voxels. An optional uint8 `mask.tif` uses 255 for valid cells. Only approved coordinates enter the solve. The output keeps every coordinate outside the target and never overwrites an existing directory.
- **CT.** Point to the numeric ZYX array inside a local Zarr v2 or OME-Zarr store. Use `--volume scan.zarr/2 --level 2` for a 2× mean-pooled pyramid whose level 2 has the desired pitch. This applies the voxel-centre transform `(XYZ − 1.5) / 4` and reverses it on export. For a crop, add `--origin X Y Z` in the selected level's voxels. Leave generous CT margins. Missing Zarr chunks may appear as zero signal.
- **Pins.** Add `--pins pins.csv` for verified points inside the target. The header is `row,col,x,y,z`. Grid indices start at zero. X, Y and Z are full-resolution coordinates. A pinned vertex becomes fixed.
- **Review.** Treat the output as a proposal. Ambiguous or masked CT can produce smooth but incorrect traces. A valid output mask indicates a coordinate was written. Check the layer assignment manually.

## What changed in the solver

A smooth extrapolation can cut through a curved sheet. A local intensity maximum can also belong to the next winding. [Lamina](lamina/flow.py) estimates how far the image pattern moves between neighboring mesh vertices and combines those relative measurements across the whole patch.

1. Fit a minimum-bending surface to the fixed coordinates. Sample CT profiles along its normals.
2. Compare the Fourier phases of adjacent profiles at three periods. Integrate the weighted offsets with a sparse curvature penalty and a fixed boundary. Repeat with progressively narrower windows.
3. At fine scales, align profiles with a template pooled from the approved rim. A separate tangential update limits changes in mesh spacing. Long unsupported extensions use overlapping bands before joint refinement.

The v1 parameters are fixed across scrolls. There are no training data, pseudo-labels or checkpoints. The [solver digest](results/frozen.sha256) identifies the implementation used for the experiments.

## Evidence and limits

The tests hide regions of existing traces in real CT. The score measures agreement with those traces. It cannot establish newly readable text, physical tear recovery or correct topology everywhere.

| Enclosed gaps | Sites | Thin plate | Papyrus Fill CT | Lamina | Lamina wins vs PF |
|---|---:|---:|---:|---:|---:|
| PHerc0841 w00 | 12 | 74.33 | 78.89 | 82.11 | 7 |
| PHerc1667 w030 | 12 | 68.57 | 83.33 | 88.73 | 10 |
| **Both sheets** | **24** | **71.45** | **81.11** | **85.42** | **17** |

Each site has equal weight. The median paired gain was 2.93 points. Four Lamina proposals, seven Papyrus Fill proposals and 16 thin plates had over 10% of the target uncovered or beyond half the nominal layer spacing. We retained all flagged proposals. Excluding the two sites with zero CT samples at reference vertices reduced the mean gain to 2.76 points. [Full results and sensitivity checks](results/summary.md) · [Input selection](benchmark/HOLES.md).

![Paired scores by scroll and site in fixed case order](results/paired.svg)

**Where it helps and where it fails.** Below are the largest gain and loss on each scroll among windows without zero-valued CT samples at reference vertices. Compare each texture with the published mesh. The error maps zoom in on the hidden square. Bright areas show large normal errors and cyan marks missing coverage. The matched XY views use the same four sites in the same order.

![Paired surface renders with normal-error maps for four sites](results/surface.svg)

![The same four sites on axial CT sections](results/hole_xy.svg)

**Why focus on holes?** We developed Lamina on seven PHerc0139 and PHerc0211 examples (89.82 vs 82.42). In the next ten cases on PHerc0841 and PHerc1667, mixing six extensions and four holes, the advantage disappeared (67.26 vs 67.44). The average fraction uncovered or beyond cutoff rose to 21.27% vs 17.96%. In particular, long unsupported traces can drift on PHerc0841. We chose the enclosed-gap question after seeing those results, then fixed the solver and drew 24 new non-overlapping windows on those same two windings. These windows test new areas of previously examined scrolls. The nine adjacent repairs above are a separate illustration.

[Four-scroll XY comparison](results/xy.svg) · [All initial measurements](results/cases.csv) · [Independent reproduction and scoring](benchmark/README.md)

**Scoring.** Following [RectoLocalScrollSolvers](https://github.com/nestorvfx/RectoLocalScrollSolvers), a hidden reference point gets full credit within two voxels of normal error, decreasing linearly to zero at half the specified spacing. Points without a nearby triangle or with over three voxels of lateral residual earn zero. We used 122.2 µm as the nominal spacing for the new cases. This is a geometric score on a 0–100 scale. It is not a percentage of correctly read letters.

## Credits and feedback

[MIT](LICENSE) covers the software. [Vesuvius Challenge data and derived images](ATTRIBUTION.md) retain CC BY-NC 4.0. Thanks to the Vesuvius Challenge team, the authors of RectoLocalScrollSolvers and [Papyrus Fill](https://github.com/bullardji/papyrus-fill).

If a repair jumps layers, please [report the case](https://github.com/LiudengZhang/lamina-ct/issues) with the public volume ID, pyramid level, mask dimensions and an XY section. Include only data you can share.
