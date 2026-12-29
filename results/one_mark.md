# How far should one depth correction move a sheet?

A mark fixes one depth. The editor also moves nearby vertices to keep the surface smooth. A misplaced mark can move a large area onto the next layer. **Limit this mark’s reach** lets the reviewer compare a more local correction at the same depth. It starts off.

[Practice on w058](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/depth_w058.zip) · [Check the black region on w057](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/depth_w057.zip) · [Review your own scan](../REVIEW.md)

## Try both options

Open the extracted HTML file locally. Follow the section from the fixed rim before placing a mark. If you cannot follow the sheet, leave the point unmarked. The **Apply simulated marks** button supplies a single reference-derived depth for this exercise. Toggle **Limit this mark’s reach** and look at the change in both sections. The live count measures other retained target vertices displaced more than two selected-level voxels from the initial fit. It cannot tell which moves are correct.

| Simulated edit on PHerc0139 | Other vertices moved >2 voxels | Large errors corrected | Introduced | Remaining |
|---|---:|---:|---:|---:|
| w058 site 1 · −4 voxels | 1,029 | 561 | 0 | 387 |
| w058 · same depth, limited | 604 | 374 | 0 | 574 |
| w057 site 1 · +9.5 voxels | 2,484 | 964 | 158 | 304 |
| w057 · same depth, limited | 1,487 | 662 | 24 | 472 |

Here site 1 is the first proposed mark in each kit. We score 6,395 vertices after excluding all five candidate marks. On w057, limiting propagation prevents 134 new large errors but leaves 168 more in total. On w058, the unrestricted fit corrects more and creates none. [Score the downloaded patches yourself](transfer.md#try-either-failure-offline).

![w057. The editor warns about the black interval and reports how far the limited correction reaches.](one_mark.png)

**Can anyone see the right depth?** The scan is masked. At w057 the preview is black around both the initial and reference depths at sites 1, 2 and 5. Those are the only three single marks that take the standard repair below the failure threshold. At site 3 a reference-based correction actually creates 188 errors and fixes only 11. No visible site on this example demonstrates a one-mark recovery. At w058 all five sites have some display signal. Three independently bring the standard repair inside the threshold. [All ten placements](match_visibility.csv)

The warning checks the stored grayscale values from the floor of depth − 2 to the ceiling of depth + 2, inclusive. Contrast clipping can produce black. The warning cannot diagnose missing papyrus or identify the correct layer. A shortcut opens another unmarked site with nonblack samples **in inspection mode**. The shortcut does not change any mark or recommend a depth.

## Stress test on 87 earlier gaps

We reused [87 masked repairs](../benchmark/REVIEW.md), selected the existing first site without reference access, and then simulated a half-voxel depth from the held-out surface. One case had no reference crossing in range. Two of the remaining 172 large perturbations exceeded the editor's ±16 range. The [435-row ledger](other_radius.csv) includes these seven unavailable case and offset combinations. Each row below compares identical sites and depths, including both signs when eligible.

| Perturbation of first depth | Paired trials | Failures, standard → limited | New large errors, standard → limited | Total large errors, standard → limited |
|---|---:|---:|---:|---:|
| No added offset | 86 | 2 → 2 | 169 → 140 | 1,408 → 1,414 |
| ±1 voxel | 172 | 5 → 5 | 398 → 324 | 2,853 → 2,848 |
| ±8 voxels | 170 | 28 → 22 | 13,895 → 11,726 | 16,107 → 14,002 |

A trial fails if more than 10% of its scored vertices have no match or an absolute normal error at least half the local winding spacing. Added errors are relative to the unedited Adaptive mesh. In the ±8 trials **7 of 28 failures recovered and 1 of 142 passes failed**. Direction matters. At +8 voxels failures fell from 19 to 12 in 85 trials. At −8 they rose from 9 to 10 in 85. On PHerc1447 hole 12 a simulated depth of +10 became +2 and the limited correction left 162 large errors instead of 154 among 1,595.

Pooled match coverage on these 170 trials was 99.21% → 99.26%. The worst fraction missing or past the distance cutoff was 28.53% → 27.40%. Averaging added-error percentages within each gap and then across gaps gives 5.17% → 4.36%. Each sign is a repeated test on an existing gap. The offsets are deliberate stresses. They provide no estimate of how often a person would make this mistake.

## Which five sites?

We also revisited the [12 later PHerc0139 windows](transfer.md), starting from the same half-step proposal. We compared the planner with the center and four sites 20 chart cells left, right, above and below. To keep the scoring region identical, every method excludes the **union** of both five-site sets. This leaves 76,687 vertices and 2,904 starting large errors, a different denominator from the five-site exclusion in the original study.

| Policy with simulated reference responses | Mean score | Fixed | Added | Remaining | Worst fraction |
|---|---:|---:|---:|---:|---:|
| First planned mark | 93.64 | 2,020 | 160 | 1,044 | 6.06% |
| First planned mark, limited | 93.02 | 1,364 | 24 | 1,564 | 8.98% |
| Center alone | 93.78 | 2,125 | 260 | 1,039 | 5.71% |
| Five planned sites | 95.65 | 2,507 | 172 | 569 | 3.04% |
| Center and four arms | 96.05 | 2,677 | 187 | 414 | 3.62% |

All five policies recovered the two failing windows with no new failures and full coverage. With one seeded ±1 perturbation per response, the five planned sites left 473 large errors versus 534 for the cross. The limited first mark lost one of two recoveries under that perturbation. The cross stays experimental. No case-by-case choice was made.

For ±8 on the first response, both layouts were eligible for 23 paired trials. We excluded the +8 sign on w057 site 02 for both. The first planned mark added 8,847 errors, falling to 5,308 when limited. New failures among 20 starting passes fell from three to one. Both recovered one of the three initially failed trials. With four additional reference depths the ordinary planner brought all 23 inside the threshold, adding 2,664 errors. [All 282 paired observations](match_budget.csv)

## Replay and implementation

The single-mark field is multiplied by a Gaussian with a fixed standard deviation of 20 mesh cells. This preserves the depth at the pin and the approved rim. Adding a second mark turns the option off. Undo restores the previous setting. Existing component isolation acts before tapering. The ZIP records `local20-v1` and identifies the matching panel. Use the current merger for these exports. Historical ordinary edits retain their original behavior.

From the repository root after installing the [dependencies](../requirements.txt), use these offline checks. The last command also requires the [12 sets of arrays and predictions](transfer.md#rebuild-the-full-experiment).

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.match_visibility
python -m benchmark.other_radius
python -m benchmark.match_budget work/fresh work/estimates
```

With Playwright and Chromium installed, run `python -m benchmark.visibility_check` or supply `--chromium /path/to/chromium`. The [offline browser check](one_mark_browser.log) scores each of the ten placements both ways. It compares limited browser exports against the Python merge vertex by vertex and checks undo and read-only inspection. The [native converter](native.md) also read the standard, limited and reset exports for both worked examples with [exact float32 coordinates](one_mark_native.log). [Source data and licenses](../ATTRIBUTION.md)

## Existing holes on PHerc0814

Follow the [field setup](../TRIAL.md#locate-and-reproduce) to prepare the two public gaps. We applied a controlled +6 voxel shift at site 1, with the limit on. On the 893- and 1,158-vertex holes it moved 218 and 268 other targets by more than two voxels. Each exported patch matched both full-sheet merge paths exactly. All coordinates outside each crop stayed fixed. Both patches also passed the [native conversion check](one_mark_native.log). The original holes contain no reference geometry, so this verifies the workflow only.

```sh
python -m benchmark.visibility_check --field work/natural --out work/limited
python benchmark/native_readback.py --tool /path/to/vc_tifxyz2obj --edits work/limited/*.zip
```
