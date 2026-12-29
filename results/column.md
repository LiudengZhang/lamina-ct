# Correcting the column view in the offline editor

**If you downloaded an earlier editor, reopen the [updated example](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/PHerc0814.zip) or regenerate the HTML for your own patch.** The old HTML contains its own copy of the renderer. Recheck any manual choices that relied on the column view. Keep the original panel with its export because review files are bound to that panel.

In the PHerc0814 worked example, after applying the five simulated marks and selecting site 3, the old renderer sampled the column at the wrong positions and most of the view went black. The column should meet the row at the same selected vertex and show the entire reslice.

**Before** · [Previous revision](https://github.com/LiudengZhang/lamina-ct/tree/9312c7384bb6415622ed1743e59b914fef6b5271)

![The column reslice goes dark after its first fifth](column_before.png)

**After** · Same example, site, camera and depth marks

![The corrected column reslice spans the display](column_after.png)

The renderer multiplied the dense row index by the sampling step twice. The correction indexes row `i` of the dense texture at the selected column. [Regression tests](../tests/test_axial.py) cover steps 2 through 5 and both section directions. This was a display failure in Lamina. The automated solver and geometry score never read the displayed pixels. Human choices made with the old view could still be affected.

## Verification

Use the optional Playwright setup in the [trial guide](../TRIAL.md#locate-and-reproduce) and run from the repository root. The test opens each archived demo locally with networking off, saves the column canvas and compares every byte of the three exported coordinate TIFFs.

```sh
mkdir -p work
curl -fL https://raw.githubusercontent.com/LiudengZhang/lamina-ct/9312c7384bb6415622ed1743e59b914fef6b5271/examples/PHerc0814.zip -o work/old.zip
python -m benchmark.check_column work/old.zip --out work/column
```

The log reports canvas width, height and number of columns with more than 40 pixels whose red channel is above zero. This simple display check is specific to this example. It says nothing about tracing quality.

```text
Chromium 158.0.8127.0
before [970, 200, 200]
after [970, 200, 970]
X, Y and Z exports match byte for byte
```

[Worked example and CT credits](../ATTRIBUTION.md#interactive-editor-and-additional-trials)
