# Which site to inspect after one correction?

After one depth is pinned the smooth surface moves at other sites, too. We tested whether asking for a second depth where the shift is largest or most influential would improve geometry. **Keep the existing site order as the default.** The two retrospective datasets disagree.

[Every trial](second_mark.csv) · [Replay script](../benchmark/second_mark.py) · [Single-mark study](one_mark.md)

## How often did a second mark help?

We reused 12 [PHerc0139 half-step repairs](transfer.md) and [87 earlier Adaptive proposals](../benchmark/REVIEW.md). The two sets have different patch size distributions and different solvers. The table counts total large errors and failures with a simulated first-depth error of ±8 voxels. The second answer uses a reference depth rounded to half a voxel. Each eligible sign is a separate trial on the same patch.

| Second query | PHerc0139 · 23 trials · large errors | Failures | Earlier · 170 trials · large errors | Failures |
|---|---:|---:|---:|---:|
| No second query | 11,849 | 5 | 16,107 | 28 |
| Site 2 in the usual order | 9,794 | 4 | 12,004 | 13 |
| Largest inherited shift | 9,535 | 3 | 12,749 | 15 |
| Largest hypothetical impact | 9,730 | 3 | 12,652 | 15 |

Among the 170 earlier trials, adding site 2 rescued 15 of 28 failures and introduced none among 142 passes. Even so, 25 individual trials had more large errors after that edit. Match coverage rose from 99.21% to 99.42%, and the worst trial went from 28.53% to 29.28% large errors. At +8 voxels failures went from 19 to 7 in 85 trials. At −8 they went from 9 to 6 in 85.

Relative to site 2, each alternate order recovered two failures and introduced one on the 23 PHerc0139 trials. In the earlier group each recovered three and introduced five. These are simulated answers. A user may be unable to identify the right depth, especially in a [black CT interval](one_mark.md).

With half-voxel reference answers at both sites, large errors on PHerc0139 rose from 1,046 after one mark to 1,142 after site 2. Choosing by shift gave 928 and choosing by impact gave 1,012. On the 86 eligible earlier patches the same four totals were 1,408, 1,036, 1,289 and 1,287. With jitter of one voxel the respective totals were 1,106, 1,261, 987 and 1,050 on PHerc0139 and 1,520, 1,106, 1,422 and 1,424 on the earlier set.

## Reproduction

The planner chooses all five candidate sites before looking at the reference. Every policy excludes all five from scoring. A trial fails if more than 10% of scored vertices lack a match or have absolute normal error at least half the local layer spacing. The initial edit always uses site 1, with the default unrestricted propagation. The simulated second depth is an absolute shift from the original proposal.

For the **shift** policy we rank unmarked sites by absolute displacement after placing the first mark. For **impact** we compute the L2 distance between the full displacement fields with and without a hypothetical zero at each candidate while holding site 1 fixed. Zero is used only to rank locations. Both policies break ties within 1e−8 by lowest site number. They have no CT visibility check. Jitter uses a fixed sign per case and candidate, clipped to the allowed ±16 range. Neither ranking accesses other reference depths before choosing.

PHerc1447 hole 08 had no reference intersection at site 1. Three first-answer perturbations across both panels exceeded the ±16 range and were omitted for all policies. If a chosen second location had no intersection, the query still counted and the first correction stayed in place. The CSV retains all such cases.

After rebuilding the [transfer meshes and estimates](transfer.md#rebuild-the-full-experiment), run offline from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.second_mark work/fresh work/estimates --workers 3
```
