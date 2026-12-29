# Can one depth correction keep the repair on the sheet?

[Try winding 058](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/depth_w058.zip) · [Try winding 057](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/depth_w057.zip) · [Automatic fits](match_transfer.csv) · [Simulated marks](match_review.csv)

We hid 12 new squares in PHerc0139. The default fit failed on three. A half-step refinement brought one inside the geometric threshold. **One simulated depth per hole** brought both remaining failures inside it. On one of these two repairs the same edit also created 158 new large errors. **The w057 answer lies in a black interval of the displayed CT.** This measures the reach of an edit. Human recovery there is unproven. [Check all ten mark positions and the new propagation control](one_mark.md).

## Try either failure offline

1. Extract a ZIP. Start with `w058.html` locally. Inspect site 1 in both CT sections. If the sheet is visible, try the slider. In `w057.html`, check the warning before moving any point.
2. **Apply simulated marks** replaces your choices with one depth taken from the hidden reference. Look at the green trace against the dashed white starting surface. **Reset** removes the mark.
3. Select **Download tifxyz**. To measure the actual XYZ channels in the exported ZIP, run the matching command from a source checkout after installing the dependencies. Supply the path to your download. These practice meshes are local crops.

```sh
python -m pip install -r requirements.txt
python -m benchmark.match_demo w058 --patch Lamina_patch.zip
# For the second kit use its own download
python -m benchmark.match_demo w057 --patch Lamina_patch.zip
```

| Saved example | Starting large errors | Fixed | Added | Remaining |
|---|---:|---:|---:|---:|
| w057 site 02 · +9.5 voxels | 1,110 | 964 | 158 | 304 |
| w058 site 00 · −4 voxels | 948 | 561 | 0 | 387 |

We applied the example mark in an offline Chromium session and rescored both downloaded meshes. The counts matched the simulation. After reset, the original counts returned. A passing patch can still have substantial local damage. On w057, 115 of the 158 introduced errors form one connected region.

## Automatic repair at new locations

The [published plan and locations](https://github.com/LiudengZhang/lamina-ct/commit/af68baeac24e8082963ff3346ff41d77de4b6fbf) precede prediction. After the [first comparison](match.md) we fixed a half-step between Adaptive and Polish. We drew three 80 × 80 targets on each of four previously studied windings with seed 2026122909. Each 144 × 144 window has a gap of at least 30 chart cells from prior test windows and other draws on the same winding. Physical context may overlap across windings. This tests new positions on one scroll. There are no published GrowPatch or SurfNet results for these draws.

All methods received the same 15-cell rim and local CT. All 12 windows were used, with 100% coverage in all 36 fits. The geometry score runs from 0 to 100. A large error means a missing match or normal distance at least half the local winding spacing. A hole fails above 10% large errors. Each hole carries equal weight.

| Automatic method | Mean score | Failures | Mean large errors | Worst hole |
|---|---:|---:|---:|---:|
| Adaptive | 90.36 | 3/12 | 4.30% | 18.23% |
| Half-step | 90.59 | 2/12 | 3.79% | 17.39% |
| Polish | 89.28 | 2/12 | 3.29% | 16.75% |

**The planned mean difference was +0.23 points** for the half-step versus Adaptive. Six improved and six declined. Both refinements recovered w058 site 02 and introduced zero failures among nine passes. Half-step lowered its large-error fraction from 10.38% to 8.55% and gained 2.54 points. The largest loss was 1.94 points at w059 site 01, where large errors rose from zero to 0.27%. The two remaining failure rates with half-step were 17.39% and 14.83%. Adaptive remains the default.

## Simulated review after observing the failures

This separate, exploratory test starts with the half-step in **every** hole. The [existing planner](../lamina/guidance.py) picks five sites without access to the reference. A simulated response intersects the local normal with the hidden mesh and rounds to half a voxel. We exclude all five sites for every row, even with zero responses, leaving 6,395 scored vertices per hole and 76,740 overall. This changes the denominator from the automatic study.

| Requested depths per hole | Failures | Corrected | Introduced | Large errors left |
|---|---:|---:|---:|---:|
| Zero | 2/12 | 0 | 0 | 2,907 |
| One | 0/12 | 2,021 | 160 | 1,046 |
| Three | 0/12 | 2,170 | 171 | 908 |
| Five | 0/12 | 2,510 | 172 | 569 |
| One with ±1 voxel perturbation | 0/12 | 1,985 | 184 | 1,106 |
| Three with ±1 | 0/12 | 2,098 | 135 | 944 |
| Five with ±1 | 0/12 | 2,588 | 154 | 473 |

The first depth reduced the total by 64%. It introduced no new case failures among the ten passes. More marks occasionally worsened a repair. On w058 site 00, going from one to three raised the count from 387 to 397. Each perturbation uses [one fixed random sign per site](../benchmark/review_budget.py), shared across budgets. The extra improvement for five noisy marks may be chance. The starting sites and answers have different roles. Human annotators may choose a different layer, and neither their speed nor their accuracy has been measured.

## Rebuild the full experiment

From a clean checkout install the dependencies above and use curl 7.76+ for the public data. Allow several GiB of network traffic. CT chunks are discarded after each solve by default. The final two checks can run offline once the arrays and estimates are saved.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.match_fresh work/fresh --cache work/meshes
python -m benchmark.match_transfer work/fresh --save work/estimates
python -m benchmark.match_transfer work/fresh --predictions work/estimates
python -m benchmark.match_review work/fresh work/estimates
```

To regenerate a kit, run `python -m benchmark.match_demo w057 --build work/w057.zip` or substitute w058. This fetches the selected CT chunks again unless they were retained with `--cache work/ct`. [Data and method attribution](../ATTRIBUTION.md)
