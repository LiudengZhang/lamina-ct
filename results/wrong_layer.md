# Sensitivity to a single depth error

Moving one simulated review mark by one nominal sheet spacing lowered the mean score from **96.184** to **84.893**. Omitting the strongest inconsistency above eight voxels gave **95.166** in the shifted trials. The same rule flagged 4 of 57 original repairs and gave **95.786** on the original panel.

**Ask the reviewer to recheck a flagged mark.** A valid correction can disagree with its neighbours. The omission experiment measures what would happen if the mark were discarded. The warning itself leaves every mark in place.

This exploratory stress test deliberately injects one large error. An offset by a nominal spacing need not land on another actual sheet. The results cannot establish how often a person will choose a wrong layer, how they will respond to a warning, or how much review time this costs.

## Scores and failures

The same 57 [guided cases](guided.md) contribute 494 eligible changes. We first average the 2–10 trials within each case, then give each case equal weight. The original measurements repeat across a case’s trials. The last row uses the identity of the injected mistake to show the effect of skipping just that mark.

| Evaluation | Score | Bad vertices | Failures |
| --- | ---: | ---: | ---: |
| Original Guide5 | 96.184 | 1.561% | 5.263% |
| Original with flagged mark omitted | 95.786 | 1.990% | 5.263% |
| One shifted mark | 84.893 | 7.878% | 8.686% |
| Shifted trial with flagged mark omitted | 95.166 | 2.205% | 6.711% |
| Known shifted mark omitted | 95.728 | 1.667% | 5.263% |

Every proposal uses the same 1,595 scored vertices per case, excluding all five planned sites. Scores range from 0 to 100 with higher values for closer agreement. A vertex counts as bad if uncovered or if its absolute normal error reaches half the nominal spacing. A trial fails if more than 10% of its vertices are bad. Failure percentages apply the threshold before averaging.

| Panel | Cases | Trials | Original | Original after omission | Shifted | Shifted after omission | Known mistake omitted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 57 | 494 | 96.184 | 95.786 | 84.893 | 95.166 | 95.728 |
| PHerc1447 | 16 | 121 | 92.120 | 90.699 | 81.550 | 90.004 | 91.500 |
| PHerc0814 | 15 | 139 | 97.458 | 97.458 | 86.088 | 96.585 | 97.014 |
| ATLAS | 26 | 234 | 97.951 | 97.951 | 86.262 | 97.525 | 97.588 |

## Warning outcomes

Original flag is the percentage of unperturbed cases with a warning. The three remaining percentages partition shifted trials. The rule checks each accepted mark against a prediction made from all other accepted marks. It can flag at most one site and never sees the reference or which site was shifted.

| Panel | Original flag | Shifted site flagged | Other site flagged | No flag |
| --- | ---: | ---: | ---: | ---: |
| All | 7.02% | 91.65% | 3.88% | 4.47% |
| PHerc1447 | 25.00% | 76.76% | 13.84% | 9.40% |
| PHerc0814 | 0.00% | 94.54% | 0.00% | 5.46% |
| ATLAS | 0.00% | 99.15% | 0.00% | 0.85% |

For audit, the raw counts across 494 trials were 468 shifted sites flagged, 12 other sites flagged and 14 trials with no flag. Those counts give extra weight to cases with more eligible changes. The tables use equal case weights.

### Warnings on the original responses

| Case | Site ID | Original | After omission | Change |
| --- | ---: | ---: | ---: | ---: |
| `pherc1447_w062__hole40_03` | 1 | 97.595 | 89.831 | -7.765 |
| `pherc1447_w062__hole40_05` | 1 | 62.283 | 60.405 | -1.878 |
| `pherc1447_w062__hole40_07` | 4 | 94.468 | 85.732 | -8.736 |
| `pherc1447_w062__hole40_14` | 1 | 70.065 | 65.705 | -4.361 |

## Protocol

Use the archived Adaptive mesh, five proposed sites and simulated half-voxel responses. For each accepted response try both signs of a single displacement of 122.2 µm converted to local voxels and rounded to the nearest half voxel. Keep only values within ±16 voxels, including the endpoints. This excludes 68 of 562 candidate changes without clipping. Leave all other responses and missing marks unchanged.

With at least three accepted marks, hold out each accepted site i in turn. Let J contain all remaining accepted sites, G be the plate Gram matrix and d the observed signed depths. Solve `G[J,J] c = d[J]` and compute `abs(d[i] − G[i,J] c)`. Flag the site with the largest discrepancy only if it strictly exceeds eight voxels. Exact ties go to the lowest planned site ID. Apply the rule once per proposal. Each omission recomputes the plate response from the remaining marks.

## Case means

The final column is the percentage of eligible trials in which the rule identified the shifted site.

| Case | Trials | Original | Original after omission | Shifted | Shifted after omission | Known mistake omitted | Shifted site flagged |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `pherc1447_w062__hole40_00` | 9 | 97.855 | 97.855 | 86.236 | 97.822 | 97.822 | 100.0% |
| `pherc1447_w062__hole40_01` | 10 | 99.506 | 99.506 | 87.484 | 99.472 | 99.472 | 100.0% |
| `pherc1447_w062__hole40_02` | 8 | 100.000 | 100.000 | 87.743 | 100.000 | 100.000 | 100.0% |
| `pherc1447_w062__hole40_03` | 9 | 97.595 | 89.831 | 85.027 | 95.287 | 95.761 | 88.9% |
| `pherc1447_w062__hole40_04` | 8 | 99.440 | 99.440 | 86.930 | 98.949 | 98.949 | 100.0% |
| `pherc1447_w062__hole40_05` | 4 | 62.283 | 60.405 | 60.194 | 61.491 | 61.611 | 25.0% |
| `pherc1447_w062__hole40_06` | 8 | 98.592 | 98.592 | 86.052 | 97.815 | 97.815 | 100.0% |
| `pherc1447_w062__hole40_07` | 7 | 94.468 | 85.732 | 84.547 | 79.376 | 92.841 | 14.3% |
| `pherc1447_w062__hole40_08` | 2 | 57.461 | 57.461 | 47.754 | 47.754 | 54.827 | 0.0% |
| `pherc1447_w062__hole40_09` | 8 | 99.092 | 99.092 | 87.478 | 99.039 | 99.039 | 100.0% |
| `pherc1447_w062__hole40_10` | 9 | 100.000 | 100.000 | 87.731 | 100.000 | 100.000 | 100.0% |
| `pherc1447_w062__hole40_11` | 10 | 100.000 | 100.000 | 88.159 | 100.000 | 100.000 | 100.0% |
| `pherc1447_w062__hole40_12` | 5 | 99.422 | 99.422 | 87.168 | 98.621 | 98.621 | 100.0% |
| `pherc1447_w062__hole40_13` | 9 | 98.143 | 98.143 | 86.276 | 97.717 | 97.717 | 100.0% |
| `pherc1447_w062__hole40_14` | 5 | 70.065 | 65.705 | 68.194 | 66.731 | 69.543 | 0.0% |
| `pherc1447_w062__hole40_15` | 10 | 100.000 | 100.000 | 87.834 | 99.982 | 99.982 | 100.0% |
| `pherc0814_46527__hole40_00` | 10 | 99.806 | 99.806 | 87.703 | 99.837 | 99.837 | 100.0% |
| `pherc0814_46527__hole40_01` | 10 | 98.087 | 98.087 | 85.788 | 97.584 | 97.584 | 100.0% |
| `pherc0814_46527__hole40_02` | 10 | 99.762 | 99.762 | 87.867 | 99.751 | 99.751 | 100.0% |
| `pherc0814_46527__hole40_03` | 9 | 93.333 | 93.333 | 83.220 | 92.413 | 93.067 | 88.9% |
| `pherc0814_46527__hole40_04` | 9 | 98.195 | 98.195 | 87.078 | 97.266 | 97.970 | 88.9% |
| `pherc0814_46527__hole40_05` | 10 | 99.880 | 99.880 | 87.744 | 99.844 | 99.844 | 100.0% |
| `pherc0814_46527__hole40_06` | 10 | 99.638 | 99.638 | 88.004 | 99.691 | 99.691 | 100.0% |
| `pherc0814_46527__hole40_07` | 9 | 96.443 | 96.443 | 85.189 | 94.611 | 95.698 | 88.9% |
| `pherc0814_46527__hole40_08` | 8 | 95.431 | 95.431 | 84.579 | 93.533 | 94.563 | 87.5% |
| `pherc0814_46527__hole40_09` | 10 | 93.258 | 93.258 | 82.784 | 92.371 | 92.371 | 100.0% |
| `pherc0814_46527__hole40_10` | 10 | 99.286 | 99.286 | 87.752 | 98.982 | 98.982 | 100.0% |
| `pherc0814_46527__hole40_11` | 10 | 98.532 | 98.532 | 86.753 | 98.359 | 98.359 | 100.0% |
| `pherc0814_46527__hole40_12` | 9 | 98.063 | 98.063 | 85.967 | 95.543 | 96.349 | 88.9% |
| `pherc0814_46527__hole40_13` | 8 | 99.999 | 99.999 | 88.029 | 96.637 | 98.776 | 75.0% |
| `pherc0814_46527__hole40_14` | 7 | 92.155 | 92.155 | 82.858 | 92.363 | 92.363 | 100.0% |
| `atlas_PHerc0175A_0` | 9 | 98.884 | 98.884 | 87.068 | 98.828 | 98.828 | 100.0% |
| `atlas_PHerc0175A_1` | 10 | 99.637 | 99.637 | 87.204 | 99.661 | 99.661 | 100.0% |
| `atlas_PHerc0175B_0` | 8 | 98.423 | 98.423 | 86.578 | 98.069 | 98.069 | 100.0% |
| `atlas_PHerc0175B_1` | 10 | 99.359 | 99.359 | 86.916 | 99.293 | 99.293 | 100.0% |
| `atlas_PHerc0191_0` | 9 | 98.291 | 98.291 | 86.406 | 98.200 | 98.200 | 100.0% |
| `atlas_PHerc0191_1` | 10 | 99.552 | 99.552 | 87.537 | 99.422 | 99.422 | 100.0% |
| `atlas_PHerc0257_0` | 10 | 92.836 | 92.836 | 82.011 | 92.157 | 92.157 | 100.0% |
| `atlas_PHerc0257_1` | 10 | 96.631 | 96.631 | 85.627 | 96.022 | 96.022 | 100.0% |
| `atlas_PHerc0268_0` | 9 | 99.486 | 99.486 | 87.315 | 99.486 | 99.486 | 100.0% |
| `atlas_PHerc0268_1` | 10 | 99.796 | 99.796 | 87.402 | 99.732 | 99.732 | 100.0% |
| `atlas_PHerc0306B_0` | 10 | 98.844 | 98.844 | 86.788 | 98.680 | 98.680 | 100.0% |
| `atlas_PHerc0306B_1` | 10 | 99.282 | 99.282 | 87.514 | 99.254 | 99.254 | 100.0% |
| `atlas_PHerc0343_0` | 9 | 96.209 | 96.209 | 84.453 | 95.875 | 95.875 | 100.0% |
| `atlas_PHerc0343_1` | 7 | 98.163 | 98.163 | 86.626 | 96.334 | 96.334 | 100.0% |
| `atlas_PHerc0358_0` | 9 | 99.400 | 99.400 | 88.142 | 98.245 | 99.145 | 88.9% |
| `atlas_PHerc0358_1` | 10 | 99.679 | 99.679 | 87.559 | 99.658 | 99.658 | 100.0% |
| `atlas_PHerc0483A_0` | 9 | 95.114 | 95.114 | 84.019 | 94.932 | 94.932 | 100.0% |
| `atlas_PHerc0483A_1` | 9 | 99.054 | 99.054 | 86.815 | 98.223 | 98.223 | 100.0% |
| `atlas_PHerc0483B_0` | 7 | 99.156 | 99.156 | 87.886 | 98.981 | 98.981 | 100.0% |
| `atlas_PHerc0483B_1` | 7 | 98.092 | 98.092 | 85.937 | 97.365 | 97.365 | 100.0% |
| `atlas_PHerc0490A_0` | 8 | 96.975 | 96.975 | 84.961 | 96.538 | 96.538 | 100.0% |
| `atlas_PHerc0490A_1` | 9 | 98.546 | 98.546 | 87.203 | 98.464 | 98.464 | 100.0% |
| `atlas_PHerc0490B_0` | 6 | 92.691 | 92.691 | 83.574 | 91.400 | 91.400 | 100.0% |
| `atlas_PHerc0490B_1` | 10 | 99.713 | 99.713 | 87.934 | 99.662 | 99.662 | 100.0% |
| `atlas_PHerc0800_0` | 10 | 97.473 | 97.473 | 85.416 | 97.398 | 97.398 | 100.0% |
| `atlas_PHerc0800_1` | 9 | 95.440 | 95.440 | 83.910 | 93.762 | 94.520 | 88.9% |

## Reproduce

After running [guided_test.py](../benchmark/guided_test.py) on all three panels, run the following from the repository root. The script needs the archived cases and guided outputs only. To regenerate just this report from the trial CSV, use `python benchmark/wrong_layer.py --report-only`.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmark/wrong_layer.py freshA freshB atlas
```

[Trial data](wrong_layer.csv) · [Simulation](../benchmark/wrong_layer.py) · [Warning rule](../lamina/consistency.py) · [Tests](../tests/test_consistency.py)

Site IDs in the CSV are zero-based indices in the planned list. A blank flag means no warning. All depths and offsets are in local CT voxels.
