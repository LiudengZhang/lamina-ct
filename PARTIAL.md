# Keep the reliable part of a repair

A blank area may be a physical break. You can leave part or all of a missing gap open while you check the rest. The editor works offline. It produces a separate local patch. A second command applies the review to a new copy of the full mesh.

[Download the PHerc0814 example](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip) · [Read the signal rule](results/support.md) · [Check native compatibility](results/native.md)

## Try one disputed area

1. Extract `gap_1158.zip` and open `gap_1158.html` in a desktop browser. At level 2, z 3174, look for the green trace crossing dark space. Toggle the proposal off. Inspect the neighboring slices.
2. Click **Inspect on surface**. Orange marks the largest connected area with weak CT signal in the starting fit. Toggle the orange overlay to see the underlying texture. Both the warning and the lack of one can be misleading.
3. Select **Leave open** and paint only the part you cannot trace. Adjust the radius in mesh steps. **Restore** puts back a proposed region. **Undo** reverses one stroke. The fixed rim is protected. To reproduce the illustration below, use **Leave weak area open** once on an unedited copy.
4. Check the striped region and the number of vertices left open. Switch back to **XY slices**. The green curve now stops at the omitted area. The optional pink comparator still shows the complete alternative. If neither side can be trusted, choose **Leave entire gap open** or close the page without using the proposal.

| Starting fit with the signal hint | Example of an explicit exclusion |
|---|---|
| ![Orange shows weak CT support near the starting surface](results/weak.png) | ![Stripes show the area that will stay open on export](results/excluded.png) |

![Same section after an explicit exclusion. The green trace now stops on either side of the dark area.](results/section.png)

**The physical tear boundary is unknown.** In this run the operator action excluded 271 weak vertices. Another 21 would no longer belong to a complete quad connected to the rim, so the export leaves 292 open and retains 866 candidate vertices. There is no reference inside the gap. We would still inspect a wider volume before using either side.

## Edit separated regions independently

Suppose you can trace the sheet on one side of a possible break but have no reason to move the other side. By default a depth mark influences the original proposal across the opening.

1. Open the [893-vertex example](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_893.zip). In **Surface**, select **Leave open** and paint a narrow strip all the way across the proposed area. Keep site 1 on one side and site 2 on the other.
2. When the editable surface splits, **Edit separated regions independently** appears below the brush. Enable it. The count shows how many pieces lack a mark. Those pieces keep the starting fit. A path through the fixed rim alone cannot carry a correction.
3. Return to **Select site**, change one depth and toggle the option to compare the two fits. Check the green trace against the CT on both edges. If you restore a connection so only one piece remains, the option switches off. **Undo** restores the previous state.

| Shared correction across an opening | Independent corrections |
|---|---|
| [![A mark below the striped row changes the green line above it in the column view](results/split_before.png)](results/split_before.png) | [![The green line follows the original depth on the unmarked side](results/split_after.png)](results/split_after.png) |

Open either screenshot at full size and compare **Along the column**. The test left row 134 open and moved site 1 by +8 voxels. The unmarked side had 421 editable vertices. Of these, 119 moved by more than two voxels with the standard correction. All 421 stayed still with the option on. Both exports retained 866 proposed vertices. This is a [controlled edit](benchmark/ISOLATION.md). The actual break location and correct depth are unknown.

## Review first on your own data

Use the [selection and registration guide](REPAIR.md). With an empty, enclosed component, omit `--out` to generate only a review page. The commands below use the full registered PHerc0814 level-two Zarr array and the original full mesh. Replace the paths with your local copies. For a cropped array specify the [selected-level origin](REPAIR.md#on-your-own-data).

```sh
python -m lamina.repair --sheet original.tifxyz --list
python -m lamina.repair --sheet original.tifxyz --at 450 1332 --volume scan.zarr/2 --level 2 --review inspect.html
```

Edit `inspect.html`, then choose **Download partial tifxyz**. Keep the downloaded archive intact. It contains an inspection crop with global XYZ and a review record. The separate **Download review note** action only records an assessment. Never replace a full mesh with an inspection crop.

```sh
python -m lamina.merge --source original.tifxyz --panel inspect.html \
  --edits ~/Downloads/Lamina_patch.zip --out reviewed.tifxyz
```

Before reusing the result, check registration in a scratch project using the same CT volume. Give simultaneously loaded copies distinct folder names. The merge writes the geometry, updated bounds and an existing validity mask. Keep a separate copy of external annotations and other sidecar files.

## What changes

- **Scope.** Partial export is enabled only on newly generated panels for originally missing gaps selected by `lamina.repair`. It is disabled for `--redo`, manually supplied masks and third-party complete traces. Use the current merge command. Older versions reject a partial archive to avoid silently refilling it.
- **Geometry.** A site inside an excluded area loses its mark. Undo restores the mark. Restoring vertices alone does not restore a removed mark. By default marks propagate over the original fitted plate. With independent edits enabled, each piece uses only its own marks. Editable vertices on a common complete quad belong to the same piece. A narrow bridge can still carry a correction. Neither mode reruns the CT solver. Verify both sides independently.
- **Connectivity.** Keep vertices in complete quads connected by a shared corner to a complete quad touching the fixed rim. The result may have multiple components attached to different parts of the rim. Isolated fragments remain open. Holes use −1 in all three channels and 0 in an existing `mask.tif`. Kept vertices use 255 in that mask.
- **Matching.** `--source` checks scale, crop location, exact local fixed XYZ, target emptiness and any validity mask. It refuses changed geometry inside the gap. `--base` still accepts the matching complete proposal. Geometry outside the panel is preserved. The local checks cannot verify the identity of an entire scan. Use the same project and registration.

## Reproduce the browser test

Follow the [field setup](TRIAL.md#locate-and-reproduce), including the optional Playwright installation. Choose a new output folder. The test operates on newly generated editors with the network disabled.

```sh
python -m benchmark.partial_check work/natural --out work/partial
```

On the 893-vertex example, the test drags a brush, restores vertices, undoes the restoration and retains a half-voxel depth edit. On the 1,158-vertex example it explicitly selects the low-signal area. On both, the browser export exactly matched both merge paths in float32. Every vertex outside the target was unchanged. Leaving the whole gap open reproduced the input XYZ. [Data credits and licensing](ATTRIBUTION.md#pherc0814-field-examples)

### Test a cut with independent edits

Use the same field setup and a new output directory. The second command also needs the [native converter](results/native.md).

```sh
python -m benchmark.isolation_check work/natural --out work/split --capture
python benchmark/native_readback.py --tool /path/to/vc_tifxyz2obj --edits work/split/*.zip
```

For both gaps the browser test cuts a row and a column on separate copies and tries each with and without the opposing-mark option. All eight exports matched both full-sheet merge paths. The [native log](results/native_isolation.log) repeats the five original kit meshes and reads the eight additional exports. All coordinates matched in float32. To check only the displacement fields without downloading a full sheet, run the [offline replay](benchmark/ISOLATION.md#reproduce-offline).
