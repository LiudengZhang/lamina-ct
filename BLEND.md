# Combine two registered proposals

For a small enclosed gap, use two **already completed** tifxyz meshes on the same chart. The command runs a geometric blend on CPU. Creating the two proposals is a separate step that can require CT. Install the usual Lamina Python dependencies and run from the project root.

```sh
python -m lamina.combine \
  --adaptive lamina_adaptive.tifxyz \
  --papyrus papyrus_fill_ct.tifxyz \
  --known collar.png --solve gap.png \
  --out combined.tifxyz
```

- **First input** (`--adaptive`) supplies the base mesh, metadata, optional validity mask and all positions outside the gap. We used the output of `python -m lamina --adaptive`.
- **Second input** (`--papyrus`) supplies the alternative proposal. We used Papyrus Fill 0.5.0 in CT mode. Roughness is assessed asymmetrically, so keep these roles fixed. Other solvers can supply registered proposals, but their relative weighting is unvalidated.
- The charts need identical dimensions, row and column alignment, scale, XYZ coordinate system and **exactly matching approved vertices**. Use two single-channel binary PNGs at mesh resolution, with disjoint white regions marking a local collar and editable interior. Both proposals must be valid throughout these regions. The program checks the scale, masks and approved coordinates. It cannot verify the source scan identity or a possible mismatch in the interior grid.
- The tested configuration has a 40 × 40 gap inside a 70 × 70 window with a complete 15-cell collar. The command expects a connected local region with at most 6,400 editable vertices and a bounding rectangle at most 260 rows and columns. A thin collar or irregular gap may lack enough complete second-difference stencils. Avoid open edges or unregistered sheets.
- The output is a new proposal. Check consecutive XY slices before use. Large disagreement can average two layers into the space between them. No topology guarantee is implied. If uncertain, review the original alternatives. Passing the combined output to `python -m lamina --existing` with the same masks, CT array and `--review` lets you check individual depths.

## How the weights work

Each bending energy is the mean squared normal second difference along the two grid axes divided by the squared step. A one-step measurement compares the roughness of the alternative and base fills. A three-step measurement compares the alternative with the approved rim. The product of those ratios gives R, with an energy floor of 1e−10. The alternative gets weight w = 1 / (1 + R) in the first blend. Normals in the collar use minimum-bending completion from the approved coordinates alone.

When collar bending grows slowly with distance, both proposals can share an excursion. The method then blends in a minimum-bending surface with weight (1 − w)² × clip(1 − E₆ / (3E₃), 0, 0.5). E₃ and E₆ are collar bending energies at three and six intervals. All weights are constant over the gap. Inference reads no hidden surface positions, labels, scan identifiers or CT intensities.

We explored ratios, powers and prior strengths on 90 previously evaluated patches including the 57 used for guided review. Treat scores there as development data. The geometric blend uses all 1,600 hidden positions for **evaluation**. The guided study omits five sites, so its score tables have a different denominator.

On [22 new regions](results/auto.md), the blended proposal outscored Adaptive on 15 regions and Papyrus Fill CT on 16. The worst loss relative to Papyrus Fill was 2.08 points. The arithmetic mean was better on average on the subset excluding PHerc1447.
