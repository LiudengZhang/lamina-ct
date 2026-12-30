# Extending a papyrus surface from one side

**Lamina passed all 13 small side extensions in the PHerc0139 subset.** GrowPatch and GrowPatch → SurfNet each failed once at the same location. Standalone SurfNet failed eleven times. Lamina had the highest mean geometry score here. It also scored lower than the combined method on seven individual tasks.

[Run the extension on your own grid](../EXTEND.md) · [All 78 rows](edges.csv) · [Published rows with source lines](../benchmark/edge_cases.json) · [Offline coordinates](../examples/edges.npz)

## Follow the turn on winding 059

The gold line is the supplied strip. The orange thin plate continues almost straight across several layers. The green extension follows the bend in this XY slice. Each column shows the same location. We deliberately chose Lamina's **highest large-error fraction** on these 13 tasks. This was the sole failure for both GrowPatch and the combined method.

![Winding 059 at site 2. Same papyrus patch and corresponding XY slice at z 6522, shown for the input, thin plate, Lamina and the hidden surface.](edges.jpg)

Here 430 of 6,400 vertices were unmatched or too far from the reference with Lamina (6.72%). Published rates were 21.37% for GrowPatch, 64.80% for standalone SurfNet and 20.72% for the combination. This location overlaps a smaller [enclosed-hole test](match.md). The image shows our own outputs and the recalculated thin plate. The published scores for the other methods do not include meshes that we could display.

## When another method works better

Winding 058 site 2 was the largest score loss to GrowPatch. On this smaller extension, Lamina scored 78.87 and GrowPatch 97.64. Both passed, with 2.56% and 0.69% large errors respectively. Standalone SurfNet scored 80.38 and the combination 92.37. The green trace looks plausible in the displayed plane. The score covers the entire target.

![Winding 058 at site 2. Input, thin plate, Lamina and the reference at the same XY plane, z 5991.](edges_loss.jpg)

Both figures show three-sample CT textures and a common XY slice, rotated for display. Gold separates the approved and extrapolated areas. The reference was available for rendering and scoring only. [Figure source](../benchmark/edge_figure.py)

## What the comparison measures

The [pinned 80-case set](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/results/subset80.txt) contains 13 tasks tagged `extend`, `side` with a 40 or 80 cell target. We used all of them. Nine have 1,600 targets and four have 6,400. Each starts with a 40- or 64-cell strip on the left. Each method has the same known and target masks. The systems use different signals. Lamina uses the approved XYZ and raw CT alone. GrowPatch uses surface predictions and normal grids. The combined method also uses GrowPatch's output. See the [upstream protocol and hardware](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/SUPPLEMENTARY.md).

We ran the frozen [Lamina V1 CPU tracer](../lamina/flow.py) on the 9.362 µm scan. Its moving front applies to extensions longer than 48 cells. The open-edge path has no enclosing rim, marks, model selection or access to hidden geometry for CT reads. We use the other methods' **published** rows at revision `54435f432b755469c4214105037507f667dd18f9`. No models were rerun for those rows. The comparisons below count alternative fits on identical tasks. Lamina never edits a competitor's mesh in this experiment.

A failure means **over 10%** unmatched or at least half the local winding spacing away along the reference normal. Score gives full credit through two voxels and falls linearly to zero at half spacing. These geometry metrics do not establish readable ink or human time savings. Means weight the tasks equally.

| Method | Score / 100 | Failures | Coverage | Mean large or missing | Worst task |
|---|---:|---:|---:|---:|---:|
| Thin plate | 39.61 | 13 | 69.80% | 50.32% | 74.59% |
| GrowPatch | 84.60 | 1 | 99.01% | 3.72% | 21.37% |
| SurfNet alone | 51.19 | 11 | 75.83% | 38.97% | 74.89% |
| GrowPatch → SurfNet | 84.46 | 1 | 98.66% | 4.83% | 20.72% |
| Recto local solver | 71.11 | 5 | 96.60% | 13.71% | 56.31% |
| **Lamina V1** | **86.86** | **0** | **99.59%** | **2.54%** | **6.72%** |

### Repeated locations

There are 40,000 target observations, 32,000 distinct target grid positions, 11 distinct squares and **eight centers**. Five centers also occur in our enclosed-hole comparison. One extension on w056 was an earlier development example. The seven tasks at the other three centers do not constitute seven independent trials. We inspected the upstream scores before this retrospective study. No estimate here covers the larger extensions, the entire subset80 or other scrolls.

In the table, a recovery is a Lamina pass on a baseline failure. A regression is a Lamina failure on a baseline pass. A zero denominator means no such cases were available.

| Published baseline | All 13 recovered / failed | All 13 regressions / passes | Six at earlier centers, recovered · regressed | Other seven, recovered · regressed |
|---|---:|---:|---:|---:|
| GrowPatch | 1/1 | 0/12 | 1/1 · 0/5 | 0/0 · 0/7 |
| SurfNet alone | 11/11 | 0/2 | 4/4 · 0/2 | 7/7 · 0/0 |
| GrowPatch → SurfNet | 1/1 | 0/12 | 1/1 · 0/5 | 0/0 · 0/7 |

On the other seven tasks, GrowPatch scored **89.63**, the combined method **87.85** and Lamina **87.05**. Lamina reached 99.70% coverage with 5.50% large errors in the worst task there. On the six at earlier centers the respective scores were 78.73, 80.50 and 86.64, with Lamina coverage of 99.46%. Giving equal weight to all eight centers yields 83.61, 83.92 and 85.54 across those same three methods.

### Cost and a rejected change

Lamina averaged 3.58 solver CPU seconds per task, median 1.17 and maximum 9.69, excluding CT block access and hashing. The six earlier-center tasks averaged 2.53 CPU seconds, the other seven 4.48. The [upstream timings](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/results/ways.json) average 35.60 seconds for GrowPatch, 17.69 for SurfNet alone and 47.19 for the combined path. They include downloads and use different machines and timing conventions. They cannot support a speedup ratio. [Per-task costs and hashes](edges.csv)

We tried using the long-edge moving front even for all nine 40-cell tasks. Mean score moved from 88.63 to 88.65, large errors rose from 223 to 229 and total solver CPU time went from 9.82 to 20.99 seconds. On w058 site 2 the score fell to 78.40. We kept the original rule. [All trials including the separate irregular outline](edge_shapes.csv)

## Replay or rebuild

Run from a checkout with Python 3.11+. For a local check of the published controls and fresh scoring of the saved XYZ arrays, use the first two commands. Omit `--out` to skip writing crops. The last command runs a new CT solve on w059. It fetches up to 264 MiB of verified public blocks with curl and runs the same `lamina.extend` command used on a working mesh.

```sh
python -m pip install -r requirements.txt
python -m benchmark.edge_score --out work/edges
python -m benchmark.edge_demo --fetch --out work/w059
```

The score replay exports four local tifxyz crops and the binary masks per task. We checked [all 52 crops with the native converter](edges_native.log). The CT example checks all fixed coordinates, compares the new result with the saved one and scores the actual exported mesh. It uses [the CT windows read by the tracer](../benchmark/edge_windows.json). With `--cache work/ct` it keeps the downloaded blocks for reuse. These are incomplete local caches, unsuitable as full scans.

To reconstruct all 13 from the registered meshes, install the [benchmark dependencies](../benchmark/README.md#setup) and use a clean output directory. The paired review experiments do not enter these scores.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
git clone https://github.com/nestorvfx/RectoLocalScrollSolvers.git work/solvers
git -C work/solvers checkout --detach 54435f432b755469c4214105037507f667dd18f9
python -m benchmark.edge_cases work/edge-mesh --upstream work/solvers
python -m benchmark.edge_fit work/edge-mesh --out work/edge-fits --cache work/ct
python -m benchmark.edge_score --build work/edge-mesh work/edge-fits --bundle work/rebuilt.npz
python -m benchmark.edge_shapes --cache work/ct
python -m benchmark.edge_figure --case w059 --cache work/ct --out work/edges.jpg
python -m benchmark.edge_figure --case w058 --cache work/ct --out work/edges_loss.jpg
python -m benchmark.native_readback --tool /path/to/vc_tifxyz2obj --surface work/edges/0139*/*.tifxyz
```

The [mask reconstruction](../benchmark/edge_cases.py) checks the published example against upstream arrays. The [CPU scorer](../benchmark/harness.py) reproduced all 13 published thin-plate scores and coverage fractions. Timing is excluded from numerical verification. [Data and licenses](../ATTRIBUTION.md)

## Check the two percentages in the figure

The [CSV](edges.csv) retains the [published thin-plate row](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/results/scores.jsonl#L72) at **59.58%**. The figure scores both saved surfaces locally. Each of the two w059 80-cell tasks had one additional vertex counted as a large error or miss locally. Neither pass/fail decision changed.

After installing `requirements.txt`, run this in Python from the repository root. It uses the [saved coordinates](../examples/edges.npz) and scores all 6,400 targets without downloading CT or rendering the image.

```python
import numpy as np
from benchmark.edge_score import BUNDLE, load, unpack
from benchmark.review_budget import evaluate

case = load()["0139_w059__04_extend_side_k64_s80__L2"]["case"]
with np.load(BUNDLE) as data:
    p, n, known, target, fits = unpack(data, case)
for method, xyz in fits.items():
    bad, _, _ = evaluate(p, n, xyz, known, target, target, case["spacing_vox"])
    print(method, bad.sum(), "/", target.sum(), f"{bad[target].mean():.2%}")
```

Expected on the pictured patch with the local scorer

```text
E 3814 / 6400 59.59%
V1 430 / 6400 6.72%
```

`E` is the orange thin plate. `V1` is the green Lamina extension. Both counts include unmatched points.
