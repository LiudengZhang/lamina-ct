# Automatic repair on 22 additional gaps

These 22 patches come from 14 previously sampled scan identifiers. No test target overlaps an earlier chart window on either native grid. PHerc0814 shares some approved rim vertices. ATLAS selections have separate physical bounding boxes. This study measures new locations on familiar scans. [Selection](../benchmark/NEW_REGIONS.md) · [Plan](../benchmark/AUTO_PROTOCOL.md) · [Checksums](auto.sha256)

All methods have the same approved collar and no simulated or manual marks. Each score uses all 1,600 hidden vertices. A score of 100 means full geometric credit under the forward metric. The score gives full credit within two voxels of the reference along its normal, dropping linearly to zero at half the nominal 122.2 µm layer spacing. Missing coverage earns zero. The experiment does not measure ink readability.

## What changed

The primary test adds [one CT registration step](../POLISH.md) to Adaptive. Its mean increase was 0.25 points with a loss of 5.49 points on one PHerc1447 patch. The secondary test uses [geometric blending](../BLEND.md) of Adaptive and Papyrus Fill CT. Compare that method with both inputs and their arithmetic mean. It requires a second proposal. Both extensions are experimental.

| Panel | N | ThinPlate | PF_CT | V1 | Adaptive | Polish | Mean | Blend |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All gaps | 22 | 85.719 | 94.038 | 94.862 | 96.017 | 96.271 | 95.623 | 96.938 |
| PHerc1447 | 5 | 89.677 | 83.231 | 88.382 | 92.628 | 92.109 | 88.279 | 94.761 |
| PHerc0814 | 5 | 76.331 | 93.499 | 94.686 | 95.269 | 95.358 | 95.420 | 94.971 |
| ATLAS | 12 | 87.982 | 98.765 | 97.634 | 97.740 | 98.385 | 98.767 | 98.664 |
| Scan means | 14 | 87.271 | 97.279 | 96.763 | 97.199 | 97.721 | 97.779 | 98.122 |
| Without PHerc1447 | 17 | 84.555 | 97.216 | 96.767 | 97.013 | 97.495 | 97.783 | 97.578 |
| Without PF warning | 21 | 85.439 | 94.708 | 95.542 | 96.652 | 96.936 | 96.260 | 97.463 |

The main row weights each gap equally. The last three rows are sensitivity checks. Scan means give equal weight to each of 14 scan identifiers. The overall difference between Blend and PF_CT is concentrated on PHerc1447. Without that scan the difference falls to 0.36 points and the arithmetic mean scores higher than Blend. One PHerc1447 proposal (04) carried a weak-support warning from Papyrus Fill. We kept it in the main table.

## Paired score changes

| Comparison | Mean | Median | Smallest | Largest | Win / tie / loss |
| --- | ---: | ---: | ---: | ---: | ---: |
| Polish − Adaptive | +0.254 | +0.124 | -5.491 | +4.168 | 13 / 0 / 9 |
| Polish − PF_CT | +2.233 | +0.432 | -2.387 | +15.553 | 14 / 0 / 8 |
| Blend − Adaptive | +0.921 | +0.166 | -1.472 | +4.470 | 15 / 0 / 7 |
| Blend − PF_CT | +2.900 | +0.613 | -2.079 | +20.512 | 16 / 0 / 6 |
| Blend − Mean | +1.315 | +0.094 | -1.719 | +12.510 | 13 / 0 / 9 |
| Adaptive − V1 | +1.155 | +0.000 | -0.462 | +8.239 | 9 / 10 / 3 |
| Adaptive − PF_CT | +1.979 | +0.267 | -4.857 | +16.042 | 12 / 0 / 10 |

## Large errors and coverage

Bad vertices are uncovered or reach the error cutoff. A patch fails the diagnostic when its bad fraction exceeds 10%. The automatic CT-based methods had no such failures here. A high average cannot exclude individual sheet jumps.

| Method | Mean bad % | Failures |
| --- | ---: | ---: |
| ThinPlate | 4.886 | 4 |
| PF_CT | 1.403 | 0 |
| V1 | 0.906 | 0 |
| Adaptive | 0.537 | 0 |
| Polish | 0.392 | 0 |
| Mean | 0.631 | 0 |
| Blend | 0.392 | 0 |

![Largest positive and negative changes for each new method with matching CT and XY views](auto.jpg)

The four examples show the extremes of Polish versus Adaptive and Blend versus PF_CT. PHerc1447 region 00 illustrates a limitation of comparing against a single CT method. The simple thin plate scored 99.89 there, higher than Blend.

## All 22 cases

| Case | ThinPlate | PF_CT | V1 | Adaptive | Polish | Mean | Blend |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `atlas_PHerc0175A_2` | 97.79 | 99.79 | 99.94 | 99.94 | 99.66 | 99.91 | 99.86 |
| `atlas_PHerc0175B_2` | 85.08 | 99.07 | 96.16 | 96.16 | 96.68 | 98.77 | 98.04 |
| `atlas_PHerc0191_2` | 87.06 | 98.65 | 99.04 | 99.04 | 99.35 | 99.63 | 99.30 |
| `atlas_PHerc0257_2` | 93.51 | 99.02 | 98.25 | 98.25 | 98.53 | 99.09 | 99.29 |
| `atlas_PHerc0306B_2` | 86.01 | 99.73 | 99.44 | 99.44 | 99.90 | 99.71 | 99.83 |
| `atlas_PHerc0343_2` | 82.63 | 98.52 | 95.75 | 95.75 | 96.71 | 98.21 | 98.30 |
| `atlas_PHerc0358_2` | 99.54 | 99.91 | 99.87 | 99.87 | 99.45 | 99.90 | 99.91 |
| `atlas_PHerc0483A_2` | 83.39 | 99.90 | 97.84 | 97.83 | 97.91 | 99.12 | 97.82 |
| `atlas_PHerc0483B_2` | 81.31 | 99.14 | 99.77 | 99.77 | 99.85 | 99.87 | 99.83 |
| `atlas_PHerc0490A_2` | 85.56 | 94.89 | 90.03 | 90.03 | 94.20 | 93.25 | 93.98 |
| `atlas_PHerc0490B_2` | 98.26 | 96.95 | 97.30 | 98.59 | 98.75 | 98.56 | 98.66 |
| `atlas_PHerc0800_2` | 75.65 | 99.61 | 98.22 | 98.22 | 99.63 | 99.19 | 99.17 |
| `pherc0814_46527__next_00` | 96.70 | 95.19 | 97.99 | 97.96 | 96.70 | 97.56 | 98.04 |
| `pherc0814_46527__next_01` | 74.97 | 95.45 | 94.55 | 94.09 | 93.72 | 94.99 | 94.08 |
| `pherc0814_46527__next_02` | 66.99 | 95.59 | 99.00 | 99.11 | 99.05 | 98.53 | 98.79 |
| `pherc0814_46527__next_03` | 64.43 | 86.49 | 89.50 | 89.50 | 92.41 | 88.95 | 88.59 |
| `pherc0814_46527__next_04` | 78.56 | 94.77 | 92.38 | 95.67 | 94.92 | 97.07 | 95.35 |
| `pherc1447_w062__next_00` | 99.89 | 76.64 | 84.44 | 92.68 | 91.47 | 84.64 | 97.15 |
| `pherc1447_w062__next_01` | 84.40 | 79.36 | 85.67 | 93.59 | 94.92 | 87.15 | 95.34 |
| `pherc1447_w062__next_02` | 72.48 | 82.27 | 96.00 | 97.50 | 92.01 | 89.71 | 96.03 |
| `pherc1447_w062__next_03` | 100.00 | 97.93 | 95.23 | 96.71 | 99.86 | 97.66 | 99.38 |
| `pherc1447_w062__next_04` | 91.60 | 79.96 | 80.56 | 82.66 | 82.30 | 82.23 | 85.91 |

## Development data

The earlier 90 patches were available for experimentation, including tuning the optical flow parameters and blend rule. Only the 22 patches above form the new comparison. The development scores below use the full 1,600-vertex mask. The older guided report uses a different scoring mask.

| Panel | N | ThinPlate | PF_CT | V1 | Adaptive | Polish | Mean | Blend |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All earlier | 90 | 80.336 | 89.058 | 90.196 | 91.911 | 93.044 | 91.562 | 93.023 |
| Earlier 57 | 57 | 85.559 | 92.540 | 91.794 | 92.725 | 93.909 | 93.591 | 94.448 |

[New regions](auto.csv) · [Development cases](auto_dev.csv) · [CLI round trip](auto_cli.csv) · [How to rerun](../benchmark/NEW_REGIONS.md)
