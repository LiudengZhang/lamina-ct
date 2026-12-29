# Adjust a polished proposal using the approved rim

A CT refinement can drift even when the fixed rim looks smooth. This experimental option uses bending measured at three distances to decide how much to pull the result toward a smooth continuation. When an independent Papyrus Fill CT proposal is available, the command can also average it with the refined surface on rims with substantial fine-scale variation.

**When to use it.** Compare a [Polish](POLISH.md) result to a second estimate on the same enclosed gap. Preserve the input meshes and inspect the CT before using either. The [existing Blend](BLEND.md) had the highest overall mean on the 22 previously tested locations. Use the new option as an alternative if you already have the polished output.

On [eight additional regions](results/eight.md) selected after fixing the rule, Gate improved only one of eight Polish scores. The paired adjustment scored slightly below Blend overall. This is an optional experiment.

## Try it

Use the same known and solve masks, registered Zarr array, pyramid level and origin for both Lamina outputs. The example assumes a complete level-zero volume around 9–10 µm per voxel. For other levels and crops see [the editor guide](GUIDE.md).

```sh
python -m lamina --sheet input.tifxyz --known known.png --solve area.png \
  --volume scan.zarr/0 --adaptive --out adaptive.tifxyz
python -m lamina --sheet input.tifxyz --known known.png --solve area.png \
  --volume scan.zarr/0 --polish --out polished.tifxyz
python -m lamina.combine --adaptive adaptive.tifxyz --polished polished.tifxyz \
  --known known.png --solve area.png --out adjusted.tifxyz
```

For the paired version, add a Papyrus Fill CT result on the identical chart.

```sh
python -m lamina.combine --adaptive adaptive.tifxyz --polished polished.tifxyz \
  --papyrus papyrus.tifxyz --known known.png --solve area.png --out paired.tifxyz
python -m lamina --sheet paired.tifxyz --known known.png --solve area.png \
  --volume scan.zarr/0 --existing --review paired.html
```

The command checks dimensions, scale and exact agreement on approved vertices. The source CT and internal chart alignment must also match. Check the placement on consecutive XY slices. Averaging fits on different sheets can place the surface between them. Reject the result if it drifts across layers or spans a tear. The output keeps the Adaptive input unchanged outside the target. With no `--polished` flag, the original two-input Blend behavior is unchanged.

## Results and limits

[All cases, weights and geometry scores](results/gate.csv) · [Code](lamina/gate.py) · [Base comparison](results/auto.md)

The thresholds were explored on 90 existing development patches, including experiments with denser profile sampling, curvature ratios, interpolation weights and conditional regularization. The same fixed formula was then run on 22 previously published regions. These are reused locations with known baseline scores. No baseline or simulation was redefined. No extra independent scan or human review is implied.

| Panel | Regions | Papyrus Fill CT | Polish | Blend | Gate | Gate with Papyrus Fill |
|---|---:|---:|---:|---:|---:|---:|
| Development | 90 | 89.06 | 93.04 | 93.02 | 93.23 | 93.48 |
| Transfer, all | 22 | 94.04 | 96.27 | 96.94 | 96.46 | 96.72 |
| Transfer, PHerc1447 | 5 | 83.23 | 92.11 | 94.76 | 92.95 | 92.81 |
| Transfer, PHerc0814 | 5 | 93.50 | 95.36 | 94.97 | 95.36 | 95.36 |
| Transfer, ATLAS | 12 | 98.76 | 98.39 | 98.66 | 98.39 | 98.91 |
| Transfer, excluding PHerc1447 | 17 | 97.22 | 97.50 | 97.58 | 97.50 | 97.87 |

Each score uses all 1,600 withheld vertices. Averaging is by location. In the transfer panel the single-solver option changed only two scores, both on PHerc1447. The paired option raised the mean by 0.45 points over Polish with ten gains, eight ties and four losses. Its median change was zero. The largest gain was 3.35 on PHerc1447 region 00 and the largest loss was 0.33 on PHerc0490B. Against Blend it won nine and lost thirteen, with a mean change of −0.22 and extremes of +3.82 on PHerc0814 region 03 and −4.02 on PHerc1447 region 02. Against Papyrus Fill it won sixteen and lost six. The five transfer regions on PHerc0814 all kept the original Polish output.

## Computation

Use root mean square normal bending as in [Blend](BLEND.md), at one, three and six intervals in the approved collar. Call these values S, M and L. Let I be one-step bending inside Adaptive. The optional alternative receives weight `u = 0.5 × clip(4 × (S/M − 0.6), 0, 1)`, or zero without that input. First interpolate from Polish toward Papyrus Fill by u. Then interpolate toward the minimum-bending continuation of the fixed rim by the product of three factors.

- `clip(4 × (√2 − L/M), 0, 0.6)` limits damping when long-interval bending grows.
- `1 − clip(4 × (S/M − 0.5), 0, 1)` reduces damping on rough rims.
- `clip(4 × (0.75 − I/S), 0, 1)` reduces damping when the interior already bends strongly.

All weights are constant over the target. They cannot identify a local tear. The implementation requires one enclosed component and enough fixed vertices for six-step stencils. The study used a complete 15-cell collar.

## Reproduce

Follow [both automated comparison commands](benchmark/NEW_REGIONS.md#run-both-automated-comparisons), including the development replay. Use the same directories with their saved `auto` arrays.

```sh
python benchmark/gate_study.py ../validation ../quilt ../freshA ../freshB ../atlas \
  ../prospective --workers 2 --out results/gate.csv
```

The script validates the fixed coordinates and compares the three base scores to the published tables. Prior credits and data terms are listed in [ATTRIBUTION.md](ATTRIBUTION.md).
