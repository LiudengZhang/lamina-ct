# Extend a surface at an open edge

Use `python -m lamina.extend` when one side of a sheet is already traced and the next part is blank in the same tifxyz grid. The tool can find an uneven edge, keep the populated part of the grid and write a **new copy** with a proposed extension. It runs on CPU. Inspect the winding in VC3D before accepting the new geometry.

For a hole surrounded by known points use [repair and offline review](REPAIR.md). Open extensions have no enclosing rim, so the five-site editor is unavailable for them.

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
