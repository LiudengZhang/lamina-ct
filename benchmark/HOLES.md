# Follow-up on 24 enclosed holes

The first ten additional cases mixed extensions and holes. We selected this follow-up question after reviewing those results. We then fixed the solver and the new sites before scoring them. This is a test on new areas of two previously examined windings. It assesses agreement with published surface traces when a square is hidden and a complete collar is available.

## Reconstruct the inputs

Run from the project root, with the same dependencies as [the initial holdouts](HOLDOUTS.md).

```sh
python benchmark/build_holes.py validation --fetch-ct
```

The script checks both public source meshes against their original SHA-256 digests. Without `--fetch-ct` the command creates the masks and geometry and leaves CT access until evaluation. Expect around 3.3 GiB of disk space for this panel alone when the cache starts empty.

One directory under `validation/cases2` contains each task's `arrays.npz` and `case.json`. The data derive from [Vesuvius Challenge open data](https://github.com/ScrollPrize/open-data) and retain [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The original scan and mesh paths, coordinate convention, scoring scale and role of each array are the same as for the [first ten additional cases](HOLDOUTS.md).

## Site selection

We first removed all five earlier selection windows on each chart, including their margins. These were 144 × 144 nodes on PHerc1667 w030 and 164 × 164 on PHerc0841 w00. As in the initial sample, candidate windows must be fully valid after eroding the original mesh validity mask twice.

For each scroll we initialized NumPy's default random generator with seed 2026122902. At each of 12 draws, we chose uniformly among all remaining eligible 70 × 70 window origins in row-major order. We excluded all windows intersecting that draw before choosing the next one. Each case has 1,600 hidden nodes and 3,300 known nodes in the surrounding 15-cell collar. The missing square spans about 1.92 mm per side on either scan.

All 24 complete windows are distinct in chart space. Padded CT crops can overlap. A sample of 24 windows on two sheets does not establish the same performance on other scrolls or on open edges. The released [site list](hole_sites.json) was fixed before inference and is checked on each rebuild. Its SHA-256 digest is `39c2f40c8cd456c282d52051a2872c4d4105a65030eea888d55e9922915be0f8`.

## Missing CT signal

Selection uses only the availability of the published mesh and the exclusion masks. A valid reference trace can lie in an area where the published CT was masked. For example, PHerc1667 case 00 has zero CT at all 1,600 target nodes. Such cases stay in the comparison. Zero counts use floating-point trilinear interpolation at reference positions, solely to document CT coverage. The solver receives only the collar coordinates, target mask and CT.

## Run and compare

After installing Papyrus Fill 0.5.0 in the benchmark environment, generate its CT-only proposals, then run the frozen solver and score all three methods. The replay command checks each CT crop against [the archived digests](hole_checks.json). It uses the same scoring functions as the initial cases.

```sh
python benchmark/run_pf.py --case-folder validation/cases2 --cache validation/cache --out validation/baseline --modes ct
python benchmark/replay_holes.py validation validation/holes.csv
```

The [case-level table](../results/holes.csv) includes every proposal. Three Papyrus Fill outputs carry warnings. The comparison scores the proposed geometry even where export would require review.

| Task subset | Number of holes | Lamina | Papyrus Fill CT | Thin plate |
|---|---:|---:|---:|---:|
| PHerc1667 w030 | 12 | 88.73 | 83.33 | 68.57 |
| PHerc0841 w00 | 12 | 82.11 | 78.89 | 74.33 |
| All sites | 24 | 85.42 | 81.11 | 71.45 |
| Sensitivity check excluding both sites with zero CT samples | 22 | 87.04 | 84.29 | 72.02 |

Values are unweighted mean scores on a 0–100 scale. Lamina scored higher than Papyrus Fill CT on 17 of 24 holes and lower on seven. The median paired gain was 2.93 points. Four Lamina cases, seven Papyrus Fill cases and 16 thin-plate cases had more than 10% of the target uncovered or beyond the nominal half-spacing cutoff. The score measures closeness to the published trace. It does not certify mesh topology or letter readability.

In the final row we removed PHerc1667 cases 00 and 09 as a secondary check. Case 09 has 868 known nodes and 52 target nodes at zero CT intensity. The smaller gain after removal shows how much the main comparison depends on these low-signal regions.
