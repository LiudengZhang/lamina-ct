# One optical flow step after automatic tracing

A local CT profile often shows several nearby layers. If the surface drifts along the wrong layer, snapping every vertex to the nearest intensity peak can reinforce that mistake. The experimental refinement measures the residual displacement between neighboring CT profiles and spreads the resulting adjustments across the enclosed region.

1. Start from the automatic Adaptive proposal. Sample each profile at integer offsets from −28 through +28 CT voxels along its normal. Subtract two Gaussian smoothings with depth widths 0.9 and 5 voxels. Both use width 0.4 in chart units across the sheet.
2. For each adjacent pair, use the depth derivative of the mean profile and the profile difference to estimate one relative shift by weighted least squares. A Gaussian of width 16 voxels emphasizes the center. A ridge term of 0.2 times the median derivative energy plus 0.0001 reduces shifts in low-contrast regions.
3. Measure how well the approved profiles align. Divide the contrast of their mean within ±12 voxels by their mean within-profile standard deviation across ±28 voxels, with a 0.0001 denominator floor added. Ramp the flow weight linearly from zero at 0.06 to one at 0.14. A weak signal leaves the bending term active.
4. Solve one sparse system for normal shifts on editable vertices, with zero shift on the entire approved rim. For the restricted gradient and bending operators G and B, relative shifts d, flow weight w and projected current curvature c, the system is `(GᵀG + 8 BᵀB) Δ = w Gᵀd − 4 Bᵀc`. Open edges keep the original proposal.

Add `--polish` to a Lamina repair command. It enables Adaptive followed by the residual update. The optional `--review panel.html` starts the offline editor from that new proposal. Supply the actual CT level and crop origin as described in the [user guide](GUIDE.md). The default behavior without these options stays unchanged.

```sh
python -m lamina --sheet input.tifxyz --known known.png --solve area.png \
  --volume scan.zarr/0 --polish --out refined.tifxyz
```

On [22 new regions](results/auto.md) this option raised mean geometric agreement from 96.02 to 96.27. Its worst individual change was −5.49 points. Keep the original proposal when inspecting difficult regions.

From a checkout containing `lamina/polish.py`, use `from lamina.polish import trace` and call `trace(seed, known, target, ct, origin_xyz)`. The seed supplies only approved vertices. If you have already run Adaptive, `refine(proposal, known, target, ct, origin_xyz)` runs just the last step. Use a ZYX scan and selected-level XYZ coordinates. Preserve a copy of the starting proposal and inspect both surfaces against the CT. A single linearized step can still move toward the wrong layer.

## Development scope

All 90 earlier cases were available during development, including the 57 cases that previously tested the interactive repair. We explored collar-based intensity matching, displacement regularization and optical flow with cached profiles. We compared 18 shortlisted flow variants using the forward surface score. The selected variant uses no learned weights or simulated corrections. The scores below use all 1,600 target vertices per gap and an Adaptive starting proposal stored as float32. These are exploratory measurements, with no independent claim of generalization.

| Development sample | Gaps | Adaptive | Refined | Papyrus Fill CT | Refined wins vs Adaptive |
|---|---:|---:|---:|---:|---:|
| PHerc1447 | 16 | 87.59 | 88.56 | 83.39 | 11 |
| PHerc0814 | 15 | 93.16 | 94.02 | 93.01 | 8 |
| ATLAS | 26 | 95.64 | 97.14 | 97.90 | 19 |
| **Those three panels** | **57** | **92.73** | **93.91** | **92.54** | **38** |
| Original 24 gaps | 24 | 89.46 | 90.03 | 81.11 | 12 |
| Nine related PHerc1667 tiles | 9 | 93.29 | 95.60 | 88.21 | 8 |

On the 57 reused cases, the median gain was 0.42 point. The largest gain was 11.02 points on `atlas_PHerc0490B_0`. The largest loss was 9.69 points on `pherc0814_46527__hole40_02`. Four refined cases exceeded the diagnostic cutoff of 10% uncovered or large-error vertices, compared with five for Adaptive. Treat the refinement as experimental and review the proposed surface before accepting it.
