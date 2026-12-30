# Lamina CT

**Follow a papyrus sheet through a gap. Leave it open where the trace is uncertain.**

Lamina uses local CT and the part of a surface you trust to propose a repair on CPU. Inspect the fibers and CT sections together, adjust a depth or exclude a possible tear, then save a new tifxyz mesh. The original stays untouched. No GPU or trained model is required.

[**Try a real gap offline · 4.9 MiB**](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip) · [Install the CPU tools](#use-your-own-mesh) · [December results](DECEMBER.md)

[![Two original PHerc0814 gaps. Each row shows the input, a boundary-only fill, the CT fit and both traces on the same XY slice.](results/natural.jpg)](TRIAL.md)

**Look at the top right.** The green trace crosses a dark interval. The published mesh has no answer inside this gap. Would you join the two sides?

## Try the repair in a browser

1. Extract the [example ZIP](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/examples/gap_1158.zip) and open `gap_1158.html` locally. In **XY slices**, toggle **Proposal** and follow the sheet through adjacent slices.
2. Select **Inspect on surface** → **Leave weak area open**. You should see 292 points left open and 866 still proposed. Inspect both sections before deciding what to keep.
3. Choose **Download partial tifxyz**. Keep the ZIP with the HTML. The download contains an inspection crop and the edit record. [Replay it on the full public mesh](START.md#put-your-decision-on-a-full-copy) or [see how to reject the whole repair](PARTIAL.md).

The editor works offline. These are real gaps in an auto-grown mesh. Neither has a verified tear boundary. To practice with a known answer, [try a deliberately hidden patch on PHerc0139](results/transfer.md#try-either-failure-offline).

## Use your own mesh

Download the [small source package · 101 KiB](https://raw.githubusercontent.com/LiudengZhang/lamina-ct/main/downloads/lamina-ct-2.2.1.zip). In a Python 3.11+ virtual environment, run

```sh
python -m pip install ./lamina-ct-2.2.1.zip
lamina-repair --sheet original.tifxyz --list
```

With a full checkout use `python -m pip install .` instead. The CLI reads registered Zarr v2 arrays, including OME-Zarr levels. Check voxel scale and crop origin before fitting. On dense scans, add [`--require-chunks`](results/chunks.md) to stop before export if local CT blocks are missing.

| Starting geometry | Workflow |
|---|---|
| A hole with an intact rim | [Review first and merge into a copy](START.md#work-on-your-own-scroll) |
| A trace that may have jumped layers | [Retrace a selected square](REPAIR.md#retrace-a-suspect-square) |
| One open edge | [Continue from an approved strip](EXTEND.md) |
| Two strips or scattered patches | [Fit a larger span](EXTEND.md#span-a-large-square) |
| Custom masks or fixed XYZ points | [Supply explicit inputs](STUDIES.md#use-your-own-mesh) |

Browser editing is for small repairs up to 80 × 80 with a complete 15-cell rim. Check large repairs and extensions in a CT viewer. [Preserve a registered ink channel](CHANNELS.md) separately when needed.

## Can it follow a bend?

[![The same PHerc0139 surface and XY slice with one strip, a thin plate, Lamina and the hidden reference.](results/edges.jpg)](results/edges.md)

The orange line cuts across windings. The green line follows the bend. This was Lamina’s worst result among [13 small one-sided extensions](results/edges.md) on PHerc0139. Large errors or misses affected 6.72% here, compared with 20.72% in the published GrowPatch → SurfNet result. The orange line shows our thin-plate control. Competitor meshes were unavailable for this figure.

All 13 extensions passed the benchmark’s 10% threshold. They share eight centers, five seen in earlier hole tests. On the remaining three centers GrowPatch scored higher on average. [See the largest loss](results/edges.md#when-another-method-works-better) and [compare all five input layouts](DECEMBER.md#what-the-comparison-shows).

## Try it on PHerc0139

From the full checkout after installation, run `python -m benchmark.edge_score` to rescore saved fits offline. To run the CPU tracer on the pictured case, use `python -m benchmark.edge_demo --fetch --out work/w059` with curl and a fresh output directory. [Reproduction instructions](results/edges.md#replay-or-rebuild)

[Method](STUDIES.md#what-changed-in-the-solver) · [Benchmarks](benchmark/README.md) · [VC3D readback](results/native.md) · [MIT code](LICENSE) · [Data credits and CC BY-NC 4.0](ATTRIBUTION.md)
