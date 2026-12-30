# Lamina CT 2.2 · first repair

## Try the browser editor

[Download the PHerc0814 gap](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip) and extract it. Open `gap_1158.html` locally in a desktop browser. The page includes the CT sections. It runs offline.

1. In **XY slices**, toggle **Proposal**. Follow the same sheet from both sides across neighboring slices. The green line crosses a dark interval.
2. Choose **Inspect on surface**, then **Leave weak area open** once. The striped area includes 271 weak points and 21 more that would be disconnected. Expect 292 open and 866 proposed. For a possible tear, you can leave the entire gap open.
3. Choose **Download partial tifxyz**. Keep `Lamina_patch.zip` intact with the HTML. It contains the reviewed crop and a record of the decisions. The two folders in the original download are inspection crops. Keep them separate from the complete sheet.

This exercise demonstrates how an exclusion survives export. The true surface inside this gap is unknown. Inspect a wider volume before using any proposed geometry.

## Put your decision on a full copy

Use a Python 3.11+ virtual environment. From the folder with the downloaded [source ZIP](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/downloads/lamina-ct-2.2.2.zip), run the first line. If you have already extracted the source, run `python -m pip install .` inside it instead. Dependency installation needs network access or a local wheel cache.

```sh
python -m pip install ./lamina-ct-2.2.2.zip
```

In the directory containing your HTML and browser export, run

```sh
lamina-example --fetch --panel gap_1158.html --edits Lamina_patch.zip --out reviewed.tifxyz
```

The command downloads the original public sheet (about 17 MiB) into temporary storage, verifies the four file hashes, replays the marks and exclusions, and reads back a **new** mesh. Nothing is uploaded. With the single exclusion above, expect 866 proposed points and 1,428,486 unchanged grid entries outside the gap. Use a new output name for every trial. If the browser renamed your download, pass its actual name.

Already have the original full mesh? Replace `--fetch` with `--source path/to/original.tifxyz` for offline replay. This example command accepts only the two [real PHerc0814 kits](https://github.com/LiudengZhang/lamina-ct/blob/main/TRIAL.md). Keep the HTML and ZIP for provenance. Inspect the new copy with the matching scan in a separate VC3D project.

## Work on your own scroll

Run `lamina-repair --sheet original.tifxyz --list`. Choose an eligible empty gap. Replace ROW and COL with a listed pair and use the registered array at the stated resolution. Here the path represents a full level-two Zarr v2 array.

```sh
lamina-repair --sheet original.tifxyz --at ROW COL --volume scan.zarr/2 --level 2 --require-chunks --review inspect.html
```

Check any CT warning at the reported zero-based row and column in the original grid. If all samples are zero, verify the CT path, level and `--origin` before using the result. Warnings leave all proposed points in place. Noise and adjacent layers can pass the signal check. Inspect the sheet in CT even when there is no warning.

Use `--require-chunks` for a dense scan. If the command reports a missing key, restore the local blocks and rerun. For intentionally sparse arrays, omit this flag only after confirming the fill value represents the absent data. A missing block with no defined fill always stops the fit.

Open the new page and review both sections. After downloading your edit, apply it to a copy with

```sh
lamina-merge --source original.tifxyz --panel inspect.html --edits Lamina_patch.zip --out reviewed.tifxyz
```

Check [scale, origin and selection limits](https://github.com/LiudengZhang/lamina-ct/blob/main/REPAIR.md) first. The editor expects an enclosed gap up to 80 × 80 with a complete 15-cell rim. One-sided extension and Span are experimental. For an edge or separated strips, see [lamina-extend and lamina-span](https://github.com/LiudengZhang/lamina-ct/blob/main/EXTEND.md). Preserve original annotations and sidecars separately.

MIT software © 2026 Liudeng Zhang. G. Angelotti et al., *Vesuvius Challenge – CT Scans of Herculaneum Papyri*, 2026. [Dataset citation](https://scrollprize.org/data#how-to-cite) · [Sources and modifications](https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md). The scans, mesh, example crops and edited geometry remain under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
