# Which mark deserves a second look?

[Review walkthrough](../REVIEW.md) · [Browser logic](../lamina/advice.js) · [Python logic](../lamina/consistency.py) · [All 3,503 records](../results/alert.csv)

At each marked site, estimate its shift using the other marks and the standard correction. The absolute discrepancy is measured in selected-level voxels. The existing warning picks the largest discrepancy above eight. When all five points are marked, the editor also suggests a recheck if the largest discrepancy exceeds seven and leads the runner-up by at least three. The suggestion never changes the marks or removes a vertex. A real fold can produce the same signal.

## Retrospective comparison on 30 later locations

We used [the same 22 squares and eight irregular gaps](REVIEW.md) as the previous stress test. These locations had already been studied. We chose the new thresholds using the earlier 57 only and then evaluated them here. **Guide** uses simulated depths from published geometry. **Jitter** starts from the same depths with a seeded one-voxel perturbation. For each available site, try both signs of the indicated shift independently. Skip outcomes outside ±16. Record the selected site before checking which one moved.

Each cell shows **correct site / different site / no prompt**. The middle method simply lowers the threshold to seven for complete sets without checking the margin over the runner-up.

| Responses | Shift | Trials | Standard | Lower threshold | Standard plus hint |
|---|---:|---:|---:|---:|---:|
| Guide | ±8 | 299 | 146 / 5 / 148 | 213 / 7 / 79 | 194 / 6 / 99 |
| Guide | ±12 | 287 | 277 / 2 / 8 | 283 / 2 / 2 | 282 / 2 / 3 |
| Jitter | ±8 | 299 | 147 / 3 / 149 | 210 / 8 / 81 | 185 / 4 / 110 |
| Jitter | ±12 | 293 | 281 / 0 / 12 | 287 / 1 / 5 | 284 / 0 / 9 |

All three rules prompted on **1/30** untouched Guide sets and **1/30** Jitter sets without a large shift. The simple lower threshold located more injected shifts. Requiring the margin reduced wrong-site prompts but also missed 19 additional Guide and 25 additional Jitter shifts at ±8 relative to just lowering the threshold.

Both extra wrong-site prompts over standard occurred on PHerc1447 next 04. Shifting site 5 by +8 in Guide or site 4 by −8 in Jitter pointed to site 2. Site numbers here begin at one, while CSV IDs begin at zero. A blank site means no large shift was injected.

These trials repeat the same gaps and far overrepresent large mistakes. They measure localization under a deliberate perturbation. They cannot estimate how often a reviewer will make one, the chance a real warning identifies an error, or a reduction in review time. The original warning can [flag legitimate corrections](../results/wrong_layer.md).

## What if I clear the suggested mark?

We replayed the **additional hints only**, using the default smooth correction with and without the suggested mark. This is the comparison behind the two section curves. Keep all five sites out of scoring in both fits. A bad vertex is unmatched or misses the published surface by at least 61.1 µm along its normal. Each row reports repeated trials from the later 30 gaps. [Full scoring protocol](REVIEW.md)

| Responses | Shift | New hints / eligible trials | Fewer / same / more bad vertices after clearing | Bad vertices before → after, pooled over new hints |
|---|---:|---:|---:|---:|
| Guide | ±8 | 49 / 299 | 48 / 0 / 1 | 1,208 → 97 |
| Guide | ±12 | 5 / 287 | 5 / 0 / 0 | 536 → 44 |
| Jitter | ±8 | 39 / 299 | 28 / 10 / 1 | 772 → 105 |
| Jitter | ±12 | 3 / 293 | 3 / 0 / 0 | 127 → 0 |

**Why a preview matters.** In PHerc1447 next 04, clearing site 2 after displacing site 5 increased bad vertices from 15 to 97. With Jitter, the other wrong-site prompt on that gap increased the count from six to 94. The editor keeps the original pins until the reviewer changes them.

These are selected trials with an artificial mistake and an extra prompt. They measure what the alternative mesh would look like if the suggested mark were removed. They tell us nothing about the frequency of actual mistakes, how often a person would act on the prompt or whether the paper is continuous.

[All 96 comparisons](../results/preview_effect.csv) · [Recalculation](preview_effect.py) · [Regression tests](../tests/test_preview_effect.py)

## Development and replay

We checked threshold and margin pairs (7, 0–4), (7.5, 2), (6.5, 2) and (6, 2). We chose the smallest tested whole-voxel margin at seven that added no prompts on unshifted controls and no extra wrong-site selections on the shifted trials in either earlier group. Each rule prompted on 4/57 Guide and 4/57 Jitter controls.

| Earlier responses | Shift | Trials | Standard | Lower threshold | Standard plus hint |
|---|---:|---:|---:|---:|---:|
| Guide | ±8 | 554 | 259 / 29 / 266 | 372 / 31 / 151 | 345 / 29 / 180 |
| Guide | ±12 | 524 | 477 / 19 / 28 | 493 / 19 / 12 | 483 / 19 / 22 |
| Jitter | ±8 | 553 | 255 / 32 / 266 | 340 / 38 / 175 | 300 / 32 / 221 |
| Jitter | ±12 | 520 | 467 / 20 / 33 | 481 / 20 / 19 | 477 / 20 / 23 |

From the repository root with [runtime dependencies](../requirements.txt), [the replay](alert.py) reads the bundled meshes and archived responses. It reports raw counts and also averages hit rates within each gap before giving gaps equal weight. Choose an unused output path. The [tests](../tests/test_advice.py) additionally require pytest and Node.js for cross-language parity.

```sh
python -m benchmark.alert
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m benchmark.alert --build --csv work/alert.csv
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m benchmark.preview_effect --out work/preview_effect.csv
python -m pytest -q tests/test_advice.py tests/test_preview_effect.py
```
