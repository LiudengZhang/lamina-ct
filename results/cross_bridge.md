# Follow a bend across neighboring CT lines

**One recovered development window, no additional recoveries on the next twelve.** The optional `--cross-bridge` step uses CT evidence across rows as well as along each row. Compared with [balancing alone](bridge_drift.md), it fixed 428 large errors or misses and introduced 186 on the next twelve windows. Eight improved, one tied and three worsened. Both methods failed the same three.

[Try both meshes offline](../EXTEND.md#compare-neighboring-lines) · [200 paired trials](cross_bridge.csv) · [Frozen locations](../benchmark/cross_bridge.json) · [Live checks](cross_cli.log) · [VC readback](cross_native.log)

![Two methods on the same CT profiles. Orange shows balance, green adds the transverse step.](cross_ct.png)

**Top, PHerc1447 window 10.** In development the large error count dropped from 798 to 565. The largest connected error shrank from 798 to 349. The trace still misses the blue reference through much of the middle. Passing the aggregate threshold does not make this part safe to read.

**Bottom, PHerc1667 window 19.** This additional window lost ten previously good positions and fixed none. Both displays use the initial proposal's normals and the same CT samples within each pair. We selected the line with the most changed error classifications after scoring. Dashed blue shows the nearest intersection with the withheld mesh within ±16 voxels.

![All twelve new locations with identical masks before and after. Orange marks introduced errors.](cross_maps.png)

## What changed

A bridge has 40 known columns on one side and eight on the other, registered in the same chart. A sloping patch can drift between adjacent rows even when each line ends in the right place. Starting with the original fit, we measure short-period phase shifts (5, 6 and 7 voxels, Gaussian width 12) on horizontal and vertical edges. A least-squares solve integrates them into a displacement field. Sine and cosine transforms hold the two strips fixed and leave lateral boundaries free.

We repeat the integration using local intensity gradients. Where the estimates disagree, the second estimate reduces the gain of the first. The gain is at most one half. We add at most 1.5 selected-level voxels along the original normal to the balanced correction. This extra step can move points where the two along-row estimates disagreed. All variants keep the input strips unchanged and output all 6,400 vertices without marks or skips.

We explored periods, gain, smoothing and agreement on the 28 previously inspected windows. We fixed the method and drew 12 further windows on the same two scans before testing, using seeds 2026123001–2026123003 and the [prior exclusions](../benchmark/side_transfer.py). These are simulated blanks on real surfaces. The masks and input access differ from the published one-sided tasks below.

## Identical inputs on each pair

A missing match or a normal error of at least half the winding spacing counts against the fit. More than 640 such vertices fails. The same [evaluation domain](edge_span.md#paired-results) excludes extra triangles from the far strip. Coverage counts finite matches. Worst is the highest error fraction in one window. Cluster counts the largest four-connected error. The score is a local geometry measure.

| Windows | Version | Failed | Large or missing | Coverage | Worst | Cluster | Mean score |
|---|---|---:|---:|---:|---:|---:|---:|
| Earlier 0–13 | Balance | 9/28 | 15,500 | 97.04% | 33.38% | 2,135 | 78.81 |
| | Cross | 8/28 | 14,350 | 96.97% | 30.77% | 1,813 | 79.63 |
| Additional 14–19 | Balance | 3/12 | 8,273 | 92.72% | 61.12% | 3,180 | 79.50 |
| | Cross | 3/12 | 8,031 | 92.78% | 61.00% | 3,175 | 80.38 |

The earlier group recovered 1/9 and lost 0/19, with 2,239 fixes and 1,089 new errors. Eight counts rose. Missing matches increased from 5,296 to 5,438. The additional group recovered 0/3 and lost 0/9. Missing matches fell from 5,589 to 5,542. PHerc1667 window 16 alone had 2,883 misses and 2,624 all-zero output profiles. Window 14 had two sharply bent quads despite passing. Keep both under review.

Mean initial solver CPU time was 2.41 s on earlier and 2.47 s on additional locations excluding CT reads. The extra field took 25 and 17 ms respectively with profiles in memory. These figures exclude common balancing, signal checks, file handling and human review.

## What if the opposite strip is misplaced?

We displaced the entire far strip along its own normals in selected-level voxels. Each row reuses the group's locations. Both methods keep the displaced strip fixed.

| Windows | Shift | Failed before → after | Rescued | Lost | Fixed / added | Coverage before → after | Worst before → after |
|---|---:|---:|---:|---:|---:|---:|---:|
| Earlier | −1 | 10 → 9 | 1/10 | 0/18 | 2,203 / 1,049 | 97.02 → 96.93% | 28.17 → 25.27% |
| | +1 | 9 → 8 | 1/9 | 0/19 | 2,303 / 1,197 | 96.93 → 96.86% | 38.19 → 35.38% |
| | −8 | 26 → 25 | 1/26 | 0/2 | 4,780 / 3,837 | 95.38 → 95.04% | 51.70 → 48.34% |
| | +8 | 24 → 24 | 1/24 | 1/4 | 3,008 / 3,015 | 94.20 → 94.02% | 67.36 → 71.09% |
| Additional | −1 | 3 → 3 | 0/3 | 0/9 | 433 / 178 | 92.73 → 92.82% | 60.55 → 60.36% |
| | +1 | 4 → 4 | 0/4 | 0/8 | 479 / 195 | 92.66 → 92.73% | 62.48 → 62.52% |
| | −8 | 10 → 10 | 0/10 | 0/2 | 1,469 / 1,259 | 92.08 → 91.88% | 60.27 → 55.52% |
| | +8 | 10 → 10 | 0/10 | 0/2 | 1,158 / 1,332 | 90.67 → 90.63% | 71.31 → 71.34% |

At +8 the development loss was PHerc1447 window 2 (584 → 684). On the additional windows +8 added 174 net errors. At +1 the number of sharply bent quads on PHerc1667 window 14 rose from three to five. The option stays off by default.

## One-sided control on PHerc0139

We also tried reflecting the open end of the CT profiles to impose a free boundary. The test used the saved V1 fits and fresh CT sampling on the [same 13 small one-sided tasks](edges.md), with no second strip. No target XYZ entered either fit. GrowPatch, SurfNet and the combination use published rows at [54435f4](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9), with the same masks but different volume signals. Times are reported separately across different hardware.

| Method | Mean score | Coverage | Worst | Failures passed by mirror | Passes lost | Mean seconds |
|---|---:|---:|---:|---:|---:|---:|
| GrowPatch | 84.60 | 99.01% | 21.37% | 1/1 | 0/12 | 35.60 published |
| SurfNet | 51.19 | 75.83% | 74.89% | 11/11 | 0/2 | 17.69 published |
| GrowPatch → SurfNet | 84.46 | 98.66% | 20.72% | 1/1 | 0/12 | 47.19 published |
| V1 | 86.86 | 99.59% | 6.72% | 0/0 | 0/13 | 3.58 CPU |
| Mirror experiment | 87.39 | 99.55% | 6.39% | | | +0.15 CPU |

**V1 already passed all 13.** The mirror trial fixed 252 errors and added 178. On the six tasks sharing earlier hole centers it scored 87.42. On the other seven it scored 87.35, below GrowPatch's 89.63. Winding 057 site 2 rose from 54 to 96 errors on the 40-cell square. Across 20 previously studied one-sided extensions on PHerc1447 and PHerc1667 it recovered 0/17 and lost 0/3. Average score fell from 57.84 to 57.35 and coverage from 86.66% to 86.51%. We kept this [control](cross_side.csv) out of the CLI. These comparisons cover specific development tasks, with no claim about the full subset80.

## Reproduce

After [setup](../benchmark/README.md#setup), replay all 200 paired trials from saved fits, phase edges and extra fields. The CSV records the additional CPU time measured during the original run. Use a new output directory.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p work
python -m benchmark.cross_bridge
python -m benchmark.cross_maps --out work/maps.png
python -m benchmark.cross_demo --out work/pairs
```

To recompute the fields with public CT, use the commands below. They reuse the 140 earlier fits, run 60 further fits and require several GiB of disk space. The one-sided control needs its own CT reads. The second demo command also checks live output against the archive. All twelve live meshes matched exactly after converting to level zero before float32 export. The native reader verified 48 meshes. [Log](cross_native.log) · [Data credits](../ATTRIBUTION.md#far-edge-constraints)

```sh
python -m benchmark.cross_bridge --build work/mesh work/ct --folder work/rebuilt
python -m benchmark.cross_demo --out work/verified --verify-ct work/ct
python -m benchmark.native_readback --tool vc_tifxyz2obj --surface work/verified/*/*.tifxyz
python -m benchmark.cross_side --cache work/ct --csv work/mirror.csv
python -m benchmark.cross_section --cache work/ct --out work/sections.png
```
