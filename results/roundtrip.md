# From a real gap to a reviewed full mesh

[Try it without a checkout](../START.md) · [Original gap and CT](../TRIAL.md) · [Export rules](../PARTIAL.md) · [VC3D setup](native.md#reproduce)

**PHerc0814, one existing 1,158-point hole.** We rebuilt the automatic proposal from the public scan, opened the matching kit in offline Chromium 131, chose **Leave weak area open** once and downloaded the partial patch. These are scripted actions. The true surface inside the hole is unknown.

[![The green line stops at the omitted region of the same CT slice.](section.png)](../PARTIAL.md)

| Stage | Observed result |
|---|---|
| Full input | 654 × 2,186 grid, two eligible holes and three skipped small components |
| CPU fit | 1,158 proposed vertices. The starting rim contains 3,234 fixed vertices |
| Browser export | 271 weak points plus 21 disconnected points left open. 866 retained |
| Full copy | 866 new XYZ triples. All 1,428,486 grid entries outside this hole unchanged |
| Native conversion of the full copy | 580,736 vertices, 1,143,770 triangles. Exact float32 XYZ and expected connectivity |

The full count includes valid vertices from the rest of the sheet. No inpainting was enabled. Rejecting the entire repair restored the input XYZ. The editor needs no network. Fetching a complete original for replay is optional.

## Reproduce the result

Use a full source checkout, Python 3.11+, curl, Chromium, Playwright for Python and the [native converter](native.md). Set `CHROME` and `VC` to the executable paths. Allow at least 2 GiB for conversion and verification. Choose one source for the full sheet before running the commands below.

- **Already have the original?** Set `SOURCE` to the path of the unmodified `PHerc0814_20250929040153.tifxyz` directory. The browser test and full-copy replay can run offline with dependencies installed. The included inspection crop cannot replace the original.
- **Need the original?** After installing the dependencies, run `python -m benchmark.natural --gap 1158` from the checkout with a fresh `work/natural` directory. This downloads data and rebuilds the CT proposal. Set `SOURCE=work/natural/meshes/PHerc0814_20250929040153.tifxyz`.

Use new output paths. With no data server and no original mesh, you can still run `benchmark.native_complete` to check the bundled meshes and browser exports. The last two commands require the full sheet.

```sh
python -m pip install ./downloads/lamina-ct-2.2.2.zip
python -m pip install playwright
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m benchmark.native_complete --chrome "$CHROME" --tool "$VC" --out work/browser
lamina-example --source "$SOURCE" \
  --panel work/browser/gap_1158.html --edits work/browser/partial_1158.zip \
  --out work/reviewed.tifxyz
python -m benchmark.native_readback --tool "$VC" --surface work/reviewed.tifxyz
```

The CT rebuild checks the source hashes. The browser uses the distributed example. Both gave the same panel ID in our build. The full-copy command checks source hashes and panel identity, replays the record, checks the change mask and reads back the saved XYZ. The [converter check](../benchmark/native_readback.py) verifies the UV correspondence and both triangles of every complete quad.

**2.2.2 replay.** We installed the new source ZIP outside the checkout, replayed the refreshed 1,158-point browser kit on the original mesh and verified the full copy with VC3D. The XYZ digest and native counts match 2.2.1.

**2.2.1 replay.** With the 2.2.1 ZIP installed outside the checkout, we repeated the offline browser export, applied it to the hash-verified cached original and converted the reviewed copy with VC3D. The reviewed XYZ digest and native counts above matched 2.2.0.

**2.2.0 baseline.** We installed the original source ZIP outside the checkout in a fresh Python 3.12 environment. The five commands opened, the editor rendered identically and the CT fit matched the development fit exactly. We compared each of eight exports from the two real holes (one mark, partial, mixed and reject-all) with its window on a fresh full copy. All matched at float32 precision. These checks cover file handling and scripted edits. They do not measure tracing speed or verify a physical tear.

## Check the download

The [2.2.2 source ZIP](../downloads/lamina-ct-2.2.2.zip) includes the solver, local editor assets, installation metadata, license and start guide. It omits datasets and benchmarks. To rebuild from the corresponding revision, run `python -m benchmark.package_cli --out work/package`. Compare extracted contents if compression libraries differ.

| SHA-256 input | Digest |
|---|---|
| Source ZIP 2.2.2 | `f83e56e9a09965f5dea60f17d6783891d778a7d098c5252191676943b75613a1` |
| [Source ZIP 2.2.1](../downloads/lamina-ct-2.2.1.zip) | `c56d27d871943e8c0f4e598299564a997642820cee763aaaf90f335c3ade35f6` |
| [Source ZIP 2.2.0](../downloads/lamina-ct-2.2.0.zip) | `7f78650c4cfccc1ea192d487dc88a07b19dd4e6b7aa1becbcb8d046d223ff32c` |
| [Browser ZIP](../examples/gap_1158.zip) | `7a1e15d2217ca5f6475cc77a0e902e08bd084f931678459f085dc9504d60f9d4` |
| Reviewed XYZ, C order, little-endian float32 | `670ce4865c0cbfe46c5b1c375ec4e8e827c8f494494206f1b705464be4c6f660` |

[Data and derivative geometry credits](../ATTRIBUTION.md) · [MIT software](../LICENSE)
