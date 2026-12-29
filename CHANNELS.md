# Keep an ink annotation on a repaired mesh

If your full input mesh carries a registered **annotation** named `ink.tif`, use
`--keep-ink` to copy that file byte for byte into a new full-size mesh. Keep
the original. Recheck any labels over moved vertices against the CT. A label
at the same row and column can now refer to different material. Regenerate
model predictions or rendered textures after changing a surface.

For a [reviewed gap](PARTIAL.md#review-first-on-your-own-data), use the original
mesh at merge time. The editor and its downloaded patch do not need a copy of
the annotation.

```sh
python -m lamina.merge --source original.tifxyz --panel inspect.html \
  --edits ~/Downloads/Lamina_patch.zip --out reviewed.tifxyz --keep-ink
cmp original.tifxyz/ink.tif reviewed.tifxyz/ink.tif
```

| Command with `--out` | Where `--keep-ink` reads the file |
|---|---|
| `lamina` or `lamina.repair` | `--sheet` |
| `lamina.merge` | `--source` or `--base` |
| `lamina.combine` | `--adaptive` only |

For a retrace with later edits, supply the flag both when generating the
proposal and when merging against it with `--base`. An HTML-only review needs
the flag only on merge. A missing or incompatible requested file fails the
export. The input must stay unchanged while the command runs.

## What is checked

- The output keeps the original grid dimensions and indexing. The ink file
  must be a regular, single-image grayscale TIFF with top-left orientation,
  unsigned 8- or 16-bit samples and a positive integer number of pixels per
  grid cell along each axis. The checks inspect the TIFF layout and data
  ranges. They cannot establish registration or validate every compressed pixel.
- By default the output contains XYZ, metadata and the existing validity mask
  if present. Additional TIFFs left on the primary input are listed on stderr.
  Keep backups of all other files, including approval and growth channels.
  This command does not transfer VC3D project state.
- Earlier exports could retain the input's `inpaint_support` counts in
  `meta.json` without the corresponding TIFF. A local regression reproduces
  this with synthetic metadata. Lamina now marks inherited support as
  `not_scored`, removes those counts and omits the old support TIFF. The
  [CT signal hint](results/support.md) is a separate measurement.
  This change applies even without `--keep-ink`.

## Round-trip checks

[Automated tests](tests/test_channels.py) cover repair, merge, combining
proposals, incompatible files and failed-export cleanup. Run
`python -m pytest -q tests/test_channels.py`. The [native geometry
check](results/native.md) also read the synthetic 50 × 54 proposal and
edited mesh with exact float32 coordinates and 5,194 triangles each.
The converter verifies geometry. We checked ink separately by comparing bytes.

We also tested a copy of the 654 × 2,186 [PHerc0814 field mesh](TRIAL.md#locate-and-reproduce)
with a **synthetic** 2× uint16 ink channel. The [browser replay](PARTIAL.md#reproduce-the-browser-test)
provided a partial edit and a full rejection on each gap. In all four
exports the ink file was byte-identical, the patch coordinates matched the
browser output and coordinates outside the patch stayed unchanged. Partial
edits changed 847 and 866 vertices respectively. Both rejections changed zero.
These checks do not establish annotation accuracy or correct registration
inside a live VC3D project.

To repeat the file comparison, prepare `work/natural` and `work/partial`
with the linked field and browser instructions. Use fresh output names.

```sh
python - <<'PY'
from pathlib import Path
from shutil import copytree
import numpy as np
import tifffile
from lamina import cli, merge

root = Path("work/natural")
src = Path("work/channel-test.tifxyz")
copytree(root / "meshes/PHerc0814_20250929040153.tifxyz", src)
h, w = cli._sheet(src)[0].shape[:2]
ink = np.arange(4*h*w, dtype="u2").reshape(2*h, 2*w)
tifffile.imwrite(src / "ink.tif", ink, compression="deflate", metadata=None)
for size in (893, 1158):
    for kind in ("partial", "all_open"):
        out = Path(f"work/{kind}_{size}.tifxyz")
        merge.merge(src, root / f"gap_{size}.html",
                    Path(f"work/partial/{kind}_{size}.zip"), out,
                    source=True, keep_ink=True)
        assert (out / "ink.tif").read_bytes() == (src / "ink.tif").read_bytes()
PY
```

[Data credits and licensing](ATTRIBUTION.md#pherc0814-field-examples)
