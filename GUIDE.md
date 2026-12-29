# Check a local surface against CT

For a hole that is already in a public mesh, [try the two field examples](TRIAL.md). For your own data, [select a patch by coordinate](REPAIR.md). If you used the older column view, [check the corrected example](results/column.md) before relying on manual marks.

For untraced regions, [paint over a suspected tear](PARTIAL.md) to export a partial repair. Existing surfaces and the simulated example below use the five depth controls only.

## First run

Extract [PHerc0814.zip](examples/PHerc0814.zip) and open `Lamina_PHerc0814.html` in a desktop browser. This example uses the gap at site 12, selected to make the correction visible. It includes five simulated responses derived from the published trace. The editor starts with those responses turned off.

1. Select **3**. The pink vertical line marks the same vertex in two perpendicular sections. They follow a row and column of the curved sheet. Depth is enlarged vertically. Gold marks the approved rim. Follow the same layer inward from both edges.
2. Click at the desired height in either section. Only the height matters. The green curve updates in both sections. The slider moves in half-voxel steps along the initial normal. A checked position can be moved again.
3. **Pin at 0** fixes the original depth even when another mark moves. **Clear site** lets that point move with its neighbors. If a layer disappears, leave its depth unset. Undo or reset to try again.
4. **Apply simulated marks** loads the five reference depths in this example. At site 3 the simulated shift is −7 voxels. Toggle **Original texture** to compare the upper surface view. The sections keep showing the current proposal. Use **Sites** to hide markers on the texture.
5. **Download tifxyz** saves a ZIP with three float32 coordinate TIFFs and metadata under `proposal.tifxyz/`, plus `review.json`. Inspect the patch against PHerc0814 scan `20260309142202` at level zero. Keep the JSON inside its ZIP to reproduce the edit.

The two sections sample the original normals from −18 to +18 selected-level voxels. The displayed stack uses 8-bit contrast scaling. Moving a vertex never resamples a newly rotated normal. The original CT remains the authority for checking adjacent layers. No part of this interface sends data to a server. Sharing the HTML shares a small CT stack and the proposed local geometry.

## Repair a hole in your own sheet

Install the [Python requirements](requirements.txt) with `python -m pip install -r requirements.txt` from the project root. Use the XYZ coordinates of your full-resolution tifxyz and a local ZYX Zarr array. Supply two disjoint single-channel binary PNGs the same shape as the coordinate images. Select only the approved collar in `known.png` and the editable interior in `area.png`. Set other cells black. A 15-cell rim around a 40 × 40 target is a tested starting point.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m lamina --sheet input.tifxyz --known known.png --solve area.png \
  --volume scan.zarr/0 --out base.tifxyz --review panel.html
```

The solver discards all unapproved coordinates before tracing. The command writes a complete proposal and an offline editor. The review option enables the adaptive curvature setting. Use `--adaptive` by itself with `--out` to run it without the editor. Omitting both keeps v1. Verified XYZ pins supplied via [the CSV option](README.md#use-your-own-mesh) remain fixed.

For a crop add `--origin X Y Z` in voxels of the selected CT level. For a 2× mean-pooled pyramid at level two, supply `--volume scan.zarr/2 --level 2`. The full-resolution coordinate equals four times the level-two coordinate plus 1.5. The editor reports shifts at the selected level. The exported XYZ always use level zero. A Zarr array with a shifted registration, different downsampling convention or missing chunks needs preparation before use.

## Start with another solver's mesh

If Papyrus Fill or another solver already filled the hole, pass the complete tifxyz as the base. The editable vertices must contain valid proposed coordinates. The two masks have the same meaning. This mode reads those positions directly and skips tracing.

```sh
python -m lamina --existing --sheet base.tifxyz --known known.png \
  --solve area.png --volume scan.zarr/0 --review panel.html
```

## Put a reviewed patch back into a complete surface

Keep the exact HTML and complete starting proposal. Choose a new output directory. For the bundled example, point `--base` to the extracted `base.tifxyz` and `--panel` to the extracted HTML.

```sh
python -m lamina.merge --base base.tifxyz --panel panel.html \
  --edits Lamina_patch.zip --out reviewed.tifxyz
```

The local browser ZIP covers the bounding rectangle of the approved and editable cells. Other cells in that rectangle carry invalid XYZ. The merge command instead starts from the full base, checks its local geometry and reads only the marks from the ZIP. It replays those marks with the matching HTML data, writes the editable cells into a copy and preserves all other coordinates and the optional mask. It refuses stale mesh coordinates, another panel's marks, out-of-range edits and an existing output directory. Only use panels you generated or trust. The panel fingerprint checks matching files and does not authenticate their author.

## When to stop

- Use one enclosed region on a fine grid with at least five and at most 6,400 editable vertices. The local box can have at most 30,000 cells and 260 rows or columns. Limit the approved mask to the local collar. Long open edges need a different workflow.
- Black regions can be masked or absent CT. Check the raw volume and avoid guessing. The editor disables export if a shift exceeds the preview range or a target leaves the crop.
- With at least three marks, a warning asks you to inspect the site that differs most from a prediction based on the other marks, when the discrepancy exceeds eight selected-level voxels. It can miss a wrong layer or flag a real bend. Compare **Clear site** and **Undo** before deciding. It never removes a mark for you.
- Inspect several consecutive XY slices for sheet changes or folds. A coordinate can be valid yet land on the wrong layer. This workflow has no topology guarantee. Browser and VC3D behavior can vary by version.

[Report a reproducible issue](https://github.com/LiudengZhang/lamina-ct/issues) with the public volume ID, CT level, mask dimensions, steps and what you expected. Please include only geometry or screenshots you have permission to share.
