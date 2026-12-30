# Lamina · December 2026 update

**Repair a gap without retracing the whole sheet.** A surface that crosses into the next winding can mix two layers in the flattened image. Lamina starts with the approved rim of a small hole and a local CT crop. It returns a new tifxyz mesh and keeps every vertex outside the hole fixed. If another tool has already filled the gap, an annotator can open that proposal directly and adjust it against the CT.

[Open the walkthrough](GUIDE.md) · [Download the offline demo](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/PHerc0814.zip) · [See both gains and losses](results/auto.md)

## Repair from scattered patches

[Span a 160 × 160 square](EXTEND.md#span-a-large-square) using the remaining patches or two opposite strips. No additional marks are needed. On [eight matched tasks at five previously studied PHerc0139 centers](results/context.md), the CPU repair passed all eight, including both failures of the published GrowPatch → SurfNet pipeline. That pipeline scored higher twice. Across two further sites, both tasks passed on PHerc1667 and both failed on PHerc1447. All 12 exported surfaces passed [native readback](results/context_native.log).

[Compare two fits from the same input](results/span_stiff.md). At two later sites the default failed all four tasks. Doubling the bending penalty brought one PHerc1447 patch below the 10% threshold. Both PHerc1667 tasks still failed badly. Preview now checks the approved points for zero CT readings before fitting when a scan is supplied.

[What if the scan is partly masked?](results/span_sparse.md) On the two failed PHerc1667 layouts above, the optional zero-aware fit fixed 9,676 bad cells and introduced 1,958. Both still failed. Artificial clipping sometimes made it worse, so keep the original when the layer cannot be verified.

[Check one depth on a completed span](EXTEND.md#check-one-depth-on-a-large-span). In nine development tasks a simulated mark brought one of three failures below the threshold and lost none of six passes. At two further locations [both orientations failed at each site](results/span_mark.md). Three suggested sites had no reference crossing in view.

[Follow the layer beyond the original depth view](EXTEND.md#when-the-sheet-leaves-the-depth-view). One additional development failure passed with a simulated depth outside ±16. [Three later locations](results/span_wide.md) showed no extra rescues at the simulated reference depths. A wrong mark can still move hundreds of cells. [Retry a creased edit](results/span_guard.md) at the same signed depth. On one failed PHerc1667 span this removed six new sharp bends. The span still failed. [Try the same mark with two spreads](SPREAD.md). On 21 previously inspected fits, CT-dependent spread [corrected more points but introduced 15 additional errors](results/span_spread.md) at the simulated reference readings. No extra fit passed. At [one further location](results/span_spread.md#one-new-pherc1667-location), the vertical edit fixed 405 queries instead of 230 with no new severe errors. The horizontal probe had no crossing in range.

## Continue from one side

[Run the new CPU extension command](EXTEND.md) with one approved strip and no enclosing rim. It can find an uneven boundary, preserve the existing trace inside the square and write only to a copy. On a [real PHerc0814 edge](EXTEND.md#a-real-boundary-on-pherc0814) it proposed 1,550 new coordinates and preserved all 292,816 other entries. The original scan has no ground truth there.

[Bridge a gap between two approved strips](EXTEND.md#bridge-two-strips) on the same grid without typing individual coordinates. On four new masked windows, the CT bridge passed two of three failures of a thin plate given the same strips, with no loss of the one pass. One geometric recovery included all-zero CT profiles and remains uncertain. All four pilot windows still failed. [See identical CT sections, all errors and the cost of a misplaced strip](results/edge_span.md).

[Check the join from both ends](results/bridge_drift.md) without another mark. On eight further windows the optional correction reduced large errors or misses from 2,400 to 1,844 at full output size. Five windows improved, two tied and one worsened. Both versions failed the same window. The CLI can also export CT sections at the proposed surface. A misplaced far strip remains unsafe even when no warning appears.

[Use neighboring CT lines](results/cross_bridge.md) when a bend runs diagonally across the gap. This optional step recovered one earlier failure. At twelve more locations it fixed 428 large errors or misses and introduced 186. The same three windows still failed. [Open both fits in VC](EXTEND.md#compare-neighboring-lines) before accepting a correction.

[Check one depth in two planes](EXTEND.md#check-one-depth-on-a-fitted-bridge) on an existing bridge. In twelve further simulated gaps, one simulated depth recovered one of eight failures and lost none of four passes. Six windows had no usable answer. [Compare a recovery and a costly edit](results/bridge_mark.md).

[One verified point can guide an extension](EXTEND.md#add-verified-points-at-the-far-edge). The command now fits an isolated point and the approved strip together. Across four new windows on PHerc1447 and PHerc1667, we tried two single-point positions per window. With identical simulated XYZ inputs, failures fell from seven to three and mean solver CPU time fell from 6.35 to 2.31 seconds. [See all eight trials, including where errors increased](results/edge_offset.md). These trials use extra information. [Earlier three-point experiments and corrected stress results](results/edge_pins.md) are reported separately.

[![Extension from one approved strip. The winding bends away from a thin plate on PHerc0139.](results/edges.jpg)](results/edges.md)

We ran Lamina on [all 13 small side extensions in the published subset](results/edges.md). Its worst large-error or missing fraction was 6.72%, below the 10% failure threshold. It passed the 11 standalone SurfNet failures and the one failure shared by GrowPatch and the combined path. The other methods use published measurements. The 13 tasks share eight centers. Five centers overlap earlier hole tests. On the seven tasks at the remaining three centers, GrowPatch averaged 89.63 and Lamina 87.05. [Inspect the largest loss](results/edges.md#when-another-method-works-better).

## Repair a larger hole

[Run the 160 × 160 example](results/large.md#inspect-a-repair). The new `--large` option groups CT reads by location, then applies half a registration step. It writes a separate mesh for inspection in a CT viewer. The small-hole default and offline editor are unchanged.

On the nine published 160-cell ring tasks at seven PHerc0139 centers, the CPU fit passed three failures of GrowPatch and five of standalone SurfNet, with zero regressions by the 10% rule. GrowPatch → SurfNet had **zero failures** and a slightly higher task mean score. The [comparison and failure maps](results/large.md) separate repeated locations, additional draws and point-level losses. All large holes are simulated masks on real CT. On eight additional positions across three scrolls, the half step passed seven. [Inspect the PHerc1667 failure](results/large.md#inspect-the-failed-location-before-reading-ct) and its new mesh warning before running a fit.

## Repair two failed traces yourself

[Open w058](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/depth_w058.zip) in a browser and select **Apply simulated marks**. One reference-derived depth corrects 561 large errors in this example. [Score the downloaded tifxyz](results/transfer.md) against the hidden surface. [On w057](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/depth_w057.zip) the same exercise exposes a problem. The scan is black where the answer would be needed.

**Limit this mark’s reach** lets a reviewer test a smaller correction before saving. Across [170 deliberate ±8 voxel perturbations](results/one_mark.md), the option recovered 7 of 28 failing edits and caused 1 new failure among 142 passes. The effect depends on direction. With accurate depths a local edit sometimes leaves more errors, so it stays optional. The editor now flags black sections and counts the vertices moved by a single mark. All measurements use simulated marks. Human time savings remain unmeasured.

[Try the alternative sites on w057](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/visible_w057.zip). At two simulated answers the large-error count dropped from 942 to 598 compared with skipping dark sites in the original layout. In [12 new windows on PHerc1447 and PHerc1667](results/visible.md) two requests per hole produced 23 usable answers out of 24, up from 21. Both layouts still failed on the same two holes. We kept the original order by default.

On the [12 small holes from the SurfNet comparison](results/match.md), default CPU repair scored 95.61 against published means of 82.28 for GrowPatch and 96.00 for standalone SurfNet. It passed both GrowPatch failures with zero new failures. Both recovered locations overlap prior development. SurfNet passed all twelve. The optional fast path reduced total solver CPU time by 22% with identical coordinates. [Reproduce 84 native mesh conversions](results/match_native.log) or [see the separate PHerc0211 run](results/match_0211.md).

## Two checks before export

**Before editing**, [open the 893-vertex PHerc0814 example](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_893.zip). Choose **Surface → Inspect largest disagreement**. Compare the CT fit against the orange rim-only depth in two sections, then locate the point on the scanner slice. This [inspection shortcut](benchmark/PRIORITY.md) can miss a layer jump. Both original holes lack ground truth.

[![Scan and surface evidence for a disagreement in the starting fit](results/disagreement.png)](REVIEW.md)

**After editing**, compare the surface with and without a disputed mark. We displaced one simulated mark by eight voxels in 299 trials on 30 later patches. With the extra hint the editor identified the displaced mark in 194 trials, up from 146. Wrong-site prompts rose from five to six. Clearing a suggested mark sometimes worsened the mesh, so the editor leaves that choice to the reviewer. [Reproduce the simulated warnings and both versions of the surface](benchmark/ALERT.md)

## Check the effect of one mark

The [offline editor](REVIEW.md) can now probe between marks, show a second trace with one disputed mark left out, and record optional local review time. A [full-sheet export](CHANNELS.md) can preserve an existing grid-aligned ink annotation. This does not establish whether the label remains correct after moving a vertex.

With five simulated marks and one deliberately displaced by 12 voxels, an optional correction reduced the fraction of newly bad vertices from 4.89% to 4.26% on average across 30 gaps. All 287 eligible trials retained some errors. [Recompute all cases and inspect the exceptions](benchmark/REVIEW.md). Human time savings are unmeasured.

## Keep a tear open

The [offline editor](PARTIAL.md) now lets a reviewer exclude a doubtful area, inspect the changed trace on CT and merge only the retained geometry into a copy of the original sheet. The [official native converter](results/native.md) preserved float32 coordinates and left incomplete quads open in 14 small tests. The [weak signal prompt](results/support.md) caught two of five serious geometric failures in development. It has no authority to accept or reject a repair.

A depth correction could still move the far side of an open strip. The reviewer can now [edit the two sides independently](PARTIAL.md#edit-separated-regions-independently). In four simulated strokes on the two PHerc0814 gaps, the number of opposite-side vertex movements over two voxels fell from 506 to zero. The marked side kept the same correction and the same vertices were retained. These are repeated edits on real proposals. The strokes and depth changes were imposed. [Replay all 178 checks](benchmark/ISOLATION.md) with `python -m benchmark.isolation` after setup.

[![PHerc1447 and PHerc1667, reference geometry and competing surface fits with matching XY sections](results/eight_hard.jpg)](results/eight.md)

The [eight new trials](results/eight.md) use the larger gap outline at fresh locations on two previously sampled scrolls. Blend scored 97.83, Polish 97.77 and Papyrus Fill CT 94.77. An [experimental adjustment](GATE.md) added only 0.011 points over Polish. The standard defaults remain unchanged.

The [offline eight-region replay](results/eight.md#quick-replay-without-ct) needs only the normal Lamina dependencies. It rebuilds the combinations and exports all patches. The full benchmark also includes the CT solvers.

## Check a disputed trace

[Compare two traces without downloading anything](TRIAL.md) or [start with your own mesh](REPAIR.md). Select one existing hole or point to a suspected layer jump in level-zero XYZ. Inspect consecutive CT planes, switch between the original and the new trace, adjust depths and keep the result on a separate copy.

On an auto-grown PHerc0814 mesh, two original holes met the boundary requirements and three were skipped. Both candidates preserved every coordinate outside their respective holes. Neither has a reference inside. We would leave the 1,158-vertex gap open pending a wider inspection. [Fibers and matched XY views](results/natural.jpg) · [Smaller offline kit](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_893.zip) · [Harder case](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip)

The [irregular outline test](results/irregular.md) used the shape of the 893-vertex gap at 22 already tested locations. With a CT registration step, Lamina scored 98.47 versus 95.66 for Papyrus Fill CT. The mean advantage fell from 2.81 to 0.71 points after excluding PHerc1447. The two real gaps did not enter these scores.

An [editor fix with before and after screenshots](results/column.md) restores the full column reslice. Replace older downloaded examples and recheck any manual decisions based on that view. We have tested local export and merge in Chromium. We have no independent annotation team results yet.

## Try one correction

Unzip the demo, open `Lamina_PHerc0814.html` and select **3**. Follow the same layer from the gold rim in both sections. Click **Apply simulated marks** and compare the surface using **Original texture**. At site 3 the example moves seven voxels along the negative normal. Try clearing that site and putting it back. **Download tifxyz** exports the revised patch and an edit record. The [merge command](GUIDE.md#put-a-reviewed-patch-back-into-a-complete-surface) applies the record to the full starting surface.

This example was selected for a visible change. Its score rose from 83.51 to 98.06 with five simulated responses. The [complete comparison](results/guided.md) includes the seven cases that got worse.

## What changed since the first submission

- [V2](https://github.com/LiudengZhang/lamina-ct/commit/eb517af6a8d1c4b78e9737c0f14911d56ffcab67) adds a CPU tracer that adapts to the rim and an offline editor. A depth correction moves nearby vertices with it. A [warning](results/wrong_layer.md) suggests rechecking a mark that disagrees with the others. It leaves the decision to the reviewer. The editor also [works on Papyrus Fill proposals](results/external.md).
- [V2.1](https://github.com/LiudengZhang/lamina-ct/commit/9a0e60d553d7c348c9df2461893eac08df87c531) adds two optional automatic repairs. With one CT crop, [Polish](POLISH.md) estimates residual shifts between neighboring profiles. With two registered proposals, [Blend](BLEND.md) weights them by how sharply the surfaces bend relative to the rim. Neither path requires training or a GPU.

## Replay all 22 blends on CPU

From the root of a [source checkout](https://github.com/LiudengZhang/lamina-ct/archive/refs/heads/main.zip) with Python 3.11 or newer, run

```sh
python -m pip install -r requirements.txt
python -m benchmark.replay_pairs --out repairs
```

Choose a new directory for `--out` or omit the option to discard the meshes after scoring. The [4 MiB data pack](examples/paired.zip) contains two completed proposals for every gap. The command rebuilds each blend, checks the fixed coordinates, then reads the reference surfaces to score the two inputs, their arithmetic mean and the blend. It needs no network after setup. [Rebuilding the input proposals from CT](benchmark/NEW_REGIONS.md) is a separate experiment.

| Geometry score out of 100 | Papyrus Fill CT | Adaptive | Arithmetic mean | Blend |
|---|---:|---:|---:|---:|
| Mean over 22 new gaps | 94.04 | 96.02 | 95.62 | **96.94** |
| Largest gain over Papyrus Fill · PHerc1447, region 00 | 76.64 | 92.68 | 84.64 | **97.15** |
| Largest loss against Papyrus Fill · PHerc0483A, region 2 | **99.90** | 97.83 | 99.12 | 97.82 |

**Automatic repair.** After development on 90 patches, we fixed [the methods and regions](benchmark/AUTO_PROTOCOL.md) and tested 22 new locations on 14 previously sampled scans. All methods used the same rim, no depth marks and all 1,600 hidden vertices. Polish raised Adaptive's mean from 96.02 to 96.27 and improved 13 cases. Blend beat Papyrus Fill on 16 cases. Much of its mean gain came from PHerc1447. Removing that scan leaves a 0.36-point gain over Papyrus Fill and puts Blend below simple averaging. Even on PHerc1447 region 00, a thin plate alone scored 99.89. [All methods and CT comparisons](results/auto.md)

**Simulated review.** A separate, earlier study covered 57 gaps on PHerc1447, PHerc0814 and 13 ATLAS-15k identifiers. Up to five responses from the hidden trace raised Adaptive's mean from 92.75 to 96.18 on the other 1,595 vertices. Forty-nine cases improved, seven declined and one tied. These patches entered later automatic development. [Simulation protocol](benchmark/GUIDED.md) · [Results by scroll](results/guided.md#by-scroll)

Both studies measure recovery of published geometry in enclosed gaps. Human review speed, correct layer selection by annotators and gains in readable ink remain open questions. Inspect consecutive CT slices before accepting a repair.

[Original v1 study on PHerc0841 and PHerc1667](results/summary.md) · [Data sources and licenses](ATTRIBUTION.md) · [MIT software](LICENSE)
