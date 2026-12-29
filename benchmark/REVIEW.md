# How many depth checks, and how far should a correction spread?

These retrospective simulations start from the same **Adaptive** proposals. The first varies the number of depth requests with the original correction method. The second holds the five requests fixed and changes how their answers move the surface. A third experiment introduces a deliberate mistake at one site. We did not combine early stopping with the new correction.

## Shared protocol

We hid patches of published traces on previously sampled scans. The [planner](../lamina/guidance.py) fixes five sites before the [simulator](guided_test.py) consults the hidden surface. Every comparison excludes all five sites from scoring, even with no requests.

| Cases | Hidden vertices per gap | Scored per gap | Total scored per method |
| --- | ---: | ---: | ---: |
| [Earlier 57 squares](GUIDED.md) across 15 scan identifiers | 1,600 | 1,595 | 90,915 |
| [Later 22 squares](NEW_REGIONS.md) across 14 scan identifiers | 1,600 | 1,595 | 35,090 |
| [Later 8 irregular gaps](../results/eight.md) on two scans | 1,158 | 1,153 | 9,224 |

The [22](../results/auto.md) and [8](../results/eight.md) automatic comparisons scored every hidden vertex. Their denominators differ from this replay. All 87 cases here have reference geometry. The [two natural holes](../TRIAL.md) have none and are excluded.

**Guide** uses the nearest intersection along the proposal normal within ±16 CT voxels, rounded to half a voxel. A miss (`NA`) consumes a request and imposes no depth constraint. **Jitter** adds +1 or −1 voxel to each available answer and clips to the same range. Each case has one perturbation draw from NumPy `default_rng`, seeded by the first eight hexadecimal digits of the SHA-256 digest of its case name.

The [forward score](review_budget.py) gives full credit within two voxels of normal error, falling linearly to zero at half the nominal layer spacing (61.1 µm). A **bad** vertex reaches that cutoff or lacks a reliable match. **Missing** counts the latter subset. **Corrected** and **added** count vertices crossing this threshold in opposite directions relative to unedited Adaptive, including changes in coverage. Cluster sizes count four-connected scored vertices. Scores weight gaps equally. Counts pool vertices, which share local geometry and vary in physical spacing.

## Can we stop after three requests?

[Responses and results](../results/review_budget.csv) · [Replay code](review_budget.py)

Stop at three only if all three answers are present and each absolute shift is at most two voxels. Otherwise request both remaining marks. The decision reads only the recorded three-answer prefix.

| Answers | Policy | Requests | Gaps with zero bad vertices | Bad vertices | Mean score |
| --- | --- | ---: | ---: | ---: | ---: |
| None | Adaptive | 0 | 57/87 | 2,528 | 94.012 |
| Guide | Fixed 3 | 261 | 71/87 | 1,655 | 96.153 |
| Guide | Fixed 5 | 435 | 75/87 | 1,419 | 97.097 |
| Guide | 3 or 5 | 359 | 75/87 | 1,419 | 96.997 |
| Jitter | Fixed 5 | 435 | 74/87 | 1,417 | 96.761 |
| Jitter | 3 or 5 | 387 | 74/87 | 1,435 | 96.685 |

The rule used 76 fewer requests (17.5%) with Guide, preserving the same 75 gaps with zero bad vertices. With Jitter it used 48 fewer requests (11.0%), but two gaps changed status. Early stopping took `pherc0814_46527__next_04` from zero to 13 bad vertices and `atlas_PHerc0175B_2` from one to zero.

## What happens when marks pull in opposite directions?

[Paired comparison](compare_opposed.py) · [Results](../results/opposed.csv) · [Correction code](../lamina/opposed.py)

Both methods use the same five requests and fixed rim. Global propagates a smooth displacement across the gap. Opposed attenuates distant shifts when marks pull both ways and adds a bounded correction from the rim geometry. It preserves the marked depths. The 57 earlier cases informed development. The later 30 compare the selected rule at other locations on familiar scans.

Each arrow runs from global to opposed. Wins, ties and losses compare opposed scores with global scores at five decimal places.

| Cases | Answers | Mean score | Wins / ties / losses | Added | Bad | Gaps with zero bad vertices |
| --- | --- | --- | --- | --- | --- | --- |
| 57 | Guide | 96.1845 → 96.7160 | 33 / 15 / 9 | 312 → 103 | 1,419 → 1,117 | 45 → 46 |
| 57 | Jitter | 95.9206 → 96.4941 | 37 / 10 / 10 | 328 → 118 | 1,406 → 1,133 | 47 → 46 |
| 30 | Guide | 98.8304 → 98.8988 | 16 / 9 / 5 | 0 → 0 | 0 → 0 | 30 → 30 |
| 30 | Jitter | 98.3565 → 98.4740 | 17 / 8 / 5 | 3 → 3 | 11 → 11 | 27 → 27 |

With Guide on the earlier 57, the largest newly bad cluster fell from 106 to 28 vertices. Two PHerc1447 gaps (05 and 14) accounted for 200 of the 209 net reduction in newly bad vertices. Both still exceeded 10% bad vertices, as did gap 08. The later Guide cases had no baseline errors at this threshold. With Jitter, opposed introduced 13 bad vertices in previously clear PHerc1447 gap 07 and one in PHerc1667 irregular gap 02.

Cases sharing a scan can be correlated. These results measure agreement with existing traces. They cannot establish sheet identity, whether to bridge a tear, the accuracy of a person's marks or elapsed review time.

## If one mark is wrong, how far does the damage spread?

[Stress test](stress.py) · [All perturbations](../results/stress.csv) · [Inspect a disputed mark in the editor](../REVIEW.md#resolve-a-disagreement-between-marks)

Start with the five Guide responses at each of the **30 later locations**. Move one response by +12 or −12 selected-level voxels, then repeat at ±8. Test both signs for all five sites. Skip a move outside the ±16 editor range (13 at the larger offset, one at the smaller). Fixed offsets mimic a large mistake and need not correspond to a real neighboring sheet. We keep the displaced point pinned even if the warning detects it. All five sites stay outside scoring.

**Newly bad** counts vertices that were below the cutoff before applying any marks and cross it or lose their match afterward. Divide by all scored vertices in the gap. Average the fraction across admissible trials within each gap, then average the 30 gaps equally. **All bad** includes every bad vertex after the edit. Each arrow compares the same simulated mark set under standard and local correction.

| Offset | Trials | Newly bad | All bad | Fewer / equal / more newly bad vertices | Displaced mark flagged |
| --- | ---: | ---: | ---: | ---: | ---: |
| ±12 voxels | 287 | 4.890% → 4.258% | 4.971% → 4.348% | 220 / 64 / 3 | 277 / 287 |
| ±8 voxels | 299 | 1.282% → 1.067% | 1.330% → 1.118% | 194 / 99 / 6 | 146 / 299 |

At ±12, the largest newly bad cluster fell from 209 to 152 vertices. The number of trials above 10% bad fell from three to zero. **Neither method had a single trial free of bad vertices at this offset.** The mean number of newly bad vertices fell on every gap but individual trials could deteriorate. On PHerc1667 irregular 02, moving site 3 by +12 increased the newly bad count from 33 to 45, and all bad from 52 to 70. The CSV uses zero-based site IDs.

The 586 perturbations reuse 30 gaps. They are correlated and deliberately extreme. The measured differences describe the propagation of a given mistake. They cannot tell us how often a person makes one. The [previous stress study](../results/wrong_layer.md) also found warnings on legitimate marks. The editor lets the reviewer inspect a second trace and leaves the decision to them. These counts describe the standard warning alone. See the [separate comparison with the additional hint](ALERT.md) for the current interface.

## Reproduce

Install the [runtime dependencies](../requirements.txt) and run this command from the repository root to regenerate and verify all 1,369 rows on CPU. It reads [57 earlier proposals](../examples/review57.npz), [22 paired meshes](../examples/paired.zip) and [eight irregular regions](../examples/eight.npz). The starting CT fits are supplied. The replay recalculates the sites, simulated responses, corrections and geometric errors without fetching the scans. It checks all counts and responses exactly, allowing 0.001 for scores and peak displacements. Omit `--stress` for just the first two comparisons.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m benchmark.replay_review --stress --workers 2
```

[Data sources, transformations and licenses](../ATTRIBUTION.md#interactive-editor-and-additional-trials)

To read the archived summaries without recomputing any meshes, use these commands. The first also accepts `--panel 57`, `--panel 22` or `--panel 8`.

```sh
python -m benchmark.review_budget
python -m benchmark.compare_opposed
python -m benchmark.stress
```

For a full rebuild, prepare `../freshA`, `../freshB` and `../atlas` through [guided_test.py](GUIDED.md), and `../prospective` through [auto_compare.py](NEW_REGIONS.md). The scripts use saved Adaptive arrays and case geometry plus the bundled [eight irregular patches](../examples/eight.npz). The opposed replay reads the **published** five-answer rows from [review_budget.csv](../results/review_budget.csv) and checks the recomputed global metrics before scoring its alternative. Choose unused CSV paths.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.review_inputs --build .. --out work/review57.npz
python -m benchmark.review_budget --build .. --csv work/review_budget.csv
python -m benchmark.compare_opposed --build .. --csv work/opposed.csv
python -m benchmark.stress --build .. --csv work/stress.csv --workers 2
```
