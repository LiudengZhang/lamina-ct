# Extend a surface at an open edge

**One-sided extension and Span are experimental.** Away from PHerc0139, [17 of 20 one-sided extensions and 6 of 12 spans failed](DECEMBER.md#other-scrolls). For an extension, inspect the first 20 cells from the approved edge, then follow the entire trace. Error can grow with distance. A neighboring layer can have a strong CT signal and trigger no warning.

Use `python -m lamina.extend` when one side of a sheet is already traced and the next part is blank in the same tifxyz grid. The tool can find an uneven edge, keep the populated part of the grid and write a **new copy** with a proposed extension. It runs on CPU. Inspect the winding in VC3D before accepting the new geometry.

If the sheet resumes across the blank square on the same grid, [bridge two strips](#bridge-two-strips). For a hole surrounded by known points use [repair and offline review](REPAIR.md). Open extensions have no enclosing rim, so the five-site editor is unavailable for them.

For a blank 160 × 160 square with only scattered fragments or two strips, [span a large square](#span-a-large-square).

## Run a known case

From the repository root, with Python 3.11+ and curl 7.76+, run the following in a terminal. The example fetches up to 264 MiB of [public CT](ATTRIBUTION.md) and discards its temporary cache. Add `--cache work/ct` to keep those blocks.

```sh
python -m pip install -r requirements.txt
python -m benchmark.edge_demo --fetch --out work/w059
```

Open `Input.tifxyz` and `Extension.tifxyz` in the PHerc0139 level-zero frame. Inspect the bend before opening `Reference.tifxyz`. These three surfaces are local crops. The command checks that the approved strip and unused grid were untouched and scores the written extension. Expect 6,400 proposed vertices, score 0.7814 and 0.0672 large or unmatched on winding 059. The built-in check verifies all 132 required blocks before fitting.

[![A green CT-guided extension following a bend on winding 059, compared with the straight extrapolation in orange](results/edges.jpg)](results/edges.md)

[See all 13 matched extensions, including where GrowPatch did better](results/edges.md)

## Use a local sheet

1. Check the mesh spacing. The solver is designed for roughly five CT voxels per grid step with 9–10 µm CT. The volume argument points to the selected Zarr array in Z,Y,X order. Use a complete local scan or a verified crop covering the extension and its normal profiles. A partial cache may silently return fill values. Mesh XYZ always uses level-zero voxel coordinates.
2. List up to five candidate squares without opening CT. The tool ranks by the number of blanks, then row, column and direction. The order does not measure CT quality. Only the target squares are disjoint. The strips can overlap.
3. Check the strip and any occupied prefix in the original surface. The example below uses the first PHerc0814 candidate. Substitute a location you have checked on your own mesh.

```sh
python -m lamina.extend --sheet source.tifxyz --list --size 40 --strip 40 --follow-edge

python -m lamina.extend --sheet source.tifxyz --at 20 586 --direction up \
  --size 40 --strip 40 --follow-edge --preview

python -m lamina.extend --sheet source.tifxyz --at 20 586 --direction up \
  --size 40 --strip 40 --follow-edge --level 2 \
  --volume scan.zarr/2 --out extended.tifxyz
```

`--at ROW COL` is the **top left of the square**, zero-based for every direction. `--direction` points from approved geometry toward blank space in the mesh grid. Up decreases the row number. Right increases the column number. Choose `--size 40` or `80` and a strip depth of `40` or `64`. For a cropped scan, pass `--origin X Y Z` in selected-level voxels. [Optional registered ink channel](CHANNELS.md)

Normally the square must be empty. `--follow-edge` also approves existing vertices inside the square, up to the first blank along each line of travel. Every line must end in blank cells. Each blank must have XYZ = (−1, −1, −1) and zero in an optional mask. The original strip and fixed prefixes require valid XYZ and 255 if a mask is present. The command refuses islands beyond blanks, unapproved adjacent cells, duplicate neighboring points and large jumps in the fixed strip. It never grows the grid or writes over the input. Use [explicit masks](README.md) for more complicated shapes.

## A real boundary on PHerc0814

No vertices were removed here. A square starting at row 20, column 586 holds 50 existing points. The 40 columns have zero to three already traced vertices each. Starting from rows 60–99, Lamina kept those 50 and proposed **1,550 new points**. All 292,816 other grid entries stayed identical. The [native converter](results/native.md) read back the resulting full surface at float32 precision.

![An actual edge on PHerc0814, a thin-plate continuation and Lamina, with XY views at the join and inside the proposed extension.](results/edges_native.jpg)

**This boundary has no reference.** The two extensions diverge at z 2283. The largest connected low-signal area on the Lamina proposal contains 42 vertices. Inspect adjacent slices for a tear or a change of sheet. Leave the original unchanged when the evidence is unclear.

We checked the input restriction on [eight published grids](results/edge_eligibility.log) from five scrolls. A fully empty 40 × 40 square next to a 40-cell strip passed the selection checks on one grid. Allowing a populated prefix found a candidate on all eight. This measures which grids the command can accept. Only the PHerc0814 example above was extended in this check.

For a separate geometry test, we transferred the PHerc0814 boundary shape to the nine previously studied 40-cell PHerc0139 extensions. Each method now receives 50 additional known vertices and the same 1,550 hidden vertices. Thin-plate extrapolation had 6,481 large errors or misses across 13,950 targets. Lamina had 159. The worst Lamina case had 63 of 1,550. This is a development test on modified masks. GrowPatch and SurfNet scores from the original squares do not apply. [All rows](results/edge_shapes.csv)

[View the execution logs](results/edge_trial.log) for this boundary, the w059 demo and two square cases run in all four directions. Rotating each result back changed coordinates by at most 0.00025 voxel.

## Reproduce the boundary checks

Use the [benchmark setup](benchmark/README.md#setup). The first command downloads meshes only. The second downloads the needed CT blocks, checks the first suggestion, traces the edge and verifies the exported coordinates. The third reproduces the figure using the same surface, CT and slices.

```sh
python -m benchmark.edge_eligibility --cache work/natural
python -m benchmark.edge_natural --cache work/natural --out work/boundary.tifxyz
python -m benchmark.edge_natural_figure --source work/natural/meshes/pherc0814_46527 \
  --proposal work/boundary.tifxyz --cache work/natural/cache --out work/edges_native.jpg
python -m benchmark.native_readback --tool /path/to/vc_tifxyz2obj --surface work/boundary.tifxyz
```

For the nine transferred outlines, run `python -m benchmark.edge_shapes --cache work/ct`. The [full comparison](results/edges.md#replay-or-rebuild) gives the steps to reconstruct the original squares and check the other methods' published scores. [Sources and licenses](ATTRIBUTION.md)

## Add verified points at the far edge

If you can identify corresponding grid cells on a verified trace beyond the gap, you can now supply their XYZ positions to `lamina.extend`. First keep an automatic copy. Run `--preview` on the **original blank input** to see three suggested grid locations. These are locations to check, with no guarantee of CT support. A point on the right layer at the wrong grid index can still distort the fit.

Try this local example without a scan. It writes an input, three proposals and two simulated pin files for PHerc1667 w030.

```sh
python -m benchmark.edge_check --out work/pins
python -m lamina.extend --sheet work/pins/Input.tifxyz --at 8 48 \
  --direction right --size 80 --strip 40 --preview
python -m lamina.extend --sheet work/pins/Input.tifxyz --at 8 48 \
  --direction right --size 80 --strip 40 --pins work/pins/three.csv --preview
```

Compare `Automatic.tifxyz`, `one.tifxyz` and `three.tifxyz` in the level-zero frame. The example CSV uses positions taken from a hidden reference for practice only. The first row after the header in `one.csv` pins mesh row 48, column 127.

```csv
row,col,x,y,z
48,127,8222.5185546875,11389.3681640625,33264.19140625
```

Use zero-based indices on the input mesh and absolute **level-zero XYZ**, even with a lower-resolution scan or a crop. Use one line per verified blank cell. Duplicate cells, occupied prefixes and cells outside the target are rejected. Preview checks the selection and CSV locally. Fitting additionally checks volume bounds. To rerun the three-point fit with the matching PHerc1667 scan, set `CT_L2` to the complete [Zarr level 2](benchmark/side_transfer.json) array directory.

```sh
python -m lamina.extend --sheet work/pins/Input.tifxyz --at 8 48 \
  --direction right --size 80 --strip 40 --pins work/pins/three.csv \
  --level 2 --volume "$CT_L2" --out work/pins/new.tifxyz
```

The solver holds the supplied points fixed and retraces the other cells. Keep the CSV alongside the result. Inspect both the bend and the join with the strip before using the new copy. If unsure about any point, omit it. [One exact point made a passing extension fail](results/edge_pins.md).

### When only one outer point is clear

Use the point you can verify. A CSV with just the upper or lower location is enough. If the pin is separate from the approved strip, the solver fits both together from the start. If it flags a sharp bend or a degenerate cell, inspect the first reported row and column in CT. A clean bend check alone cannot establish that the surface follows the right winding.

Try this example with no network access after installation. It includes an earlier method that produced severe bends and a case where the new solver still went astray.

```sh
python -m benchmark.edge_offset_demo --out work/outer
d=work/outer/pherc1447_w062__side_5
python -m lamina.extend --sheet "$d/Input.tifxyz" --at 8 48 --direction right \
  --size 80 --strip 40 --pins "$d/bottom.csv" --preview
```

Open `auto.tifxyz` and `direct_bottom.tifxyz` on the same grid. Check the far right against `Reference.tifxyz`, then try `direct_top.tifxyz`. The two proposals use different simulated points. In real work keep the automatic copy when you cannot confirm the correspondence. [All four examples and the error maps](results/edge_offset.md).

## Bridge two strips

Use `--bridge` only when both sides are verified traces of the **same layer on the same tifxyz grid**. The command uses the near strip you specify and the first eight cells directly beyond each line of the square. It leaves both strips untouched and fills only the blanks in the square. It cannot align separate meshes or establish that the far side belongs to the correct layer.

Try a preview offline after [installation](README.md). These four local examples contain artificial blanks on real scans.

```sh
python -m benchmark.edge_span_demo --out work/bridge
d=work/bridge/pherc1667_w030__side_8
python -m lamina.extend --sheet "$d/Input.tifxyz" --size 80 --strip 40 --bridge --list
python -m lamina.extend --sheet "$d/Input.tifxyz" --size 80 --strip 40 --bridge \
  --at 8 48 --direction right --preview
```

The preview shows rows 8–87, near columns 8–47 and opposite columns 128–135. Check the chart registration and the CT on both sides. Inspect `plate.tifxyz` and `opp8.tifxyz` for the geometry-only and CT proposals, then compare with `Reference.tifxyz`. All use level-zero coordinates. To run the fit, set `CT_L2` to the complete PHerc1667 [Zarr level 2 array](benchmark/edge_span_test.json).

```sh
python -m lamina.extend --sheet "$d/Input.tifxyz" --size 80 --strip 40 --bridge \
  --at 8 48 --direction right --volume "$CT_L2" --level 2 --out "$d/checked.tifxyz"
```

The warning at row 10, column 127 points to an all-zero CT profile. Keep the original and leave that area unapproved. Warnings do not remove any proposed vertices. Even a smooth, well-lit result can cross layers. A gross span check rejects distances above 1.5 times the nominal grid span based on median strip spacing. Smaller alignment errors can pass.

[![Four paired CT sections with the two-sided proposal and withheld surface](results/edge_span_ct.jpg)](results/edge_span.md)

[All four examples, including the remaining geometric failure](results/edge_span.md). To handle a non-straight near edge, `--follow-edge` also accepts an occupied prefix of each line. The opposite strip must still be complete. Other neighboring contacts require explicit masks.

## Check a bridge from both sides

For an 80 × 80 blank with straight, registered strips, try a second copy with `--balance-bridge`. This step adjusts a vertex only when CT phase estimates from both ends agree on the direction. It takes no extra XYZ points. Keep the base copy for comparison. Use neither option below with pins, a 40-cell gap or `--follow-edge`.

**Try the results offline** after [benchmark setup](benchmark/README.md#setup). This exports eight examples on two scans. Open `Input.tifxyz`, `Original.tifxyz` and `Balanced.tifxyz` in the same level-zero frame. On PHerc1667 compare the top of window 13 with the small regression in window 10.

```sh
python -m benchmark.bridge_demo --out work/two-sides
d=work/two-sides/pherc1667_w030__side_13
```

**Run with CT** using the same PHerc1667 level 2 array as above. Set the PNG paths to new files outside both input directories and the output meshes. You can use `--sections` with either fit or omit it entirely.

```sh
python -m lamina.extend --sheet "$d/Input.tifxyz" --bridge --size 80 --strip 40 \
  --at 8 48 --direction right --volume "$CT_L2" --level 2 \
  --out "$d/base-copy.tifxyz" --sections "$d/base.png"
python -m lamina.extend --sheet "$d/Input.tifxyz" --bridge --size 80 --strip 40 \
  --at 8 48 --direction right --volume "$CT_L2" --level 2 --balance-bridge \
  --out "$d/second-copy.tifxyz" --sections "$d/balanced.png"
```

Read each section from the near strip to the far one. The gold boundaries mark the gap. The two side ticks at zero mark the proposed surface. The vertical axis follows the local normal, in voxels at the selected CT level. Each panel shows the strongest smoothed drift in one third of the bridge, with the original mesh row or column. Look for a band crossing zero, a jump to an adjacent layer or absent CT. Inspect neighboring lines in the scan before accepting the copy.

A warning names the line with the highest drift when median drift reaches eight voxels. Both results can be wrong without a warning. If the strips disagree, leave the gap open and check both traces in CT. [See the missed failure and all 140 paired trials](results/bridge_drift.md).

## Compare neighboring lines

If a band looks continuous along a row but shifts depth across rows, try `--cross-bridge` in place of `--balance-bridge`. This includes the balanced fit and adds up to 1.5 CT voxels of movement along the original normals. It uses the same CT profiles and takes no extra marks. It works on straight, unpinned 80 × 80 bridges. It leaves both strips fixed, even if one was traced on the wrong layer.

**Offline example.** After [setup](benchmark/README.md#setup), run the first command and open `Input.tifxyz`, `Balanced.tifxyz` and `Cross.tifxyz` in the same level-zero frame. Window 18 on PHerc1667 improves but still fails the geometry check. Window 19 gets worse. [Compare every location](results/cross_bridge.md).

```sh
python -m benchmark.cross_demo --out work/pairs
d=work/pairs/pherc1667_w030__side_18
```

**With the local PHerc1667 level 2 array** in `CT_L2`, run the following to write your own copy and three CT sections. Check the same layer on both strips and adjacent rows before accepting a change. If the scan is black or the registration is uncertain, keep the input and leave the gap open.

```sh
python -m lamina.extend --sheet "$d/Input.tifxyz" --bridge --cross-bridge \
  --size 80 --strip 40 --direction right --at 8 48 --volume "$CT_L2" --level 2 \
  --out "$d/Check.tifxyz" --sections "$d/check.png"
```

## Check one depth on a fitted bridge

If the bridge appears to jump to another layer, check the same point in two CT planes. The new command accepts a **completed** straight 80 × 80 bridge with 40 approved cells on the near side and eight on the far side. Use an unpinned fit. A depth moves the surrounding sheet, so compare copies before merging any edits.

**Try it offline.** Inspect [window 21](results/mark21.png) and [window 23](results/mark23.png). Gold ticks at the top and bottom locate the same mesh vertex. Zero follows the current surface. Positive offsets go down in both views. If the trace is hard to identify in either plane, leave it alone.

The two commands below use simulated answers from the withheld mesh. They need no scan download. Open each pair of `Fit.tifxyz` and `Edited.tifxyz` in VC. Compare [the gains and losses](results/bridge_mark.md) before trying another integer depth in a new folder.

```sh
python -m benchmark.bridge_mark_demo --window 21 --depth -11 --out work/check21
python -m benchmark.bridge_mark_demo --window 23 --depth 11 --out work/check23
```

**With local CT.** Use the same array, pyramid level, crop origin, direction and top-left target position as the bridge fit. This example uses the PHerc1667 level 2 array and the first demo above.

```sh
python -m lamina.bridge_mark --sheet work/check21/Fit.tifxyz \
  --at 8 48 --direction right --volume "$CT_L2" --level 2 --view work/check21.png
```

Read the view ID from the PNG and the signed depth from the ticks. Replace `VIEW_ID` and `DEPTH` below with the ID and a verified integer from −16 through +16, in selected-level voxels. Leave the input unchanged if the sheet is uncertain. Never use the demo answer on a different window.

```sh
python -m lamina.bridge_mark --sheet work/check21/Fit.tifxyz \
  --at 8 48 --direction right --volume "$CT_L2" --level 2 \
  --apply VIEW_ID DEPTH --out work/checked.tifxyz
```

A changed view ID, unsupported depth or missing nearby signal stops the edit. The ID depends on the local mesh, sampled CT, selection and level. The copy records the ID, point, depth and grid settings in `meta.json`. Use `--keep-ink` only to copy an aligned annotation and check it again. Review the surrounding area even when the point looks correct. No part of this check guarantees sheet identity.

## Span a large square

Use `lamina.span` for a **completely blank 160 × 160 square** on one tifxyz grid. Two full 20-cell strips must face each other, or patches must touch all four sides with at least 300 populated cells per side in the 20 × 160 bands. Leave space for a 20-cell band all around. This command uses **every populated cell in that band, including corners**, as an approved point. Check those cells in CT first. A seam between fragments on different layers can escape the continuity check.

Try a masked example without downloading CT. The export contains separate Input, Plain, Span and Reference surfaces. The command below selects the blank region in Input. Keep Reference for comparison only.

```bash
case=0139_w058__13_context_patches_k20_s160__L2
python -m benchmark.context_replay --case "$case" --out work/patch
python -m lamina.span --sheet "work/patch/$case/Input.tifxyz" --at 32 32 --preview
```

Preview should report **4,329** approved cells. Open Input and Span separately in VC3D. Check row 138 in the [CT section](results/context.md) to see where the surface leaves the expected layer. For a fresh CPU repair use the matching PHerc0139 scan, or follow the [single-case CT replay](results/context.md#reproduce).

```bash
python -m lamina.span --sheet "work/patch/$case/Input.tifxyz" --at 32 32 \
  --volume /data/20250728140407-9.362um-1.2m-113keV-masked.zarr/0 \
  --level 0 --out work/repaired.tifxyz
```

For your own sheet, `--at` takes the **zero-based top row and left column** of the square. Missing XYZ must all be −1. If mask.tif is present, use 0 for blank and 255 for approved. Choose an aligned CT level with about five voxels per grid edge. For a crop, give `--origin X Y Z` in selected-level voxels. Keep the sheet in level-zero coordinates. Use `--keep-ink` only for a compatible grid annotation and recheck ink over the new surface.

The command writes a new mesh and updates only the 25,600 target cells. Gaps between patches stay blank outside the target even though the solver estimates them internally. The copy records the top left, size, approved count, level, crop origin and anchor digest in `meta.json` under `lamina_last_span`. Save your original and scan identifier. Check the entire span against CT, especially where the strips end. If the command reports local expansion, inspect the printed row and column in CT before using the copy. The [PHerc1447 strip failure](results/context.md#local-expansion) triggered this warning even though the triangles passed the bend check. A quiet run cannot establish sheet identity. If the layer is uncertain, keep the original. There is no per-cell editor for this mode.

### Compare two fits

First open two predictions of the same gap offline. In VC3D compare the lower edge of the scattered patches in Span and Stiff against the [same CT section](results/span_stiff.md). Keep Reference separate until you have made your comparison.

```bash
case=pherc1447_w062__patches
python -m benchmark.span_stiff --case "$case" --out work/compare
src="work/compare/$case/Input.tifxyz"
python -m lamina.span --sheet "$src" --at 20 20 --preview
```

For the live check set `CT` to the local PHerc1447 array ending in `20250521151220-8.640um-1.2m-116keV-masked.zarr/0`. With your own scan, use the same level and crop origin for preview and both fits.

```bash
python -m lamina.span --sheet "$src" --at 20 20 --volume "$CT" --preview
python -m lamina.span --sheet "$src" --at 20 20 --volume "$CT" --out work/default.tifxyz
python -m lamina.span --sheet "$src" --at 20 20 --volume "$CT" --stiff --out work/stiff.tifxyz
```

Preview samples the 4,427 approved points without writing a surface. This example has zero exact-zero readings. If many appear on your sheet, check the scan mask, level, alignment and missing Zarr chunks before fitting. A clean preview cannot verify the interior.

Both fits start from the **original blank input**. The second doubles the bending penalty and records it in `lamina_last_span.phase_bend`. Inspect the warning near row 46, column 179 on this second copy. Even though the geometry score improves here, the area still stretches to 2.21 times the median. Stiff can also smooth across real curvature and make a repair worse. Leave the original blank if neither proposal follows the sheet.

### When part of the scan reads zero

Check the scan ID, alignment, Zarr level and completeness first. If the volume has missing chunks, restore them before fitting. If it really uses zero as background, you can compare a second fit that ignores phase matches across the mask edge. Avoid this option on signed or normalized CT where zero is an ordinary signal value.

```bash
python -m lamina.span --sheet "$src" --at 20 20 --volume "$CT" --preview
python -m lamina.span --sheet "$src" --at 20 20 --volume "$CT" --zero-aware --out work/alternative.tifxyz
```

Use the same blank input, level, crop origin and target corner for both copies. These commands continue the PHerc1447 example above. It has no zero anchors, so the second command keeps the default fit. [Rebuild an example where the option activates](results/span_sparse.md#reproduce).

At least 10% of approved vertices must read exactly zero to change the fit. The output records the requested option, zero count and actual method in `meta.json` under `lamina_last_span`. On six artificial median cuts this option increased the total error count. Use it only as an experimental comparison. A proposal still covers the whole square, including places where CT provides no evidence. Do not accept an unlit continuation based on its smoothness. Keep the original gap open if the layer cannot be verified.

### Check one depth on a large span

Use this after fitting a **160 × 160** square between two approved **20 × 160** strips. Supply the completed proposal and the same target corner, CT level and origin used for fitting. The rest of the 20-cell band must be blank. Lamina detects left/right or top/bottom strips. Scattered patches and partially filled targets are unsupported.

For a reproducible example, [rebuild the PHerc1447 fit](results/span_mark.md#reproduce) first. The following paths use its level-zero array and its exact local mesh.

```bash
case=pherc1447_w062__stiff_between
sheet="work/mark/$case/Span.tifxyz"
CT=work/ct/PHerc1447/volumes/20250521151220-8.640um-1.2m-116keV-masked.zarr/0
python -m lamina.span_mark --sheet "$sheet" --at 20 20 --volume "$CT" --view work/check.png
```

1. Open the PNG. The gold ticks locate the same point in both CT sections. Depth zero follows the fitted surface. Positive depths run down. Read a whole number from −16 to +16 in voxels at the selected level.
2. Follow the intended layer from both strips. If it leaves the displayed range, the two sections disagree or the scan is dark, **stop here**. Leave the square open in the original. A bright trace can be a different sheet.
3. To try a correction, set `ID` to the view ID and `DEPTH` to the signed reading. Use a new output path. For a practice run only, the [simulated answer](results/span_mark.md#one-development-case) is available after inspection.

```bash
python -m lamina.span_mark --sheet "$sheet" --at 20 20 --volume "$CT" \
  --apply "$ID" "$DEPTH" --out work/reviewed.tifxyz
```

Inspect adjacent CT before accepting the copy. Small corrections stay near the mark. A move of at least eight voxels can spread farther along the span if the current neighborhood is dim and the requested depth is brighter. The input, approved strips and mask stay unchanged. The copy records the view, depth, level, direction and spread under `lamina_span_mark` in `meta.json`. Changing the target, sampled signal or fitted geometry invalidates the view ID. See [ink channel handling](CHANNELS.md) before using `--keep-ink`.

The benchmark cache covers only the reads made during replay. Use that cache only for the exact rebuilt proposal and view above. Use complete matching CT for other inputs. [Read the limitations and all failed trials](results/span_mark.md).

### When the sheet leaves the depth view

If a layer runs off the top or bottom, keep the same completed two-strip fit and request a new view with `--wide`. The probe stays put. Both sections now show **±32** voxels. Gray labels are for context. You can enter depths up to **±24**. Only follow a layer if you can identify it in both sections. Otherwise keep the original gap open.

Try this PHerc1667 example after installing the benchmark dependencies. It downloads public mesh and CT data, checks both strip orientations and exports the horizontal example. Use new output paths.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
case=pherc1667_w030__mark_between
python -m benchmark.span_wide --group development --case "$case" \
  --mesh work/mesh --cache work/ct --out work/wide
sheet="work/wide/$case/Span.tifxyz"
CT=work/ct/PHerc1667/volumes/20251217075048-2.399um-0.2m-78keV-masked.zarr/2
python -m lamina.span_mark --sheet "$sheet" --at 20 20 --level 2 \
  --volume "$CT" --wide --view work/wide.png
```

Read the signed depth in level-two voxels. Set `ID` from the wide PNG and `DEPTH` from your inspection. The [simulated reading and its effect](results/span_wide.md#the-development-rescue) are available for a practice run. Use this partial CT cache only for this exact rebuilt view and copy.

```bash
python -m lamina.span_mark --sheet "$sheet" --at 20 20 --level 2 \
  --volume "$CT" --wide --apply "$ID" "$DEPTH" --out work/checked.tifxyz
```

Outside ±16, the command requires signal at the mark and a surrounding region that disagrees with the approved strips. It compares the proposed change with its mirror image along the normals. If the direction is uncertain it keeps the mark local. It never reverses the entered sign. A refusal creates no copy. Look for a sharp-bend warning and check neighboring sections before using the result. The copy records the spread and slope in `meta.json`. A standard view ID cannot authorize a wide edit.

### If a depth edit creates sharp bends

A corrected point can sit among CT profiles that end halfway through the viewing window. In that situation the ordinary spread can move one point by several voxels and leave its neighbor fixed. Inspect the original and the copy. If the layer is clear at the probe, try the same reading with `--bend-guard` on **the original fitted span**. Use the same view ID and a fresh output directory. For the wide example above, run

```bash
python -m lamina.span_mark --sheet "$sheet" --at 20 20 --level 2 \
  --volume "$CT" --wide --apply "$ID" "$DEPTH" --bend-guard --out work/local.tifxyz
```

For a standard view omit `--wide`. The option changes only how an accepted mark spreads. It tests both diagonals of each quad after rounding to the stored precision. If an edit introduces a sharp or degenerate quad, Lamina tries a local spread that can reach partially visible neighbors. It uses that spread only if the probe keeps its full signed displacement and **no new quad** is flagged. Otherwise the original spread remains in the copy and the command warns you.

Check the reported number of partially visible points moved by at least one voxel. In `meta.json`, `lamina_span_mark.local_retry` tells you which spread was saved. A successful retry also records `partial_ge_one`. Existing sharp bends can remain. A smooth surface can still follow the wrong winding. If neighboring sections are ambiguous, retain the unedited span for review. [See a real CT example with simulated depth and the cost of a wrong reading](results/span_guard.md).
