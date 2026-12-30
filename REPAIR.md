# Repair one patch from a mesh coordinate

Select a gap or a suspect trace in a local tifxyz. The command builds the two masks for you, runs the Adaptive solver by default and writes a separate proposal. **Keep the original.** A blank area may be a tear, a deliberate exclusion or the end of a sheet. Check CT continuity on both sides before tracing and inspect the result before accepting it.

Use Python 3.11 or newer. Run these commands from the repository root after installing the [dependencies](requirements.txt) with `python -m pip install -r requirements.txt`. The examples below use a shell.

**To leave part of a gap open**, use [review before writing a mesh](PARTIAL.md#review-first-on-your-own-data). For a missing component, pass `--review inspect.html` without `--out`, then use `lamina.merge --source` with the original full mesh. A redo still requires `--out`.

Add `--fast` for an automatic CPU fit that reuses unchanged samples and sparse factors. The [12 matched cases](results/match.md#cpu-work-and-mesh-export) produced identical Adaptive coordinates with and without it. Add `--half-step` to try half of the CT refinement after Adaptive. Choose only one of `--polish` and `--half-step`. Both require an automatic fit. Inspect the starting trace and the resulting mesh on CT. The [half-step lost score on six of twelve new holes](results/transfer.md).

## Try an enclosed hole on PHerc0139

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python demo.py --case hole_1.9mm
d=demo_output/hole_1.9mm
python -m lamina.repair --sheet "$d/sheet.tifxyz" --list
python -m lamina.repair --sheet "$d/sheet.tifxyz" --at 52 52 \
  --volume "$d/ct.zarr/0" --origin 2649 2058 6262 \
  --out candidate.tifxyz --review candidate.html
```

The demo downloads a public CT crop (about 150 MiB) and runs the original solver. Skip that first Python command if the example is already present. The crop origin above belongs only to that example.

The list reports `--at 32 32`, the first missing vertex in row order. Any vertex inside the same gap, including `52 52`, selects all 1,600 missing vertices. This gap was deliberately hidden for demonstration. The repair command fixes 3,300 surrounding vertices in a 15-cell rim. The original demo uses a wider rim, so compare the two proposals in CT before choosing.

Open `candidate.html` locally. Check consecutive XY slices and follow the layer inward from the fixed rim in both curved sections. If the surface moves to a neighboring winding, correct a depth and inspect the other sections again. If you export edits, use **the candidate** as the merge base.

```sh
python -m lamina.merge --base candidate.tifxyz --panel candidate.html \
  --edits Lamina_patch.zip --out reviewed.tifxyz
```

Use the actual path of your downloaded ZIP. The [editor guide](GUIDE.md) explains replay and file matching. Inspect the full result against PHerc0139 volume `20250728140407` at level zero.

## Retrace a suspect square

For an existing trace that may have jumped layers, use `--redo N`. This explicitly replaces an N × N square **on a new copy**. Start with a preview. These examples use the candidate created above.

```sh
python -m lamina.repair --sheet candidate.tifxyz --xyz 2898.70 2181.72 6523.52 \
  --redo 40 --preview
python -m lamina.repair --sheet candidate.tifxyz --at 52 52 --redo 40 \
  --volume "$d/ct.zarr/0" --origin 2649 2058 6262 \
  --out retraced.tifxyz --review retraced.html
```

- **From a CT viewer**, use `--xyz X Y Z` in global level-zero voxels with `--redo`. The preview prints the nearest valid grid vertex and distance. Verify its location on the intended winding. The command refuses an exact tie, a distance above two local grid steps or a competing vertex outside the nearest 3 × 3 neighborhood within half a step of the winning distance. These checks cannot identify the correct winding for you.
- **From the tifxyz grid**, use `--at ROW COL` with zero-based TIFF indices. Each start index is the center minus floor(N/2). For example, 52 with N = 40 selects indices 32 through 71 inclusive. The solver receives only the fixed coordinates. With `--review`, the old trace becomes available for XY comparison after fitting.
- Use `--preview` without output paths to see the selection before tracing. Both preview and list read the mesh only. Neither checks the CT registration.

## On your own data

1. Use a registered tifxyz with `meta.json` and matching `x.tif`, `y.tif`, `z.tif`. Run `python -m lamina.repair --sheet your.tifxyz --list`. The **upper rim XYZ** is the existing vertex one row above the printed seed. Locate that level-zero position in your viewer to inspect the gap. Blank regions that touch a boundary, have another invalid cell nearby or lack a complete rim are omitted. A large jump in the rim is reported and skipped.
2. Confirm that all surrounding vertices are trustworthy. The command treats the entire target bounding rectangle plus a 15-vertex border as fixed except for the selected vertices. A present coordinate can still be wrong. For hand-selected anchors, use the [explicit masks workflow](README.md#use-your-own-mesh).
3. Replace the example input, selection and CT paths with yours. Use a local **ZYX Zarr v2 array** sampled at roughly 9–10 µm with 2.5–8 CT voxels per mesh step. Keep the original mesh scale. For a 2× mean-pooled pyramid with native pitch around 2.4 µm, pass `--volume scan.zarr/2 --level 2`. A global level-zero position maps to level two by subtracting 1.5 and dividing by 4. Omit `--origin` on a full array. For a crop, give its first voxel in **selected-level XYZ** and allow at least 42 voxels of CT context beyond the working surface. Check for missing chunks.
4. Choose new output paths outside the input folders. The full coordinate grids and optional validity mask are read into memory. CT is sampled from local boxes. The result contains the coordinate TIFFs, metadata and optional mask. Use [--keep-ink](CHANNELS.md) for a registered ink.tif. Recheck moved labels and transfer other annotations separately after inspection. The HTML contains a small CT sample, so share it only if authorized.

### Selection limits

Automatic filling selects a single four-connected component with all three coordinates equal to −1. If a uint8 `mask.tif` exists, a missing vertex must also have mask value 0. A masked vertex with populated coordinates remains excluded. Fixed vertices and redo squares require finite coordinates with X and Y nonnegative, Z positive and mask 255 when present. Invalid coordinates on other parts of the sheet stay untouched.

By default the maximum span is 80 vertices per side and redo accepts sizes 3 through 80. The five-site editor needs at least five target vertices. The command rejects a fixed rim whose longest horizontal or vertical edge exceeds four times its median edge length. This heuristic caught large discontinuities during development. Smaller jumps, folds and missing papyrus can still escape it. Use the output only as a proposal.

## Larger closed gaps

Add `--large` to list, preview or fit a closed gap up to 160 vertices per side. Use this mode only if you can check the result in a CT viewer. The [worked example](results/large.md#inspect-a-repair) includes a public scan and masked tifxyz. On your own mesh, replace the example row and column with a location from the list.

```sh
python -m lamina.repair --large --sheet source.tifxyz --list
python -m lamina.repair --large --sheet source.tifxyz --at 156 156 --preview
python -m lamina.repair --large --sheet source.tifxyz --at 156 156 \
  --volume scan.zarr/0 --out large-candidate.tifxyz
```

The same option works with `--redo N` for a valid square. The old square is excluded from fitting. The 15-cell rim and continuity checks still apply. The solver groups CT profiles into spatial tiles, runs the fixed V1 phase fit and takes half a registration step. Expect repeated Zarr reads. Use a local volume with the full region available.

**Check the reported row and column.** Preview and fitting flag sharp bends in the fixed mesh. After fitting, you may also see a warning about the proposed repair. It points to the top-left corner of the first affected quad in full-sheet coordinates. Follow the neighboring layers in CT before keeping a candidate. [Try a real example](results/large.md#inspect-the-failed-location-before-reading-ct). The check can miss wrong windings and can flag genuine bends.

The initial fit also checks the center 37 samples from each CT profile. If signal is missing or locally weak, the command reports the number of all-zero profiles and, when available, a location in the largest weak region. Check the registered volume and adjacent layers. The warning does not remove any vertices or prove a tear.

This mode has one fixed fit. Omit `--fast`, `--half-step`, `--polish`, `--review` and `--signal-sites`. Inspect the entire candidate against the scan, including the corners where a large group of vertices can still jump layers. Retain the original if any part is uncertain. The large-hole tests cover 160 × 160 square masks on PHerc0139, PHerc1447 and PHerc1667. Other shapes and sizes still need separate validation.

Data and example credits are in [ATTRIBUTION.md](ATTRIBUTION.md).
