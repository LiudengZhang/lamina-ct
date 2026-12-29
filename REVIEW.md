# Check a repair before committing it

Try the [893-vertex gap](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_893.zip) or the [1,158-vertex gap](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip). Extract the ZIP and open the HTML locally. Both are holes in the published PHerc0814 mesh. Neither has a known surface inside the hole. Treat each fill as a suggestion.

## Check one mark before placing the next

When you pin one depth the editor shows how many other retained targets move by more than two voxels. Turn on **Limit this mark’s reach** to keep the same pin while reducing shifts farther away. Compare both sections. A wider bend may require the ordinary correction. Adding a second mark disables this option. Undo restores it. The export records the active method and requires a compatible merger.

If the displayed CT is black within two voxels of the depth, inspect adjacent slices first. The preview shortcut opens another site read-only. **Back to marks** returns without changing any depths. A black interval can arise from contrast clipping or masking. An illuminated site can still be on the wrong layer.

[Try the two single-mark examples and check the exported meshes](results/one_mark.md)

## Choose sites with stronger CT signal

When generating a review with `python -m lamina.repair` or `python -m lamina`, add `--signal-sites` alongside `--review` to try moving weak sites before you open the editor. The option compares the local CT peak with peaks on the approved rim. It can leave weak sites in place if there are too few alternatives. Check both sections even at a bright spot. A neighboring layer can also give a strong signal.

[Try w057 with replacement sites](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/visible_w057.zip) and compare it with the original. Across [12 other windows](results/visible.md), 21 of 24 simulated requests received answers with the default order and 23 with the option. Both layouts left two failed cases. Under an artificial obstruction, relocating sites made the two-request result worse. The default stays unchanged. [See how a second mark can help or hurt](results/second_mark.md).

## Check the layer between marks

1. Hide the traces in **XY slices**. Follow the papyrus from the fixed rim across several planes. Restore the proposal to see where it crosses the scan.
2. Switch to **Surface** → **Inspect a point**. Click any sampled grid vertex to move both CT sections there. In the larger example you can jump to a weak signal with **Inspect on surface**. The orange overlay refers to the starting proposal.
3. Use **Locate on XY** for a cyan ring on the nearest embedded plane. Outside this small stack or on a vertex left open, the control is disabled. Use the wider scan if needed.
4. **Back to marks** restores depth controls. Only the five numbered sites can be pinned. Leave an uncertain part open with the [exclusion brush](PARTIAL.md).

![Read-only sections at the weak part of the larger PHerc0814 gap](results/probe.png)

## Compare the starting fit with its rim

Choose **Surface → Inspect largest disagreement**. The editor opens both curved sections at the strongest local difference between the starting proposal and a smooth continuation of the approved rim. An orange dashed line shows the rim-only depth projected onto the proposal normals. Toggle the line to see the CT underneath. The projection is drawn where it diverges from the current fit within the sampled range. Check the same winding in XY. A depth projection can hide sideways differences between the two meshes.

[![Starting fit and the rim-depth projection on the smaller PHerc0814 gap](results/disagreement.png)](results/disagreement.png)

This shortcut always refers to the starting proposal. It neither creates a sixth editable site nor identifies a layer jump. On seven later examples with geometric errors the suggested point was within five grid cells of one in only two cases. [Localization results and limitations](benchmark/PRIORITY.md)

## Resolve a disagreement between marks

An amber warning means that one mark differs by more than eight voxels from a smooth prediction using the other marks. After five marks a blue **Optional check** can also appear when the largest discrepancy is above seven voxels and exceeds the next by at least three. [The replay of these prompts](benchmark/ALERT.md) includes cases where clearing the suggested mark would have made the result worse. A genuine fold can do that too. Select **Compare without this mark** to see a dashed pink alternative in both curved sections. Green remains the current repair. The count tells you how many other retained vertices would move by over two voxels if you cleared that mark. It measures how much the surface depends on that mark. A strong effect alone does not indicate an error.

To reproduce the example below, open the smaller gap, set site 1 to +12 voxels and pin sites 2–5 at zero. This deliberately exaggerated shift is for illustration only. The white dashed line is the original fit. Pink coincides with it in this example.

<img src="results/omit_preview.png" width="495" alt="Example of the two CT sections with a deliberately displaced first mark and its leave-one-out preview">

Follow the layer again. Keep the mark if supported, change the depth, or choose **Clear site** to let its neighbors predict it. **Pin at 0** fixes the starting depth and has a different effect. **Undo** restores the last edit. The preview never drops a mark on export.

**Limit spread of opposing marks** is experimental and starts off. Try positive and negative shifts, then toggle it to compare two fits with the same pins. The local version attenuates distant displacements and uses the rim to guide the intervening surface. With all marks on one side both versions give the same answer. Keep checking the XY stack. A smaller affected area can still be on the wrong layer.

## Compare shorter reach for several marks

If moves in opposite directions disturb the surface between marks, make a separate offline panel. Run `python -m lamina.compact --review original.html --out shorter.html`. Open both files locally and enter the same depths. Leave the other correction options off for this comparison. The second panel keeps the CT and sites and shortens each mark's reach. It starts without edits or simulated answers.

Compare both sections at and between the marks. Broad bends often need the original panel. [See the failure on w058 and the improvement on PHerc1667](results/compact.md). For any export from the second panel, use **shorter.html** for the merge. The original panel will reject that ZIP. Neither file overwrites your source mesh.

## Save only what you trust

If the striped area divides a repair, [edit the pieces independently](PARTIAL.md#edit-separated-regions-independently) to keep each correction on its own side. Reinspect the edges before export.

The [partial merge instructions](PARTIAL.md#review-first-on-your-own-data) explain how to apply the downloaded ZIP to a new copy of the full input sheet. Keep the exact HTML page that generated the ZIP. The edit record identifies the panel, omissions and experimental strategy. Older importers reject experimental records. With the current importer, earlier ordinary edits still work against their original panels.

A full-size mesh with a registered ink annotation can use [--keep-ink](CHANNELS.md). Confirm that labels remain meaningful wherever the surface moved. The offline ZIP contains a geometry crop and review record only.

## Measure review cost locally

Expand **Record a review locally** and choose **Start timer** if you want a record. Pause before leaving the editor. Hiding the tab pauses the clock and returning requires a manual resume. The optional JSON note records elapsed editor time, the decision and counts such as changed sites, undo actions and visited XY planes. Moving the slider can create many input events. A depth change count is not a count of independent decisions. The timer is off initially, no information is sent, and closing the tab discards unsaved notes.

For an end-to-end comparison, record setup, import and final inspection separately. Keep unsuccessful attempts in total person-time. Compare accepted repairs per person-hour, wrong-layer decisions on a second read and unresolved gaps. Record sound decisions to leave real tears open separately. [A paired field protocol](TRIAL.md#use-it-on-a-real-job) describes the comparison. We have no independent human timing result.

## Verify the software

[Recompute the 87 simulated repairs and 586 perturbations](benchmark/REVIEW.md). These answer geometry and review-budget questions only.

With Python, Playwright and its Chromium installed, run the interaction check from the repository root.

```sh
python -m benchmark.inspection_check --capture work/inspection
```

We exercised both kits offline at desktop and mobile widths. Probing, comparing without a mark and undo left the corresponding ZIP bytes unchanged. [The full-sheet test](PARTIAL.md#reproduce-the-browser-test) also compared the two browser exports with their merged meshes. Using two opposite marks on each partially open gap preserved every outside coordinate and matched the downloaded patch exactly. [Native readback log](results/native_complete.log) covers 14 input and output meshes. The [native converter](results/native.md) verifies coordinates and triangles. The VC3D graphical workflow and scientific acceptability remain unverified.

[Data sources and attribution](ATTRIBUTION.md#pherc0814-field-examples) · [CC BY-NC 4.0 for data and screenshots](https://creativecommons.org/licenses/by-nc/4.0/) · [MIT for code](LICENSE)
