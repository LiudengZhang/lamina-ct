# Surface recovery on 24 enclosed gaps

The two CT solvers received the same approved collar around each hidden square. The thin plate uses the collar geometry alone. Each site has equal weight.

![Paired geometry scores at every site](paired.svg)

## Scores and paired differences

Scores range from 0 to 100. Higher scores indicate closer agreement with the published trace. Differences are Lamina minus Papyrus Fill CT, in points. Wins require a strictly higher score.

| Sites | n | Lamina | Papyrus Fill CT | Thin plate | Mean difference | Median difference | Wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| All sites | 24 | 85.42 | 81.11 | 71.45 | +4.31 | +2.93 | 17 |
| PHerc0841 w00 | 12 | 82.11 | 78.89 | 74.33 | +3.22 | +2.46 | 7 |
| PHerc1667 w030 | 12 | 88.73 | 83.33 | 68.57 | +5.40 | +3.00 | 10 |
| Omit sites with zero CT¹ | 22 | 87.04 | 84.29 | 72.02 | +2.76 | +2.08 | 15 |
| Omit flagged sites² | 21 | 87.76 | 83.07 | 73.72 | +4.70 | +3.31 | 16 |
| Omit sites with either condition | 20 | 88.16 | 84.82 | 73.74 | +3.35 | +2.93 | 15 |

¹ Exclude both PHerc1667 sites with zero CT intensity at one or more reference vertices. Site 00 had 1,600 of 1,600 target vertices at zero. Site 09 had 52. The checks used reference positions solely to characterize the inputs.

² Exclude the three sites that Papyrus Fill flagged for review. This selection depends on the comparator. The main analysis scores every proposal, including those flagged.

## Failures

A site fails when more than 10% of the 1,600 target vertices lack coverage or have an absolute normal error of at least half the nominal sheet spacing. The percentages in parentheses are the mean fractions of affected vertices across sites.

| Sites | Lamina | Papyrus Fill CT | Thin plate |
|---|---:|---:|---:|
| All sites | 4/24 (5.91%) | 7/24 (8.75%) | 16/24 (17.75%) |
| PHerc0841 w00 | 3/12 (7.59%) | 5/12 (9.33%) | 6/12 (15.22%) |
| PHerc1667 w030 | 1/12 (4.24%) | 2/12 (8.17%) | 10/12 (20.28%) |
| Omit sites with zero CT¹ | 3/22 (4.71%) | 5/22 (5.81%) | 14/22 (17.40%) |
| Omit flagged sites² | 2/21 (4.09%) | 5/21 (7.03%) | 13/21 (15.24%) |
| Omit sites with either condition | 2/20 (3.94%) | 4/20 (5.45%) | 12/20 (15.44%) |

## Individual sites

Bold scores mark failures by the same rule. The last column identifies sites omitted only in the sensitivity checks.

| Scroll | Site | Lamina | Papyrus Fill CT | Thin plate | Difference | Notes |
|---|---:|---:|---:|---:|---:|---|
| PHerc0841 w00 | 00 | 74.66 | 85.41 | 86.36 | -10.75 |  |
| PHerc0841 w00 | 01 | **65.30** | **70.09** | **59.95** | -4.79 | Export warning |
| PHerc0841 w00 | 02 | 78.68 | **56.47** | **55.09** | +22.21 |  |
| PHerc0841 w00 | 03 | **67.31** | **72.51** | **76.50** | -5.20 |  |
| PHerc0841 w00 | 04 | 98.06 | 94.75 | **72.00** | +3.31 |  |
| PHerc0841 w00 | 05 | 88.98 | 83.77 | 89.48 | +5.21 |  |
| PHerc0841 w00 | 06 | **60.95** | **55.90** | 85.26 | +5.05 |  |
| PHerc0841 w00 | 07 | 78.81 | **57.69** | **64.17** | +21.12 |  |
| PHerc0841 w00 | 08 | 98.60 | 97.00 | 80.46 | +1.60 |  |
| PHerc0841 w00 | 09 | 86.36 | 87.88 | **49.68** | -1.52 | Export warning |
| PHerc0841 w00 | 10 | 99.30 | 91.21 | 96.92 | +8.09 |  |
| PHerc0841 w00 | 11 | 88.29 | 94.02 | 76.09 | -5.73 |  |
| PHerc1667 w030 | 00 | **55.30** | **44.23** | **57.02** | +11.07 | Zero CT, Export warning |
| PHerc1667 w030 | 01 | 98.46 | 96.94 | **76.00** | +1.52 |  |
| PHerc1667 w030 | 02 | 99.53 | 98.64 | 95.48 | +0.89 |  |
| PHerc1667 w030 | 03 | 94.56 | 88.25 | **75.14** | +6.31 |  |
| PHerc1667 w030 | 04 | 96.52 | 93.07 | **61.50** | +3.45 |  |
| PHerc1667 w030 | 05 | 90.79 | 91.21 | 87.65 | -0.42 |  |
| PHerc1667 w030 | 06 | 90.72 | 90.06 | **60.45** | +0.66 |  |
| PHerc1667 w030 | 07 | 88.82 | 82.26 | **52.16** | +6.56 |  |
| PHerc1667 w030 | 08 | 95.90 | 88.49 | **48.03** | +7.41 |  |
| PHerc1667 w030 | 09 | 79.79 | **48.10** | **73.27** | +31.69 | Zero CT |
| PHerc1667 w030 | 10 | 82.62 | 80.07 | **72.33** | +2.55 |  |
| PHerc1667 w030 | 11 | 91.70 | 98.58 | **63.77** | -6.88 |  |

The follow-up used new sites on two previously examined sheets. Padded CT volumes can overlap. These paired comparisons describe reconstruction of enclosed gaps on these sheets. They cannot establish readability, accuracy on other scrolls or performance on open edges.

[Protocol](../benchmark/HOLES.md) · [All measurements](holes.csv) · [CT coverage](../benchmark/hole_checks.json)
