# Guided surface repair on enclosed gaps

Each case hides 40 × 40 vertices inside a known 15-vertex rim. PHerc1447 and PHerc0814 contribute 31 cases. ATLAS contributes two cases for each of 13 scroll identifiers. The 57-case mean weights each case equally. The two development panels stay separate.

These measurements quantify agreement with published surfaces. Physical window sizes vary. Cases from the same scroll can be correlated, and the nine development tiles share borders. The depth corrections come from a simulation. Human accuracy, review time, ink readability and performance on open edges remain unmeasured.

## Five simulated review requests

Compared with the same Adaptive proposal before review, Guide5 scored higher on **49 of 57 new cases**, lower on 7 and the same on 1. The mean change was **+3.434 points**. The largest loss was -0.474 on `atlas_PHerc0175A_0`. The largest gain was +26.152 on `pherc1447_w062__hole40_12`.

Compared with a fixed pattern, automatic placement changed the mean by +0.047 points and the median by -0.042 points on the matched mask. The corrections helped on many squares with either pattern. The comparison gives little evidence for preferring automatic placement.

[Main comparisons](#main-comparisons) · [Paired changes](#paired-score-changes) · [All methods](#all-methods) · [Fixed sites](#site-placement-with-a-common-scoring-mask) · [By scroll](#by-scroll) · [All cases](#individual-cases)

## Main comparisons

Each cell gives the mean geometry score on a 0–100 scale and the number of failed cases in parentheses. Higher scores indicate closer agreement. Every method omits all five planned sites and scores the same 1,595 remaining vertices per case.

| Panel | Cases | PF_CT | V1 | Adaptive | Guide5 | Refit5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All new cases | 57 | 92.553 (5) | 91.822 (4) | 92.750 (5) | 96.184 (3) | 95.639 (3) |
| Fresh A + B | 31 | 88.069 (5) | 88.662 (4) | 90.318 (5) | 94.703 (3) | 93.676 (3) |
| ATLAS | 26 | 97.900 (0) | 95.590 (0) | 95.650 (0) | 97.951 (0) | 97.979 (0) |
| Development 24 | 24 | 81.153 (7) | 85.471 (4) | 89.509 (3) | 95.433 (3) | 93.615 (2) |
| Development 9 | 9 | 88.217 (0) | 92.847 (0) | 93.314 (1) | 98.114 (0) | 96.545 (0) |

The score gives full credit through two voxels of absolute normal error and decreases linearly to zero at half the nominal 122.2 µm layer spacing. Uncovered vertices also receive zero. A case fails when more than 10% of scored vertices are uncovered or reach that error cutoff. Bad % is the mean percentage of these vertices across cases.

ThinPlate uses only the rim. PF_CT is Papyrus Fill 0.5.0 in CT mode. V1 uses the original Lamina solver. Adaptive estimates a curvature penalty from the rim. All four run without simulated review.

Guide propagates corrections from the first one, three or five sites on Adaptive. The planner selects all sites before seeing any corrections. Each request returns the nearest reference intersection within ±16 voxels along the proposed normal, rounded to half a voxel. A miss still uses the request. Used / asked counts valid responses over attempted requests. Jitter adds a seeded random shift of +1 or −1 voxel to each response and clips to the same interval. Refit pins the same unperturbed corrections and runs V1 again.

## Paired score changes

Changes subtract the second method from the first within each case. Low and high are the smallest and largest paired differences in points. W / T / L counts wins, ties and losses for the first method. Ties require equal scores in the CSVs, which store five decimal places of precision. Displayed values use fewer decimals. Guide5 receives simulated reference information that V1, PF_CT and Adaptive lack. Compare Guide5 with Refit5 to hold the requested sites and responses fixed.

### All new cases · 57 cases

| First − second | Mean | Median | Low | High | W / T / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| V1 − PF_CT | -0.731 | -0.549 | -14.759 | +10.562 | 19 / 0 / 38 |
| Adaptive − PF_CT | +0.197 | -0.328 | -14.759 | +14.165 | 27 / 0 / 30 |
| Adaptive − V1 | +0.928 | +0.000 | -4.740 | +8.414 | 28 / 22 / 7 |
| Guide1 − Adaptive | +1.144 | +0.132 | -1.870 | +20.164 | 31 / 10 / 16 |
| Guide3 − Adaptive | +2.362 | +0.941 | -1.852 | +25.559 | 45 / 2 / 10 |
| Guide5 − Adaptive | +3.434 | +1.765 | -0.474 | +26.152 | 49 / 1 / 7 |
| Guide5 − V1 | +4.362 | +2.196 | -2.191 | +34.566 | 51 / 0 / 6 |
| Guide5 − PF_CT | +3.632 | +1.165 | -5.762 | +36.698 | 40 / 0 / 17 |
| Guide5 − Refit5 | +0.546 | +0.045 | -2.953 | +6.746 | 31 / 0 / 26 |
| Jitter5 − Adaptive | +3.170 | +1.086 | -2.186 | +26.046 | 45 / 1 / 11 |
| Guide5 − Jitter5 | +0.264 | +0.104 | -0.971 | +2.413 | 39 / 2 / 16 |

### Fresh A + B · 31 cases

| First − second | Mean | Median | Low | High | W / T / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| V1 − PF_CT | +0.593 | +0.180 | -11.114 | +10.562 | 16 / 0 / 15 |
| Adaptive − PF_CT | +2.250 | +1.016 | -8.412 | +14.165 | 24 / 0 / 7 |
| Adaptive − V1 | +1.656 | +1.346 | -4.740 | +8.414 | 24 / 1 / 6 |
| Guide1 − Adaptive | +1.502 | +0.184 | -1.793 | +20.164 | 18 / 6 / 7 |
| Guide3 − Adaptive | +3.071 | +1.194 | -1.852 | +25.559 | 26 / 2 / 3 |
| Guide5 − Adaptive | +4.385 | +2.256 | -0.285 | +26.152 | 27 / 1 / 3 |
| Guide5 − V1 | +6.041 | +2.399 | -2.191 | +34.566 | 29 / 0 / 2 |
| Guide5 − PF_CT | +6.634 | +3.424 | +0.053 | +36.698 | 31 / 0 / 0 |
| Guide5 − Refit5 | +1.027 | +0.650 | -2.953 | +6.746 | 20 / 0 / 11 |
| Jitter5 − Adaptive | +4.074 | +1.771 | -2.186 | +26.046 | 25 / 1 / 5 |
| Guide5 − Jitter5 | +0.310 | +0.104 | -0.836 | +2.413 | 22 / 2 / 7 |

### ATLAS · 26 cases

| First − second | Mean | Median | Low | High | W / T / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| V1 − PF_CT | -2.309 | -0.811 | -14.759 | +3.708 | 3 / 0 / 23 |
| Adaptive − PF_CT | -2.250 | -0.861 | -14.759 | +3.708 | 3 / 0 / 23 |
| Adaptive − V1 | +0.060 | +0.000 | -0.921 | +1.211 | 4 / 21 / 1 |
| Guide1 − Adaptive | +0.716 | +0.025 | -1.870 | +7.087 | 13 / 4 / 9 |
| Guide3 − Adaptive | +1.517 | +0.665 | -1.754 | +8.196 | 19 / 0 / 7 |
| Guide5 − Adaptive | +2.301 | +1.478 | -0.474 | +8.997 | 22 / 0 / 4 |
| Guide5 − V1 | +2.361 | +1.187 | -0.474 | +8.997 | 22 / 0 / 4 |
| Guide5 − PF_CT | +0.051 | -0.266 | -5.762 | +4.763 | 9 / 0 / 17 |
| Guide5 − Refit5 | -0.028 | -0.090 | -1.368 | +2.270 | 11 / 0 / 15 |
| Jitter5 − Adaptive | +2.093 | +0.970 | -0.749 | +9.968 | 20 / 0 / 6 |
| Guide5 − Jitter5 | +0.208 | +0.106 | -0.971 | +1.703 | 17 / 0 / 9 |

### Development 24 · 24 cases

| First − second | Mean | Median | Low | High | W / T / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| V1 − PF_CT | +4.318 | +2.959 | -10.714 | +31.600 | 17 / 0 / 7 |
| Adaptive − PF_CT | +8.357 | +4.264 | -12.403 | +43.863 | 19 / 0 / 5 |
| Adaptive − V1 | +4.039 | +0.565 | -5.610 | +38.806 | 15 / 3 / 6 |
| Guide1 − Adaptive | +2.560 | +1.019 | -4.779 | +15.430 | 16 / 3 / 5 |
| Guide3 − Adaptive | +4.186 | +3.040 | -0.992 | +15.217 | 21 / 1 / 2 |
| Guide5 − Adaptive | +5.923 | +5.001 | -0.224 | +17.741 | 22 / 1 / 1 |
| Guide5 − V1 | +9.962 | +7.270 | +0.290 | +38.924 | 24 / 0 / 0 |
| Guide5 − PF_CT | +14.280 | +7.852 | +1.174 | +46.527 | 24 / 0 / 0 |
| Guide5 − Refit5 | +1.817 | +0.785 | -2.321 | +10.625 | 20 / 0 / 4 |
| Jitter5 − Adaptive | +5.466 | +4.628 | -0.495 | +17.444 | 22 / 0 / 2 |
| Guide5 − Jitter5 | +0.458 | +0.269 | -0.193 | +2.472 | 19 / 0 / 5 |

### Development 9 · 9 cases

| First − second | Mean | Median | Low | High | W / T / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| V1 − PF_CT | +4.630 | +3.419 | -1.752 | +15.665 | 7 / 0 / 2 |
| Adaptive − PF_CT | +5.097 | +6.526 | -4.413 | +15.776 | 6 / 0 / 3 |
| Adaptive − V1 | +0.468 | +0.708 | -7.006 | +8.049 | 6 / 0 / 3 |
| Guide1 − Adaptive | +2.573 | +1.945 | -1.285 | +9.616 | 6 / 0 / 3 |
| Guide3 − Adaptive | +3.803 | +3.686 | -1.135 | +9.612 | 8 / 0 / 1 |
| Guide5 − Adaptive | +4.799 | +3.552 | +0.211 | +10.135 | 9 / 0 / 0 |
| Guide5 − V1 | +5.267 | +3.663 | +0.920 | +11.859 | 9 / 0 / 0 |
| Guide5 − PF_CT | +9.897 | +7.847 | +5.039 | +19.328 | 9 / 0 / 0 |
| Guide5 − Refit5 | +1.569 | +0.989 | +0.284 | +6.862 | 9 / 0 / 0 |
| Jitter5 − Adaptive | +4.471 | +3.087 | -0.990 | +9.790 | 8 / 0 / 1 |
| Guide5 − Jitter5 | +0.328 | +0.379 | -0.706 | +1.201 | 7 / 0 / 2 |

## All methods

Each row reports the mean score, failed case count, mean bad percentage and simulated responses received.

### All new cases · 57 cases

| Method | Score | Failures | Bad % | Used / asked |
| --- | ---: | ---: | ---: | ---: |
| ThinPlate | 85.627 | 12 | 5.645 | — |
| PF_CT | 92.553 | 5 | 3.126 | — |
| V1 | 91.822 | 4 | 3.011 | — |
| Adaptive | 92.750 | 5 | 2.529 | — |
| Guide1 | 93.894 | 3 | 2.151 | 56/57 |
| Guide3 | 95.112 | 3 | 1.779 | 167/171 |
| Guide5 | 96.184 | 3 | 1.561 | 281/285 |
| Jitter1 | 93.642 | 4 | 2.246 | 56/57 |
| Jitter3 | 94.996 | 3 | 1.785 | 167/171 |
| Jitter5 | 95.921 | 3 | 1.546 | 281/285 |
| Refit1 | 93.362 | 3 | 2.473 | 56/57 |
| Refit5 | 95.639 | 3 | 1.736 | 281/285 |

### Fresh A + B · 31 cases

| Method | Score | Failures | Bad % | Used / asked |
| --- | ---: | ---: | ---: | ---: |
| ThinPlate | 84.272 | 10 | 7.987 | — |
| PF_CT | 88.069 | 5 | 5.663 | — |
| V1 | 88.662 | 4 | 5.078 | — |
| Adaptive | 90.318 | 5 | 4.215 | — |
| Guide1 | 91.820 | 3 | 3.614 | 30/31 |
| Guide3 | 93.389 | 3 | 3.167 | 89/93 |
| Guide5 | 94.703 | 3 | 2.759 | 151/155 |
| Jitter1 | 91.607 | 4 | 3.744 | 30/31 |
| Jitter3 | 93.192 | 3 | 3.191 | 89/93 |
| Jitter5 | 94.392 | 3 | 2.749 | 151/155 |
| Refit1 | 90.505 | 3 | 4.255 | 30/31 |
| Refit5 | 93.676 | 3 | 3.066 | 151/155 |

### ATLAS · 26 cases

| Method | Score | Failures | Bad % | Used / asked |
| --- | ---: | ---: | ---: | ---: |
| ThinPlate | 87.241 | 2 | 2.853 | — |
| PF_CT | 97.900 | 0 | 0.101 | — |
| V1 | 95.590 | 0 | 0.545 | — |
| Adaptive | 95.650 | 0 | 0.518 | — |
| Guide1 | 96.366 | 0 | 0.408 | 26/26 |
| Guide3 | 97.167 | 0 | 0.123 | 78/78 |
| Guide5 | 97.951 | 0 | 0.133 | 130/130 |
| Jitter1 | 96.068 | 0 | 0.461 | 26/26 |
| Jitter3 | 97.147 | 0 | 0.109 | 78/78 |
| Jitter5 | 97.743 | 0 | 0.113 | 130/130 |
| Refit1 | 96.768 | 0 | 0.347 | 26/26 |
| Refit5 | 97.979 | 0 | 0.150 | 130/130 |

### Development 24 · 24 cases

| Method | Score | Failures | Bad % | Used / asked |
| --- | ---: | ---: | ---: | ---: |
| ThinPlate | 71.570 | 16 | 17.646 | — |
| PF_CT | 81.153 | 7 | 8.715 | — |
| V1 | 85.471 | 4 | 5.901 | — |
| Adaptive | 89.509 | 3 | 4.190 | — |
| Guide1 | 92.069 | 3 | 3.610 | 23/24 |
| Guide3 | 93.696 | 3 | 2.753 | 70/72 |
| Guide5 | 95.433 | 3 | 1.928 | 117/120 |
| Jitter1 | 92.057 | 3 | 3.545 | 23/24 |
| Jitter3 | 93.642 | 3 | 2.717 | 70/72 |
| Jitter5 | 94.975 | 2 | 1.954 | 117/120 |
| Refit1 | 88.736 | 3 | 4.723 | 23/24 |
| Refit5 | 93.615 | 2 | 2.262 | 117/120 |

### Development 9 · 9 cases

| Method | Score | Failures | Bad % | Used / asked |
| --- | ---: | ---: | ---: | ---: |
| ThinPlate | 71.071 | 6 | 17.618 | — |
| PF_CT | 88.217 | 0 | 2.090 | — |
| V1 | 92.847 | 0 | 0.975 | — |
| Adaptive | 93.314 | 1 | 1.595 | — |
| Guide1 | 95.887 | 0 | 1.080 | 9/9 |
| Guide3 | 97.117 | 0 | 0.641 | 27/27 |
| Guide5 | 98.114 | 0 | 0.641 | 45/45 |
| Jitter1 | 94.994 | 0 | 1.003 | 9/9 |
| Jitter3 | 96.488 | 0 | 0.578 | 27/27 |
| Jitter5 | 97.785 | 0 | 0.571 | 45/45 |
| Refit1 | 94.103 | 0 | 0.899 | 9/9 |
| Refit5 | 96.545 | 0 | 0.697 | 45/45 |

## Site placement with a common scoring mask

Fixed1 uses the centre at zero-based row 35 and column 35. Fixed5 adds all four combinations of rows and columns 25 and 45. Both policies use the same Adaptive mesh, normal intersections, rounding and correction propagation. The control excludes the union of the two five-site lists at every budget. Only compare scores within this control because its mask differs from the main comparison.

### All new cases · 57 cases · 1590–1591 scored vertices per case

| Method | Score | Failures | Bad % | Used / asked |
| --- | ---: | ---: | ---: | ---: |
| Adaptive | 92.766 | 5 | 2.520 | — |
| Guide1 | 93.910 | 3 | 2.146 | 56/57 |
| Fixed1 | 93.796 | 3 | 2.218 | 56/57 |
| Guide5 | 96.187 | 3 | 1.561 | 281/285 |
| Fixed5 | 96.141 | 3 | 1.510 | 283/285 |

| First − second | Mean | Median | Low | High | W / T / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| Guide1 − Fixed1 | +0.114 | +0.000 | -2.206 | +3.711 | 8 / 45 / 4 |
| Guide5 − Fixed5 | +0.047 | -0.042 | -3.072 | +3.683 | 23 / 4 / 30 |
| Guide5 − Adaptive | +3.422 | +1.770 | -0.511 | +26.108 | 49 / 1 / 7 |
| Fixed5 − Adaptive | +3.375 | +1.812 | -2.034 | +23.829 | 51 / 1 / 5 |

### Fresh A + B · 31 cases · 1590–1591 scored vertices per case

| Method | Score | Failures | Bad % | Used / asked |
| --- | ---: | ---: | ---: | ---: |
| Adaptive | 90.339 | 5 | 4.199 | — |
| Guide1 | 91.840 | 3 | 3.605 | 30/31 |
| Fixed1 | 91.753 | 3 | 3.629 | 30/31 |
| Guide5 | 94.703 | 3 | 2.759 | 151/155 |
| Fixed5 | 94.700 | 3 | 2.658 | 153/155 |

| First − second | Mean | Median | Low | High | W / T / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| Guide1 − Fixed1 | +0.087 | +0.000 | -1.018 | +3.428 | 4 / 25 / 2 |
| Guide5 − Fixed5 | +0.004 | +0.000 | -2.389 | +3.683 | 12 / 4 / 15 |
| Guide5 − Adaptive | +4.365 | +2.232 | -0.382 | +26.108 | 27 / 1 / 3 |
| Fixed5 − Adaptive | +4.361 | +2.240 | -0.534 | +23.829 | 27 / 1 / 3 |

### ATLAS · 26 cases · 1590–1591 scored vertices per case

| Method | Score | Failures | Bad % | Used / asked |
| --- | ---: | ---: | ---: | ---: |
| Adaptive | 95.659 | 0 | 0.517 | — |
| Guide1 | 96.377 | 0 | 0.406 | 26/26 |
| Fixed1 | 96.232 | 0 | 0.534 | 26/26 |
| Guide5 | 97.957 | 0 | 0.133 | 130/130 |
| Fixed5 | 97.859 | 0 | 0.140 | 130/130 |

| First − second | Mean | Median | Low | High | W / T / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| Guide1 − Fixed1 | +0.146 | +0.000 | -2.206 | +3.711 | 4 / 20 / 2 |
| Guide5 − Fixed5 | +0.098 | -0.047 | -3.072 | +2.135 | 11 / 0 / 15 |
| Guide5 − Adaptive | +2.297 | +1.463 | -0.511 | +9.037 | 22 / 0 / 4 |
| Fixed5 − Adaptive | +2.199 | +1.202 | -2.034 | +9.149 | 24 / 0 / 2 |

### Development 24 · 24 cases · 1590–1591 scored vertices per case

| Method | Score | Failures | Bad % | Used / asked |
| --- | ---: | ---: | ---: | ---: |
| Adaptive | 89.521 | 3 | 4.186 | — |
| Guide1 | 92.088 | 3 | 3.602 | 23/24 |
| Fixed1 | 92.248 | 3 | 3.324 | 23/24 |
| Guide5 | 95.435 | 3 | 1.928 | 117/120 |
| Fixed5 | 95.596 | 3 | 1.862 | 118/120 |

| First − second | Mean | Median | Low | High | W / T / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| Guide1 − Fixed1 | -0.160 | +0.000 | -3.872 | +0.039 | 1 / 22 / 1 |
| Guide5 − Fixed5 | -0.161 | +0.018 | -3.392 | +1.209 | 13 / 2 / 9 |
| Guide5 − Adaptive | +5.914 | +5.006 | -0.225 | +17.699 | 22 / 1 / 1 |
| Fixed5 − Adaptive | +6.075 | +4.768 | -0.084 | +18.407 | 22 / 1 / 1 |

### Development 9 · 9 cases · 1590–1591 scored vertices per case

| Method | Score | Failures | Bad % | Used / asked |
| --- | ---: | ---: | ---: | ---: |
| Adaptive | 93.328 | 1 | 1.592 | — |
| Guide1 | 95.902 | 0 | 1.075 | 9/9 |
| Fixed1 | 95.953 | 0 | 1.075 | 9/9 |
| Guide5 | 98.119 | 0 | 0.636 | 45/45 |
| Fixed5 | 98.335 | 0 | 0.391 | 45/45 |

| First − second | Mean | Median | Low | High | W / T / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| Guide1 − Fixed1 | -0.051 | +0.000 | -0.459 | +0.000 | 0 / 8 / 1 |
| Guide5 − Fixed5 | -0.216 | -0.107 | -1.430 | +1.172 | 4 / 0 / 5 |
| Guide5 − Adaptive | +4.792 | +3.552 | +0.211 | +10.120 | 9 / 0 / 0 |
| Fixed5 − Adaptive | +5.008 | +3.659 | +0.770 | +10.497 | 9 / 0 / 0 |

## By scroll

Scores show failure counts in parentheses. Columns marked Common use the matched control mask. The second table in each group reports mean paired changes in points and W / T / L.

### Fresh A + B

| Scroll | Cases | PF_CT | V1 | Adaptive | Guide5 | Refit5 | Common Guide5 | Common Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PHerc0814 | 15 | 93.022 (0) | 92.920 (0) | 93.186 (0) | 97.458 (0) | 97.338 (0) | 97.456 (0) | 97.382 (0) |
| PHerc1447 | 16 | 83.425 (5) | 84.670 (4) | 87.630 (5) | 92.120 (3) | 90.242 (3) | 92.123 (3) | 92.185 (3) |

| Scroll | V1 − PF_CT | Adaptive − PF_CT | Adaptive − V1 | Guide5 − Adaptive | Guide5 − Refit5 | Guide5 − Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PHerc0814 | -0.102 (6 / 0 / 9) | +0.164 (9 / 0 / 6) | +0.266 (8 / 1 / 6) | +4.272 (14 / 0 / 1) | +0.119 (7 / 0 / 8) | +0.074 (6 / 0 / 9) |
| PHerc1447 | +1.246 (10 / 0 / 6) | +4.205 (15 / 0 / 1) | +2.960 (16 / 0 / 0) | +4.490 (13 / 1 / 2) | +1.878 (13 / 0 / 3) | -0.062 (6 / 4 / 6) |

### ATLAS

| Scroll | Cases | PF_CT | V1 | Adaptive | Guide5 | Refit5 | Common Guide5 | Common Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PHerc0175A | 2 | 99.733 (0) | 99.563 (0) | 99.563 (0) | 99.261 (0) | 99.672 (0) | 99.260 (0) | 98.727 (0) |
| PHerc0175B | 2 | 98.596 (0) | 97.218 (0) | 97.218 (0) | 98.891 (0) | 99.447 (0) | 98.915 (0) | 96.813 (0) |
| PHerc0191 | 2 | 98.881 (0) | 98.501 (0) | 98.040 (0) | 98.921 (0) | 99.189 (0) | 98.919 (0) | 99.020 (0) |
| PHerc0257 | 2 | 94.236 (0) | 90.884 (0) | 91.490 (0) | 94.734 (0) | 93.985 (0) | 94.731 (0) | 93.796 (0) |
| PHerc0268 | 2 | 99.922 (0) | 98.882 (0) | 99.022 (0) | 99.641 (0) | 99.389 (0) | 99.644 (0) | 99.829 (0) |
| PHerc0306B | 2 | 99.605 (0) | 98.789 (0) | 98.789 (0) | 99.063 (0) | 98.934 (0) | 99.073 (0) | 99.301 (0) |
| PHerc0343 | 2 | 97.637 (0) | 91.001 (0) | 91.489 (0) | 97.186 (0) | 97.600 (0) | 97.196 (0) | 98.205 (0) |
| PHerc0358 | 2 | 97.987 (0) | 98.663 (0) | 98.663 (0) | 99.540 (0) | 99.561 (0) | 99.541 (0) | 99.249 (0) |
| PHerc0483A | 2 | 96.131 (0) | 95.032 (0) | 95.032 (0) | 97.084 (0) | 97.445 (0) | 97.077 (0) | 97.546 (0) |
| PHerc0483B | 2 | 96.771 (0) | 93.217 (0) | 93.221 (0) | 98.624 (0) | 98.242 (0) | 98.622 (0) | 98.702 (0) |
| PHerc0490A | 2 | 95.722 (0) | 96.573 (0) | 96.573 (0) | 97.761 (0) | 97.616 (0) | 97.769 (0) | 97.608 (0) |
| PHerc0490B | 2 | 99.177 (0) | 91.579 (0) | 91.579 (0) | 96.202 (0) | 94.996 (0) | 96.218 (0) | 95.406 (0) |
| PHerc0800 | 2 | 98.296 (0) | 92.769 (0) | 92.769 (0) | 96.456 (0) | 97.656 (0) | 96.472 (0) | 97.960 (0) |

| Scroll | V1 − PF_CT | Adaptive − PF_CT | Adaptive − V1 | Guide5 − Adaptive | Guide5 − Refit5 | Guide5 − Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PHerc0175A | -0.170 (0 / 0 / 2) | -0.170 (0 / 0 / 2) | +0.000 (0 / 2 / 0) | -0.302 (0 / 0 / 2) | -0.411 (0 / 0 / 2) | +0.533 (1 / 0 / 1) |
| PHerc0175B | -1.378 (0 / 0 / 2) | -1.378 (0 / 0 / 2) | +0.000 (0 / 2 / 0) | +1.673 (2 / 0 / 0) | -0.555 (0 / 0 / 2) | +2.102 (2 / 0 / 0) |
| PHerc0191 | -0.380 (0 / 0 / 2) | -0.841 (0 / 0 / 2) | -0.461 (0 / 1 / 1) | +0.881 (1 / 0 / 1) | -0.268 (0 / 0 / 2) | -0.101 (0 / 0 / 2) |
| PHerc0257 | -3.352 (0 / 0 / 2) | -2.747 (0 / 0 / 2) | +0.606 (1 / 1 / 0) | +3.244 (2 / 0 / 0) | +0.749 (1 / 0 / 1) | +0.935 (2 / 0 / 0) |
| PHerc0268 | -1.040 (0 / 0 / 2) | -0.900 (0 / 0 / 2) | +0.140 (1 / 1 / 0) | +0.619 (2 / 0 / 0) | +0.252 (2 / 0 / 0) | -0.186 (0 / 0 / 2) |
| PHerc0306B | -0.816 (0 / 0 / 2) | -0.816 (0 / 0 / 2) | +0.000 (0 / 2 / 0) | +0.275 (2 / 0 / 0) | +0.129 (1 / 0 / 1) | -0.228 (1 / 0 / 1) |
| PHerc0343 | -6.636 (0 / 0 / 2) | -6.149 (0 / 0 / 2) | +0.487 (1 / 1 / 0) | +5.697 (2 / 0 / 0) | -0.415 (1 / 0 / 1) | -1.009 (1 / 0 / 1) |
| PHerc0358 | +0.676 (1 / 0 / 1) | +0.676 (1 / 0 / 1) | +0.000 (0 / 2 / 0) | +0.877 (2 / 0 / 0) | -0.022 (1 / 0 / 1) | +0.292 (1 / 0 / 1) |
| PHerc0483A | -1.099 (1 / 0 / 1) | -1.099 (1 / 0 / 1) | +0.000 (0 / 2 / 0) | +2.052 (2 / 0 / 0) | -0.361 (0 / 0 / 2) | -0.469 (0 / 0 / 2) |
| PHerc0483B | -3.554 (0 / 0 / 2) | -3.550 (0 / 0 / 2) | +0.004 (1 / 1 / 0) | +5.403 (2 / 0 / 0) | +0.382 (1 / 0 / 1) | -0.080 (1 / 0 / 1) |
| PHerc0490A | +0.851 (1 / 0 / 1) | +0.851 (1 / 0 / 1) | +0.000 (0 / 2 / 0) | +1.187 (2 / 0 / 0) | +0.145 (2 / 0 / 0) | +0.162 (1 / 0 / 1) |
| PHerc0490B | -7.598 (0 / 0 / 2) | -7.598 (0 / 0 / 2) | +0.000 (0 / 2 / 0) | +4.623 (2 / 0 / 0) | +1.206 (2 / 0 / 0) | +0.812 (1 / 0 / 1) |
| PHerc0800 | -5.527 (0 / 0 / 2) | -5.527 (0 / 0 / 2) | +0.000 (0 / 2 / 0) | +3.687 (1 / 0 / 1) | -1.199 (0 / 0 / 2) | -1.488 (0 / 0 / 2) |

### Development 24

| Scroll | Cases | PF_CT | V1 | Adaptive | Guide5 | Refit5 | Common Guide5 | Common Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PHerc0841 | 12 | 78.952 (5) | 82.175 (3) | 90.258 (2) | 95.795 (2) | 92.971 (1) | 95.803 (2) | 95.908 (2) |
| PHerc1667 | 12 | 83.353 (2) | 88.766 (1) | 88.760 (1) | 95.070 (1) | 94.260 (1) | 95.067 (1) | 95.284 (1) |

| Scroll | V1 − PF_CT | Adaptive − PF_CT | Adaptive − V1 | Guide5 − Adaptive | Guide5 − Refit5 | Guide5 − Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PHerc0841 | +3.223 (7 / 0 / 5) | +11.307 (9 / 0 / 3) | +8.083 (9 / 1 / 2) | +5.537 (10 / 1 / 1) | +2.824 (11 / 0 / 1) | -0.105 (7 / 2 / 3) |
| PHerc1667 | +5.413 (10 / 0 / 2) | +5.407 (10 / 0 / 2) | -0.006 (6 / 2 / 4) | +6.310 (12 / 0 / 0) | +0.810 (9 / 0 / 3) | -0.217 (6 / 0 / 6) |

### Development 9

| Scroll | Cases | PF_CT | V1 | Adaptive | Guide5 | Refit5 | Common Guide5 | Common Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PHerc1667 | 9 | 88.217 (0) | 92.847 (0) | 93.314 (1) | 98.114 (0) | 96.545 (0) | 98.119 (0) | 98.335 (0) |

| Scroll | V1 − PF_CT | Adaptive − PF_CT | Adaptive − V1 | Guide5 − Adaptive | Guide5 − Refit5 | Guide5 − Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PHerc1667 | +4.630 (7 / 0 / 2) | +5.097 (6 / 0 / 3) | +0.468 (6 / 0 / 3) | +4.799 (9 / 0 / 0) | +1.569 (9 / 0 / 0) | -0.216 (4 / 0 / 5) |

## Individual cases

Bold scores indicate failures. The first five scores use the main mask. Δ is Guide5 minus Adaptive. The last two scores use the common control mask.

### Fresh A + B

| Case | PF_CT | V1 | Adaptive | Guide5 | Refit5 | Δ | Common Guide5 | Common Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `pherc1447_w062__hole40_00` | 96.75 | 97.80 | 98.14 | 97.85 | 98.53 | -0.285 | 97.86 | 98.72 |
| `pherc1447_w062__hole40_01` | 96.08 | 97.31 | 98.74 | 99.51 | 97.70 | +0.766 | 99.50 | 98.77 |
| `pherc1447_w062__hole40_02` | 97.44 | 90.96 | 97.04 | 100.00 | 98.69 | +2.961 | 100.00 | 100.00 |
| `pherc1447_w062__hole40_03` | **76.14** | 86.70 | 90.31 | 97.60 | 94.09 | +7.289 | 97.61 | 99.29 |
| `pherc1447_w062__hole40_04` | 96.38 | 95.90 | 96.98 | 99.44 | 98.64 | +2.456 | 99.44 | 99.16 |
| `pherc1447_w062__hole40_05` | **54.55** | **56.65** | **59.90** | **62.28** | **60.97** | +2.386 | **62.26** | **63.40** |
| `pherc1447_w062__hole40_06` | 84.50 | 83.95 | 91.38 | 98.59 | 94.58 | +7.211 | 98.60 | 98.64 |
| `pherc1447_w062__hole40_07` | 80.52 | 78.92 | **82.74** | 94.47 | 95.28 | +11.725 | 94.45 | 93.41 |
| `pherc1447_w062__hole40_08` | **46.56** | **47.77** | **49.27** | **57.46** | **59.33** | +8.186 | **57.50** | **59.89** |
| `pherc1447_w062__hole40_09` | 97.93 | 98.13 | 98.28 | 99.09 | 99.05 | +0.811 | 99.10 | 99.58 |
| `pherc1447_w062__hole40_10` | 98.90 | 98.89 | 99.82 | 100.00 | 99.74 | +0.184 | 100.00 | 100.00 |
| `pherc1447_w062__hole40_11` | 99.33 | 97.76 | 100.00 | 100.00 | 97.52 | +0.000 | 100.00 | 100.00 |
| `pherc1447_w062__hole40_12` | **62.72** | **64.86** | **73.27** | 99.42 | 93.21 | +26.152 | 99.42 | 97.14 |
| `pherc1447_w062__hole40_13` | 84.18 | 91.99 | 95.89 | 98.14 | 93.74 | +2.256 | 98.17 | 97.04 |
| `pherc1447_w062__hole40_14` | **64.46** | **68.62** | **70.33** | **70.07** | **63.32** | -0.268 | **70.05** | **69.90** |
| `pherc1447_w062__hole40_15` | 98.35 | 98.53 | 99.99 | 100.00 | 99.49 | +0.011 | 100.00 | 100.00 |
| `pherc0814_46527__hole40_00` | 99.55 | 97.41 | 99.95 | 99.81 | 99.16 | -0.141 | 99.81 | 99.72 |
| `pherc0814_46527__hole40_01` | 96.06 | 93.14 | 94.48 | 98.09 | 96.33 | +3.603 | 98.10 | 96.75 |
| `pherc0814_46527__hole40_02` | 98.18 | 98.62 | 98.57 | 99.76 | 99.77 | +1.189 | 99.76 | 99.81 |
| `pherc0814_46527__hole40_03` | 84.31 | 91.38 | 91.38 | 93.33 | 93.72 | +1.952 | 93.32 | 93.98 |
| `pherc0814_46527__hole40_04` | 98.14 | 96.58 | 97.73 | 98.19 | 98.26 | +0.462 | 98.19 | 98.74 |
| `pherc0814_46527__hole40_05` | 99.45 | 99.37 | 99.79 | 99.88 | 99.17 | +0.088 | 99.88 | 100.00 |
| `pherc0814_46527__hole40_06` | 89.84 | 99.73 | 99.02 | 99.64 | 99.78 | +0.615 | 99.64 | 99.83 |
| `pherc0814_46527__hole40_07` | 95.46 | 89.78 | 89.47 | 96.44 | 97.62 | +6.978 | 96.44 | 96.02 |
| `pherc0814_46527__hole40_08` | 91.93 | 80.82 | 83.52 | 95.43 | 95.16 | +11.908 | 95.43 | 91.74 |
| `pherc0814_46527__hole40_09` | 89.69 | 95.45 | 90.71 | 93.26 | 96.21 | +2.549 | 93.24 | 93.56 |
| `pherc0814_46527__hole40_10` | 90.82 | 96.96 | 97.49 | 99.29 | 98.53 | +1.800 | 99.29 | 99.80 |
| `pherc0814_46527__hole40_11` | 97.87 | 97.29 | 98.38 | 98.53 | 98.71 | +0.148 | 98.53 | 98.37 |
| `pherc0814_46527__hole40_12` | 76.95 | 78.45 | 83.51 | 98.06 | 94.32 | +14.552 | 98.06 | 98.45 |
| `pherc0814_46527__hole40_13` | 95.33 | 92.25 | 89.18 | 100.00 | 99.02 | +10.824 | 100.00 | 99.82 |
| `pherc0814_46527__hole40_14` | 91.73 | 86.56 | 84.60 | 92.16 | 94.31 | +7.554 | 92.16 | 94.15 |

### ATLAS

| Case | PF_CT | V1 | Adaptive | Guide5 | Refit5 | Δ | Common Guide5 | Common Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `atlas_PHerc0175A_0` | 99.69 | 99.36 | 99.36 | 98.88 | 99.58 | -0.474 | 98.88 | 97.63 |
| `atlas_PHerc0175A_1` | 99.78 | 99.77 | 99.77 | 99.64 | 99.76 | -0.130 | 99.64 | 99.82 |
| `atlas_PHerc0175B_0` | 97.31 | 95.16 | 95.16 | 98.42 | 99.38 | +3.259 | 98.44 | 96.37 |
| `atlas_PHerc0175B_1` | 99.89 | 99.27 | 99.27 | 99.36 | 99.51 | +0.087 | 99.39 | 97.26 |
| `atlas_PHerc0191_0` | 97.88 | 97.45 | 96.53 | 98.29 | 98.75 | +1.765 | 98.29 | 98.33 |
| `atlas_PHerc0191_1` | 99.88 | 99.55 | 99.55 | 99.55 | 99.62 | -0.002 | 99.55 | 99.71 |
| `atlas_PHerc0257_0` | 90.56 | 90.03 | 90.03 | 92.84 | 93.45 | +2.804 | 92.84 | 92.05 |
| `atlas_PHerc0257_1` | 97.91 | 91.74 | 92.95 | 96.63 | 94.52 | +3.685 | 96.62 | 95.54 |
| `atlas_PHerc0268_0` | 99.85 | 98.55 | 98.55 | 99.49 | 99.08 | +0.938 | 99.49 | 99.78 |
| `atlas_PHerc0268_1` | 100.00 | 99.22 | 99.50 | 99.80 | 99.69 | +0.299 | 99.80 | 99.88 |
| `atlas_PHerc0306B_0` | 99.49 | 98.74 | 98.74 | 98.84 | 99.04 | +0.106 | 98.87 | 99.54 |
| `atlas_PHerc0306B_1` | 99.72 | 98.84 | 98.84 | 99.28 | 98.83 | +0.443 | 99.28 | 99.06 |
| `atlas_PHerc0343_0` | 98.89 | 92.27 | 93.24 | 96.21 | 95.67 | +2.969 | 96.23 | 99.31 |
| `atlas_PHerc0343_1` | 96.39 | 89.74 | 89.74 | 98.16 | 99.53 | +8.426 | 98.16 | 97.10 |
| `atlas_PHerc0358_0` | 99.49 | 97.72 | 97.72 | 99.40 | 99.37 | +1.676 | 99.40 | 98.78 |
| `atlas_PHerc0358_1` | 96.49 | 99.60 | 99.60 | 99.68 | 99.75 | +0.078 | 99.68 | 99.72 |
| `atlas_PHerc0483A_0` | 96.25 | 93.48 | 93.48 | 95.11 | 95.73 | +1.635 | 95.10 | 95.99 |
| `atlas_PHerc0483A_1` | 96.01 | 96.59 | 96.59 | 99.05 | 99.16 | +2.468 | 99.05 | 99.10 |
| `atlas_PHerc0483B_0` | 97.56 | 96.91 | 96.92 | 99.16 | 99.50 | +2.239 | 99.16 | 99.05 |
| `atlas_PHerc0483B_1` | 95.98 | 89.52 | 89.52 | 98.09 | 96.99 | +8.568 | 98.09 | 98.36 |
| `atlas_PHerc0490A_0` | 92.21 | 95.92 | 95.92 | 96.97 | 96.73 | +1.055 | 96.97 | 96.04 |
| `atlas_PHerc0490A_1` | 99.23 | 97.23 | 97.23 | 98.55 | 98.50 | +1.320 | 98.57 | 99.17 |
| `atlas_PHerc0490B_0` | 98.45 | 83.69 | 83.69 | 92.69 | 90.42 | +8.997 | 92.72 | 90.92 |
| `atlas_PHerc0490B_1` | 99.90 | 99.46 | 99.46 | 99.71 | 99.57 | +0.248 | 99.71 | 99.89 |
| `atlas_PHerc0800_0` | 98.39 | 97.55 | 97.55 | 97.47 | 98.55 | -0.076 | 97.48 | 98.74 |
| `atlas_PHerc0800_1` | 98.20 | 87.99 | 87.99 | 95.44 | 96.76 | +7.450 | 95.47 | 97.18 |

### Development 24

| Case | PF_CT | V1 | Adaptive | Guide5 | Refit5 | Δ | Common Guide5 | Common Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `pherc0841_w00__hole40_00` | 85.53 | 74.81 | 93.51 | 99.90 | 89.63 | +6.395 | 99.90 | 99.85 |
| `pherc0841_w00__hole40_01` | **70.12** | **65.39** | **65.39** | **73.49** | **71.89** | +8.107 | **73.56** | **73.53** |
| `pherc0841_w00__hole40_02` | **56.62** | 78.82 | 95.49 | 100.00 | 99.04 | +4.511 | 100.00 | 100.00 |
| `pherc0841_w00__hole40_03` | **72.68** | **67.43** | **67.08** | **84.82** | 86.56 | +17.741 | **84.81** | **84.04** |
| `pherc0841_w00__hole40_04` | 94.73 | 98.05 | 99.05 | 99.95 | 99.34 | +0.900 | 99.95 | 99.78 |
| `pherc0841_w00__hole40_05` | 83.87 | 89.07 | 94.87 | 99.60 | 97.20 | +4.732 | 99.60 | 99.47 |
| `pherc0841_w00__hole40_06` | **56.02** | **61.08** | 99.88 | 100.00 | 95.70 | +0.118 | 100.00 | 100.00 |
| `pherc0841_w00__hole40_07` | **57.80** | 78.86 | 84.54 | 98.07 | 87.44 | +13.531 | 98.06 | 98.46 |
| `pherc0841_w00__hole40_08` | 96.99 | 98.60 | 100.00 | 100.00 | 99.56 | +0.000 | 100.00 | 100.00 |
| `pherc0841_w00__hole40_09` | 87.84 | 86.35 | 85.48 | 94.24 | 91.85 | +8.769 | 94.29 | 96.58 |
| `pherc0841_w00__hole40_10` | 91.18 | 99.30 | 99.83 | 99.60 | 99.58 | -0.224 | 99.60 | 99.74 |
| `pherc0841_w00__hole40_11` | 94.04 | 88.34 | 97.99 | 99.85 | 97.85 | +1.861 | 99.85 | 99.44 |
| `pherc1667_w030__hole40_00` | **44.27** | **55.38** | **57.51** | **72.61** | **71.53** | +15.100 | **72.58** | **75.97** |
| `pherc1667_w030__hole40_01` | 96.96 | 98.47 | 93.84 | 100.00 | 100.00 | +6.160 | 100.00 | 99.47 |
| `pherc1667_w030__hole40_02` | 98.65 | 99.53 | 99.56 | 99.82 | 99.77 | +0.262 | 99.82 | 99.96 |
| `pherc1667_w030__hole40_03` | 88.22 | 94.58 | 94.01 | 99.51 | 98.99 | +5.502 | 99.51 | 99.62 |
| `pherc1667_w030__hole40_04` | 93.10 | 96.55 | 95.96 | 98.71 | 99.01 | +2.751 | 98.71 | 99.17 |
| `pherc1667_w030__hole40_05` | 91.25 | 90.87 | 91.47 | 96.74 | 95.68 | +5.270 | 96.73 | 96.39 |
| `pherc1667_w030__hole40_06` | 90.16 | 90.79 | 94.37 | 97.44 | 95.32 | +3.073 | 97.45 | 97.71 |
| `pherc1667_w030__hole40_07` | 82.28 | 88.84 | 88.84 | 95.33 | 94.78 | +6.491 | 95.35 | 96.36 |
| `pherc1667_w030__hole40_08` | 88.52 | 95.95 | 96.18 | 99.45 | 98.98 | +3.266 | 99.45 | 99.25 |
| `pherc1667_w030__hole40_09` | **48.17** | 79.77 | 84.53 | 94.69 | 88.17 | +10.166 | 94.69 | 94.63 |
| `pherc1667_w030__hole40_10` | 80.09 | 82.69 | 82.69 | 86.64 | 88.96 | +3.951 | 86.63 | 85.42 |
| `pherc1667_w030__hole40_11` | 98.58 | 91.78 | 86.17 | 99.90 | 99.94 | +13.726 | 99.90 | 99.49 |

### Development 9

| Case | PF_CT | V1 | Adaptive | Guide5 | Refit5 | Δ | Common Guide5 | Common Fixed5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `pherc1667_w030__quilt_00` | 87.27 | 98.15 | 99.03 | 99.93 | 99.43 | +0.897 | 99.93 | 99.80 |
| `pherc1667_w030__quilt_01` | 85.51 | 87.24 | **81.10** | 90.55 | 90.27 | +9.452 | 90.59 | 89.42 |
| `pherc1667_w030__quilt_02` | 92.80 | 96.49 | 89.48 | 98.86 | 97.88 | +9.381 | 98.86 | 98.79 |
| `pherc1667_w030__quilt_03` | 90.22 | 88.97 | 88.58 | 98.72 | 97.23 | +10.135 | 98.72 | 99.09 |
| `pherc1667_w030__quilt_04` | 83.08 | 86.28 | 91.16 | 98.13 | 91.27 | +6.972 | 98.14 | 99.57 |
| `pherc1667_w030__quilt_05` | 92.15 | 90.40 | 98.45 | 100.00 | 98.46 | +1.550 | 100.00 | 99.96 |
| `pherc1667_w030__quilt_06` | 90.83 | 94.25 | 97.36 | 98.41 | 96.98 | +1.045 | 98.41 | 98.71 |
| `pherc1667_w030__quilt_07` | 80.36 | 96.03 | 96.14 | 99.69 | 99.17 | +3.552 | 99.69 | 99.80 |
| `pherc1667_w030__quilt_08` | 91.72 | 97.81 | 98.52 | 98.73 | 98.20 | +0.211 | 98.74 | 99.87 |

## Reproduce the report

Run `python benchmark/guided_summary.py` from the repository root using Python 3.11 or newer. The script reads the CSV files below and requires only the standard library.

[freshA.csv](freshA.csv) · [freshB.csv](freshB.csv) · [atlas.csv](atlas.csv) · [dev24.csv](dev24.csv) · [dev9.csv](dev9.csv) · [control.csv](control.csv) · [control_atlas.csv](control_atlas.csv) · [control_dev.csv](control_dev.csv) · [control_dev9.csv](control_dev9.csv)

[Simulation](../benchmark/guided_test.py) · [Fixed sites](../benchmark/site_control.py) · [PHerc1447](../benchmark/NEW_A.md) · [PHerc0814](../benchmark/NEW_B.md) · [ATLAS sampling](../benchmark/atlas_panel.py)
