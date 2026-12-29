# Can five simulated checks improve a Papyrus Fill proposal?

**Exploratory follow-up.** We chose this comparison after seeing the original test results. The correction and scoring code stayed frozen. These are reused cases with simulated responses from the published surface. An operator may struggle to identify the correct layer in CT, even where the oracle returns an answer. No human timing, usability or ink recovery was measured.

The starting mesh is Papyrus Fill v0.5.0 in CT mode. The planner receives only that proposal and the rim and target masks. It selects five ordered vertices before the simulator reads the withheld geometry. Each simulated response is the nearest reference intersection along the proposed normal within ±16 voxels, rounded to half a voxel. A miss spends a query without moving the surface. Guide1 and Guide3 use prefixes of the same plan. Jitter5 perturbs each returned depth by a seeded ±1 voxel, clipped to the same range.

All five methods share the same 1,595 scored vertices per case. We exclude all five PF-selected sites even for the unedited proposal. The main Lamina experiment uses a different proposal and exclusion mask. Compare rows within this table. A higher score means closer agreement with the published geometry. A normal-direction absolute error up to two voxels earns full credit, falling linearly to zero at half the assumed layer spacing. Uncovered vertices earn zero. Scores are mean credits on a 0–100 scale.

| Panel | Cases | Method | Mean score | Mean Δ | Median Δ | Wins / ties / losses | Returned / asked |
|---|---:|---|---:|---:|---:|---:|---:|
| All | 57 | PF_CT | 92.55 | — | — | — | — |
| All | 57 | Guide1 | 92.80 | +0.25 | 0.00 | 26 / 8 / 23 | 56 / 57 |
| All | 57 | Guide3 | 94.07 | +1.52 | +0.28 | 35 / 1 / 21 | 166 / 171 |
| All | 57 | Guide5 | 94.94 | +2.38 | +0.98 | 43 / 0 / 14 | 279 / 285 |
| All | 57 | Jitter5 | 94.56 | +2.01 | +0.24 | 38 / 0 / 19 | 279 / 285 |
| PHerc1447 | 16 | PF_CT | 83.43 | — | — | — | — |
| PHerc1447 | 16 | Guide1 | 84.37 | +0.94 | +0.27 | 9 / 1 / 6 | 15 / 16 |
| PHerc1447 | 16 | Guide3 | 86.40 | +2.97 | +1.05 | 9 / 1 / 6 | 43 / 48 |
| PHerc1447 | 16 | Guide5 | 88.35 | +4.92 | +2.00 | 13 / 0 / 3 | 74 / 80 |
| PHerc1447 | 16 | Jitter5 | 88.10 | +4.67 | +1.62 | 13 / 0 / 3 | 74 / 80 |
| PHerc0814 | 15 | PF_CT | 93.02 | — | — | — | — |
| PHerc0814 | 15 | Guide1 | 92.89 | -0.13 | 0.00 | 6 / 4 / 5 | 15 / 15 |
| PHerc0814 | 15 | Guide3 | 95.25 | +2.23 | +1.37 | 13 / 0 / 2 | 45 / 45 |
| PHerc0814 | 15 | Guide5 | 95.97 | +2.95 | +2.58 | 13 / 0 / 2 | 75 / 75 |
| PHerc0814 | 15 | Jitter5 | 95.34 | +2.32 | +2.27 | 12 / 0 / 3 | 75 / 75 |
| ATLAS | 26 | PF_CT | 97.90 | — | — | — | — |
| ATLAS | 26 | Guide1 | 97.94 | +0.04 | 0.00 | 11 / 3 / 12 | 26 / 26 |
| ATLAS | 26 | Guide3 | 98.10 | +0.20 | 0.00 | 13 / 0 / 13 | 78 / 78 |
| ATLAS | 26 | Guide5 | 98.40 | +0.50 | +0.18 | 17 / 0 / 9 | 130 / 130 |
| ATLAS | 26 | Jitter5 | 98.10 | +0.20 | +0.03 | 13 / 0 / 13 | 130 / 130 |

Every case has equal weight. The 57 patches span 15 scan labels, with correlated cases per scan. Differences are paired score points versus the unedited PF_CT row, calculated before rounding the displayed means. The smallest Guide5 change was -3.33 on `pherc0814_46527__hole40_14` and the largest was +28.78 on `pherc1447_w062__hole40_12`.

[Per-case data](external.csv) include the ordered exclusions as zero-based row/column pairs and the simulated moves in voxels. Every output preserves the rim exactly. Export requires separate review.

## Reproduce

Use the same masked cases and saved Papyrus Fill CT proposals as in the main experiment. Each work directory needs `cases2/CASE/{arrays.npz,case.json}` and `baseline/ct/CASE.{npy,json}`. From the repository root, with the three work directories next to the checkout, run

```sh
sha256sum -c results/guided_frozen.sha256
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmark/external_guide.py ../freshA ../freshB ../atlas --out results/external.csv
```

The script rewrites the CSV and this Markdown report. Jitter uses the first eight hexadecimal digits of the SHA-256 digest of each case name as the NumPy seed.
