# PHerc0211 development replay

**Two enclosed holes on a single sheet.** Adaptive recovered both masked areas from raw CT with full coverage and no cells past the large-error threshold. GrowPatch failed on both, including after SurfNet correction with either checkpoint. Standalone SurfNet also passed both holes with either checkpoint. The recto local solver scored highest on the smaller hole.

These [five public tasks](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9/benchmark/finetune_pherc0211) were part of [Lamina development](cases.csv). We keep them separate from the PHerc0139 comparison. The two hole targets are disjoint but share context. Each run uses only the known coordinates for its own task.

| Geometry score out of 100 | Case 4 · 2.3 mm | Case 5 · 1.8 mm | Failed holes |
|---|---:|---:|---:|
| GrowPatch | 10.34 | 13.57 | 2/2 |
| GrowPatch → SurfNet | 36.58 | 39.80 | 2/2 |
| GrowPatch → SurfNet, fine-tuned | 31.94 | 41.56 | 2/2 |
| SurfNet alone | 97.76 | 97.76 | 0/2 |
| SurfNet alone, fine-tuned | 96.49 | 97.78 | 0/2 |
| Recto local solver | 97.83 | 99.63 | 0/2 |
| Lamina Adaptive | 98.91 | 98.78 | 0/2 |

Case 4 gives 4,556 known cells and scores 2,304 targets. Case 5 gives 3,631 and scores 1,444. A case fails if **more than 10%** of targets are unmatched or have an absolute normal error of at least half the estimated layer spacing. The cutoff varies by case. The [35 rows](match_0211.csv) give coverage and the combined error rate. Much of GrowPatch's deficit here is missing coverage. The metric cannot establish actual ink recovery.

## Three open-edge research tasks

Adaptive falls back to the original tracer on open edges. These runs exercise the research code outside the enclosed-hole repair workflow. Cases 1 and 2 use the **same 5,840 targets** with different known regions (2,920 and 7,957 cells). They share 288 targets with case 4. Adaptive passed both with scores of 84.53 and 90.20. Case 3 supplied 6,885 known cells for 5,343 targets. Adaptive failed there with a score of 63.82 and 30.41% missing or beyond the cutoff. All six published comparisons also failed there.

## Replay on CPU

From the Lamina repository root with Python 3.11+, Git and curl 7.76+, use a fresh directory or an existing checkout at the pinned revision.

```sh
python -m pip install -r requirements.txt
git clone https://github.com/nestorvfx/RectoLocalScrollSolvers.git work/solvers
git -C work/solvers checkout --detach 54435f432b755469c4214105037507f667dd18f9
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.match_0211 work/solvers --cache work/cache
```

The [replay](../benchmark/match_0211.py) fetches missing public CT chunks, computes Adaptive with no manual marks, checks unchanged coordinates outside each target and compares against the archived CSV. Append `--out work/new.csv` to write a new copy instead. The other methods use [upstream scores](../benchmark/reference_scores.json) with row links, including the PHerc0211 fine-tuned models. We did not rerun these models. [Attribution and data licensing](../ATTRIBUTION.md)
