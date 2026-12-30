# Reproduce the surface repairs

For open edges, [run one CPU extension from public CT](../EXTEND.md), then [replay all 13 small side extensions](../results/edges.md#replay-or-rebuild). For enclosed holes, [compare review sites on 12 more windows](../results/visible.md#reproduce) or [test different second marks](../results/second_mark.md).

For [two strips and scattered patches](../results/context.md#reproduce), run `python -m benchmark.context_replay` offline. The saved inputs, normals and predictions support a per-cell comparison on eight matched and four transfer tasks.

For [160 × 160 repairs](../results/large.md), replay nine matched tasks and four additional locations, export local tifxyz crops or verify a fresh CPU fit against the CT block hashes.

Start with the [12 matched holes, published GrowPatch and SurfNet scores and offline replay](../results/match.md), then check the [12 new positions, two interactive failures and one-depth experiment](../results/transfer.md) and the [PHerc0211 development replay](../results/match_0211.md).

For the optional single-mark correction, [test 87 saved gaps, alternate site layouts and twenty browser exports](../results/one_mark.md#replay-and-implementation).

Try [locating the largest disagreement](PRIORITY.md) before adjusting any depths. After marking, [check which point stands out](ALERT.md) and see what would happen if it were cleared.

To replay five-point corrections, early stopping and single-mark errors on CPU, see [the offline review experiments](REVIEW.md).

To check whether an edit moves a separate piece across a gap, run the [178 simulated strokes](ISOLATION.md) or the [browser and full-mesh test](../PARTIAL.md#test-a-cut-with-independent-edits).

For other work see [eight new locations](../results/eight.md), [partial repairs](../PARTIAL.md), [native readback](../results/native.md) and [local Zarr reads](../results/read_cost.md).

To inspect existing gaps in PHerc0814 see the [two cases and rebuild commands](../TRIAL.md#locate-and-reproduce). To test the smaller outline against known coordinates see the [irregular comparison](../results/irregular.md).

For the automated follow-up on 22 new locations see the [new regions and reproduction commands](NEW_REGIONS.md). For the interactive editor, 57 new patches, simulated review and stress tests, see the [guided repair protocol](GUIDED.md).

Run the commands below from the **repository root**. Each experiment can run independently after setup. The shortest route to a real surface you can inspect in VC3D is the [nine-repair pilot](#nine-repairs-on-one-surface).

| Experiment | Question | Reference output |
|---|---|---|
| 7 development cases and 10 initial holdouts | How do extensions and gaps compare across four scrolls? | [93 rows](../results/cases.csv) and [144 rows with ablations](../results/ablations.csv) |
| 24 further holes on two windings | How well does the fixed method recover a 40 × 40 square inside a complete collar? | [72 rows](../results/holes.csv) and [paired results](../results/summary.md) |
| 9 repairs on a single field | How does the assembled surface look across adjacent repairs? | [18 rows](../results/quilt.csv) and [surface render](../results/quilt.svg) |

These tests hide parts of existing papyrus traces. They measure how closely each method recovers the published surface. The reference itself may contain errors. A high score cannot establish readable ink, a correct mesh topology or recovery of previously unmapped papyrus.

## Setup

Use a Linux shell with Python 3.11 or newer, Git and curl 7.76 or newer. All computation runs on CPU. The scripts fetch source meshes and selected Zarr chunks from the public Vesuvius Challenge bucket. Allow about 10 GiB of free space for all three experiments and dependencies. Review the [data licenses and credits](../ATTRIBUTION.md) before downloading or sharing data.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-benchmark.txt
python -m pip install "git+https://github.com/bullardji/papyrus-fill.git@4c1baa3a8063ba91cecbcdbe501c4a8a2be9ed86"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
sha256sum -c results/frozen.sha256
python -m pytest -q
```

The digest checks [the solver](../lamina/flow.py). Keep the same environment and thread settings throughout. The reference run used Python 3.12, NumPy 2.3.5, SciPy 1.17.0, Zarr 2.18.7, numcodecs 0.15.2, Matplotlib 3.10.8 and Papyrus Fill 0.5.0. Dependency ranges allow other versions. Floating-point results can vary across builds, especially near tied nearest vertices.

Start each experiment with a fresh working directory. The commands keep regenerated CSV files separate from the published ones. **Figure commands refresh files in `results/`**, including additional JPEGs that may be omitted from a compact checkout. Save any local edits to the figures first. To inspect only the 24-hole plot and summary from the published CSV, run `python benchmark/report.py` with the benchmark requirements installed. This needs no scan downloads.

## Seven development cases and ten initial holdouts

The first two examples come from PHerc0139 and the next five from PHerc0211. We used these seven cases during method development. The other ten draw five windows each from PHerc0841 and PHerc1667 using seed `20261229`. See [the sampling and coordinate conventions](HOLDOUTS.md).

Get the exact upstream cases and verify that the CPU scorer reproduces the published thin-plate scores. The final command compares a fresh extraction of the published reference rows with the copy used by the replay.

```sh
mkdir -p work
git clone https://github.com/nestorvfx/RectoLocalScrollSolvers.git work/solvers
git -C work/solvers checkout --detach 54435f432b755469c4214105037507f667dd18f9
python benchmark/harness.py work/solvers --references work/reference_scores.json
diff -u benchmark/reference_scores.json work/reference_scores.json
```

Build the additional cases. Run Papyrus Fill on the seven upstream tasks in all three modes, then on the ten new tasks with CT alone. The two invocations write distinct case names to the same baseline directory. Replay Lamina once for the main comparison and again with the component checks.

```sh
python benchmark/build_holdouts.py work --fetch-ct
python benchmark/run_pf.py --root work/solvers --cache work/cache --out work/baseline --modes ct hybrid m7
python benchmark/run_pf.py --case-folder work/cases --cache work/cache --out work/baseline --modes ct
python benchmark/replay.py work work/cases.csv
python benchmark/replay.py work work/ablations.csv --ablation
python benchmark/fig.py work results/xy.jpg --csv work/cases.csv --all
```

[The overview](../results/xy.svg) shows one example per scroll. The `--all` option also writes `results/xy_01.jpg` through `results/xy_05.jpg` in benchmark order, covering all 17 cases. Each pair intersects the two triangular meshes with the same axial plane at the rounded median reference depth of the target. The numbers score the entire target.

- `PF_ct`, `PF_m7` and `PF_hybrid` use the Papyrus Fill repair API with CT, precomputed M7 evidence or both. Every proposal is scored. The `flag` field preserves any export warnings.
- `ThinPlate` scores the upstream geometry-only estimate `E`. The `published_` rows come from [upstream score files](reference_scores.json). They cover GrowPatch (`G`), GrowPatch followed by SurfNet (`GF4CmedK`), the recto local solver (`RF`) and SurfNet alone (`S5`). The replay reads those scores without running the neural models.
- The ablations disable profile anchoring together with its three additional refinement passes (`no_template`), tangential fitting (`no_tangent_fit`) or marching (`one_pass_grid`). Marching applies only to long overhangs, so many scores in the third check repeat the full solver.

## Twenty-four enclosed holes

We chose this follow-up question after inspecting the ten mixed holdouts. The new sites and solver were fixed before scoring the follow-up. [The protocol](HOLES.md) describes the exclusion windows, 15-cell collars, seed `2026122902` and two sites with zero CT samples. The builder reconstructs the [site list](hole_sites.json) and checks it byte for byte. The replay verifies [CT crop digests and zero counts](hole_checks.json).

```sh
python benchmark/build_holes.py validation --fetch-ct
python benchmark/run_pf.py --case-folder validation/cases2 --cache validation/cache --out validation/baseline --modes ct
python benchmark/replay_holes.py validation validation/holes.csv
python benchmark/report.py validation/holes.csv --out results
python benchmark/fig_holes.py validation --out results
python benchmark/surface.py validation --out results/surface.jpg
```

| Output | What to check |
|---|---|
| [summary.md](../results/summary.md) and [paired.svg](../results/paired.svg) | On the published run Lamina won 17 of 24 paired comparisons, averaging 85.42 against 81.11 for Papyrus Fill CT. The summary includes sensitivity checks. |
| [hole_xy.svg](../results/hole_xy.svg) | Largest gain and loss on each scroll among sites with nonzero CT at every reference vertex. The same script writes `results/hole_xy_0841_00.jpg` through `_11.jpg` and `results/hole_xy_1667_00.jpg` through `_11.jpg`. |
| [surface.svg](../results/surface.svg) | Texture and error maps for those four sites. Each surface uses the mean CT intensity at offsets −1, 0 and +1 voxel along its own normal. Contrast is shared within each row. |

## Nine repairs on one surface

The [pilot](QUILT.md) selects a separate PHerc1667 field, hides nine disjoint targets and solves them individually. The tiles share parts of their approved collars. Treat this as one field with nine correlated repairs. The script runs both methods, checks the 18,000 fixed vertices and assembles the results.

```sh
python benchmark/quilt.py quilt quilt/quilt.csv
python benchmark/fig_quilt.py quilt results/quilt.jpg --export quilt/meshes_l0
```

[The figure](../results/quilt.svg) shows the full field and a matched XY section through its centre tile. The optional export creates `P.tifxyz` (reference), `PF_ct.tifxyz` and `Lamina.tifxyz` under `quilt/meshes_l0/`. Inspect them against PHerc1667 volume `20251217075048` at level 0. The exporter maps level-2 coordinates back with `4 * XYZ + 1.5`. For another run, pass `--force` to `quilt.py` to replace the generated CSV and choose a new export directory or omit `--export`.

## Rebuild the GitHub figures

The checkout includes self-contained SVG versions of the five overview figures. The plotting commands above generate the source JPEGs and PNG in `results/`. After running all three experiments, embed those images with this command.

```sh
python benchmark/embed.py
```

This refreshes `xy.svg`, `hole_xy.svg`, `surface.svg`, `paired.svg` and `quilt.svg` without re-encoding their pixels. It needs all five source images. If you run only the summary script, inspect `results/paired.png` directly because the Markdown summary links to the embedded version.

## Verify the numbers

```sh
diff -u results/cases.csv work/cases.csv
diff -u results/ablations.csv work/ablations.csv
diff -u results/holes.csv validation/holes.csv
diff -u results/quilt.csv quilt/quilt.csv
```

A clean comparison produces no output. Investigate differences by case and method. Check the pinned revisions and scan digests before comparing numerical libraries. [The ten original holdout digests](holdout_checks.json) cover the uncompressed, C-order uint8 CT crops. If a download stops, rerun the affected command with its existing cache. The loader accepts a sparse fill only when S3 confirms a missing key and the uncompressed CT metadata specifies a zero fill value.

**Input isolation.** Each case stores reference coordinates `P`, known mask `K`, hidden mask `S`, normals `N` and a thin-plate estimate `E`. Both solvers receive only coordinates at `K`, with all other entries set to −1. Lamina reads CT around `E[K | S]` with a 56-voxel margin. The curved PHerc0211 development case `pherc0211__1_extension` uses 230 extra voxels on the positive Z side. Papyrus Fill requests its own blocks from the same volume. Keep these bounds when reproducing scores because samples outside a crop can affect the fit.

**Metric.** The [CPU scorer](harness.py) projects hidden reference points onto nearby proposed triangles. A point is uncovered if no valid triangle is found or the lateral residual exceeds three voxels. Credit is one through two voxels of absolute normal error, falls linearly to zero at half the sheet spacing and is zero for uncovered points. The additional cases use a nominal spacing of 122.2 µm. CSV scores are fractions. Multiply by 100 for points and give each case equal weight within a reported group.

`p50` and `p90` describe covered points in voxels. `within_1vox` counts errors strictly under one voxel over all targets. `wrong_sheet` includes uncovered points and errors at or beyond the cutoff. More than 10% triggers the failure diagnostic. This proxy cannot identify every sheet jump. Use the CT panels to inspect local geometry alongside the scores.

## Refresh the offline examples

After editing the browser template or scripts, run `python -m benchmark.refresh_editors` from the repository root. It fails if a bundled editor is stale. To rebuild the three offline ZIPs without downloading CT, use a new output directory. For the last check install [Playwright and Chromium](../TRIAL.md#locate-and-reproduce).

```sh
python -m benchmark.refresh_editors --out work/refreshed
python -m benchmark.refresh_editors --kits work/refreshed
python -m benchmark.inspection_check --kits work/refreshed
```

The rebuild checks the embedded data and reads back each archive. It preserves the other files byte for byte. Changes to the underlying data or panel schema require regenerating the affected examples from source. After testing, replace the three matching ZIPs in `examples/`, rerun the check and [verify the exports](../results/native.md).
