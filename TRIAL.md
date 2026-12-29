# Would you trace through this gap?

**PHerc0814, volume 20260309142202.** These are two holes in the published mesh. We did not remove any coordinates. No reference surface exists inside either hole in this mesh. A real tear is a reason to leave a gap open.

## Start here · 893 vertices

Follow the gold sheet inward from both ends. Which green line, if either, stays on that sheet across these three consecutive slices? The images use the same contrast and coordinates. Click to enlarge.

[![Three consecutive CT slices, each shown without a trace and with two alternatives](results/compare_893.jpg)](results/compare_893.jpg)

[**Inspect all 17 slices offline**](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_893.zip) · [Report one observation](https://github.com/LiudengZhang/lamina-ct/issues/new?template=field-report.md&title=PHerc0814%20%7C%20893%20%7C%20) · [See the larger gap](#second-case--1158-vertices)

An observation like “neither, the layer disappears near z ___” is useful. Please include the slice where the problem first becomes visible. You can also say you need a wider view. **This picture alone cannot establish continuity.**

## Second case · 1158 vertices

Look at the dark space under the folded sheet. Would you stop tracing here?

[![A second region where the traces may bridge a physical break](results/compare_1158.jpg)](results/compare_1158.jpg)

[Inspect all 17 slices offline](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip) · [Report one observation](https://github.com/LiudengZhang/lamina-ct/issues/new?template=field-report.md&title=PHerc0814%20%7C%201158%20%7C%20)

<details>
<summary>Reveal the two methods and our concern about the second case</summary>

For 893, A uses only boundary geometry and B is the Adaptive CT fit. For 1158, A is Adaptive and B uses only boundary geometry. The geometry comparator uses Lamina's own initializer. Neither comparator is VC3D Manual Fill. The order reverses by design. This is a viewing aid, with no claim of a blinded study.

**We would leave 1158 open pending further inspection.** Near L2 z 3174 the Adaptive proposal crosses a dark region. The smoother alternative may also bridge a discontinuity. The CT evidence here is too weak to endorse a fill. A good fit to the boundary alone cannot resolve this.

[See the surface fibers and same XY slice for both cases](results/natural.jpg)

</details>

## Try an edit without installing anything

1. Extract one ZIP and open the HTML locally in a desktop browser. In **XY slices**, hide **Proposal** and **Rim only**. Toggle **Fixed** off to see the CT alone. Move through the stack, then show each proposal separately. The XY view stays near the largest disagreement between fits when you select a site. It covers only a small part of the volume.
2. Switch to **Surface** and use [Inspect a point](REVIEW.md) to check both sections. Use **Locate on XY** where available. Select a site from 1 to 5 and move its depth with the slider arrows in half-voxel increments. Check the other section, the fiber texture and the XY view again. **Undo** reverses a change.
3. If a section looks unsupported, follow the [partial repair walkthrough](PARTIAL.md). The orange overlay describes the starting fit. Leaving part of the patch open is a manual choice and the striped regions stay open after export.
4. **Record a review locally** saves an optional note with a decision, reason, patch ID, slice and mark count. The [optional timer](REVIEW.md#measure-review-cost-locally) records editor time only. The note does not apply edits or upload anything. Closing the page discards unsaved changes. For a possible tear or layer jump, keep the original.
5. **Download tifxyz** exports a local edited proposal and the marks. The two folders in the original kit are inspection crops in the global level-zero XYZ frame. Use a scratch copy of the matching volume in VC3D to check registration and follow the sheet outside the small stack. Neither crop is a full mesh for merging.

## Use it on a real job

Start with [a copy of your own mesh](REPAIR.md). List enclosed gaps with `--list` or use `--xyz X Y Z --redo N --preview` on a suspected jump. Verify the intended winding before tracing. A redo compares to your original trace. It never supplies that trace inside the target to the solver.

For a fair field test, pick the next eligible patch before seeing a result. Compare a normal VC3D repair and a Lamina-assisted repair on independent copies. Use different operators for the same region if possible, swapping roles on the next region. With one operator, alternate methods across comparable fresh regions and disclose that the regions differ.

- Count preparation, active correction and final inspection separately. Include unsuccessful attempts, time spent on rejects and import failures.
- Have a second reader check the same XY range and flattened fibers without method names if possible. Record keep, keep after edits, reject, or leave open. Note the first suspicious slice and whether a later check reversed the decision.
- Compare accepted patches per total person-hour alongside wrong-layer counts and unresolved cases. A correct decision to leave a tear open is worth reporting separately. A screenshot opinion alone is not a workflow test.

[Share one result or blocker](https://github.com/LiudengZhang/lamina-ct/issues/new?template=field-report.md). A public issue is optional. Do not post private data, internal paths or unpublished scans. The current evidence covers automated tests, simulated marks and our own inspection. We have no independent timing or acceptance result from the Annotation Team.

## Locate and reproduce

| Gap size | First missing row, column | XY focus row, column | L2 slices | Center in L0 z | Fixed vertices |
|---:|---:|---:|---:|---:|---:|
| 893 | 115, 1196 | 142, 1204 | 1784–1800 | 7169.5 | 3040 |
| 1158 | 450, 1332 | 474, 1345 | 3166–3182 | 12697.5 | 3234 |

Both holes passed the [selection checks](REPAIR.md#selection-limits) on the [auto-grown segment](ATTRIBUTION.md#pherc0814-field-examples). The scan of small components also found two with discontinuous rims (96 and 641 vertices) and one without a complete valid neighborhood (869). All three were skipped. The two separate outputs changed exactly 893 or 1,158 vertices respectively. Each preserves every XYZ value outside its own gap. The [native VC3D converter test](results/native.md) checks geometry, UVs and triangulation. We have not verified the GUI workflow in a production project or established that either fill is physically correct.

Use a fresh directory from a checkout with Python 3.11+, curl 7.76+ and about 350 MiB free. Full reproduction downloads the public mesh and selected CT chunks. The script checks input hashes, prints the commands for both cases and verifies every unaffected coordinate. For one example use `--gap 893`.

```sh
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m benchmark.natural --gap both
python -m benchmark.package_gaps work/natural --out work/kits
```

For [review directly against the original gap](PARTIAL.md), use `--source`. To test a full merge from a proposal, make an edit in **the HTML created by this run** and download the ZIP. Supply the complete generated proposal, the matching HTML and the actual path to the exported marks. Leave the downloaded example kit intact.

```sh
python -m lamina.merge --base work/natural/gap_893.tifxyz \
  --panel work/natural/gap_893.html --edits ~/Downloads/Lamina_patch.zip \
  --out work/reviewed_893.tifxyz
```

The following optional checks use the [benchmark dependencies](requirements-benchmark.txt) and Playwright. Set `--chrome /path/to/chromium` on browser commands if using an existing Chromium installation.

```sh
python -m pip install -r requirements-benchmark.txt playwright
python -m playwright install chromium
python -m benchmark.browser_check work/natural
python -m benchmark.quicklook --kits work/kits
python benchmark/field_figure.py work/natural
```

The quick views use the editor's slice renderer and a shared contrast range across the 17 images. The [overview](results/natural.jpg) shows each fit's own CT texture with shared surface contrast within each row. Its input panel hides pixels touching the gap. Its static section lines omit quads straddling the boundary. The editor includes those transition triangles. [Data credits](ATTRIBUTION.md) · [Separate experiment with known coordinates](results/irregular.md)
