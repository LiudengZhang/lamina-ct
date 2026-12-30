# Compare how far an edit travels

Start with a completed two-strip span. Save two copies from the same input and signed reading. Never use the first edited copy as the input to the second command.

## Practice on a simulated gap

From a checkout with the benchmark dependencies installed, rebuild the earlier PHerc1667 example locally. Use a fresh output directory. The first run downloads public data and can take several minutes. The cache covers only this example.

```bash
python -m benchmark.span_spread --group example --mesh work/mesh --cache work/ct \
  --out work/practice.tifxyz
```

Use the volume path and level printed by the command. The practice square is centered in its local grid. For each axis, subtract the target side length from the full grid length and divide by two to get the starting index. For your own surface, follow the [span instructions](EXTEND.md#check-one-depth-on-a-large-span) and use your own target corner and registered scan.

## Compare two copies

Set the shell variables below to your input directory, volume, pyramid level and target corner. Keep all outputs outside the input directories. Request a fresh wide view.

```bash
review_span() {
  python -m lamina.span_mark --sheet "$SHEET" --volume "$CT" --level "$LEVEL" \
    --at "$ROW" "$COL" --wide "$@"
}
review_span --view work/inspect.png
```

Read both planes. Set `ID` to the printed view ID and `DEPTH` to your signed reading in selected-level voxels. If you cannot follow the layer, keep the original under review.

```bash
review_span --apply "$ID" "$DEPTH" --bend-guard --out work/ordinary.tifxyz
review_span --apply "$ID" "$DEPTH" --adaptive-spread --out work/adaptive.tifxyz
```

Adaptive spread includes [bend protection](EXTEND.md#if-a-depth-edit-creates-sharp-bends). The command compares how many points move at least one voxel. Check adjacent CT sections in the affected area before choosing either copy. A smaller footprint can limit a mistake but also lose useful corrections. A larger one can extend a correction or carry an error farther.

In each copy, inspect `lamina_span_mark` in `meta.json`. A null `radius_override` keeps the original spread with bend protection. The adaptive copy records both displacement counts before rounding. The [paired results](results/span_spread.md) show a wrong reading that still left a smooth surface. [Data attribution](ATTRIBUTION.md#scattered-patches-and-two-strip-spans).
