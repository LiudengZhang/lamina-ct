# Nine repairs on one continuous PHerc1667 surface

This pilot checks how a series of local repairs looks across a larger field. It uses one 180 × 180 patch on PHerc1667 w030. We hid nine squares of 40 × 40 nodes and reconstructed each separately. Adjacent squares share a 15-node band of known surface. Their results are correlated, so we keep this pilot separate from the [24-hole comparison](HOLES.md) and the original 17 cases.

## What changed

Of 32,400 nodes, the solvers replaced 14,400 and preserved the other 18,000 exactly. At the nominal chart pitch of 47.98 µm the full field is about 8.64 mm square, with 33.15 mm² of hidden surface across the nine squares. These estimates use the flat chart grid. They do not measure the area of the folded 3D surface. Each gap spans about 1.92 mm per side.

| Tile in reading order | Lamina | Papyrus Fill CT | Difference |
|---|---:|---:|---:|
| 00 | 98.14 | 87.22 | +10.92 |
| 01 | 87.24 | 85.54 | +1.70 |
| 02 | 96.47 | 92.82 | +3.65 |
| 03 | 88.93 | 90.20 | −1.27 |
| 04 | 86.22 | 83.05 | +3.17 |
| 05 | 90.32 | 92.13 | −1.81 |
| 06 | 94.23 | 90.82 | +3.41 |
| 07 | 96.00 | 80.32 | +15.68 |
| 08 | 97.82 | 91.75 | +6.07 |
| **Mean** | **92.82** | **88.21** | **+4.61** |

Lamina scored higher on seven tiles and lower on two. The median difference was +3.41 points. Neither method exceeded the 10% failure threshold on any tile. Every known and hidden reference position had nonzero trilinearly sampled CT intensity. Papyrus Fill issued no export warnings.

The [full scores](../results/quilt.csv) use fractions. The table multiplies each score by 100. The [scorer](harness.py) measures forward distance to proposed triangles from hidden reference positions, with full credit through two voxels of normal error and zero credit at half the nominal 122.2 µm spacing. Uncovered nodes receive zero credit. A tile fails the diagnostic threshold when over 10% of its target nodes are uncovered or reach that cutoff. Agreement with an existing trace cannot establish readable ink or performance on one large open gap.

## Rebuild

Use Python 3.11 or newer and curl 7.76 or newer. From the project root, run the commands below. Allow about 0.7 GiB for the local cache. The script checks the source mesh and [frozen Lamina solver](../results/frozen.sha256) before running both methods.

```sh
python -m pip install -r requirements-benchmark.txt
python -m pip install "git+https://github.com/bullardji/papyrus-fill.git@4c1baa3a8063ba91cecbcdbe501c4a8a2be9ed86"
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python benchmark/quilt.py quilt quilt/quilt.csv
```

Use `--force` to replace the generated CSV. To reuse an existing CT cache, link `quilt/cache` to `validation/cache` before running. Keep the directories for cases and outputs separate.

The script starts with the published grid of 1,890 rows and 1,586 columns. It excludes the five earlier 144 × 144 selection windows and the twelve 70 × 70 follow-up windows in [hole_sites.json](hole_sites.json). Among fully valid remaining 180 × 180 windows it picks the centre nearest to the source grid centre, breaking ties in row-major order. The resulting top-left corner is row 855, column 720, using zero-based indices. Selection uses no CT intensity or model score.

Within this patch the top-left corners of the nine 70 × 70 windows use row and column offsets 0, 55 and 110. Each solver sees only the known collar positions, the target mask and CT. The script assembles one surface per method by copying each predicted square into the same grid. It checks that each collar is free of hidden nodes, all targets were filled and all other coordinates match the source.

- `quilt/cases2/` contains the individual masks, reference arrays and metadata. `quilt/outputs/` and `quilt/baseline/ct/` hold the individual predictions.
- `quilt/input.npz` contains reference XYZ coordinates `P`, known mask `K`, target mask `S`, patch origin `origin_rc` and CT voxel size `pitch_um`. Use only `P[K]` as known coordinates.
- `quilt/combined.npz` adds the assembled `Lamina` and `PF_ct` arrays. All coordinates use level-2 XYZ voxels at 9.596 µm. The [coordinate notes](HOLDOUTS.md) explain the transform.

The source scans and traces come from [Vesuvius Challenge open data](https://github.com/ScrollPrize/open-data). Derived geometry and images retain [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

## Inspect the surfaces in VC3D

Run the following after the two solvers finish. The export path must be new.

```sh
python benchmark/fig_quilt.py quilt results/quilt.jpg --export quilt/meshes_l0
```

Open `Lamina.tifxyz`, `PF_ct.tifxyz` and `P.tifxyz` as separate surfaces against PHerc1667, volume 20251217075048 at level 0. P is the published reference crop. The exported coordinates are `4 × L2 + 1.5`. For the central XY section in the figure, L2 z = 5026 corresponds to L0 z ≈ 20106. The figure samples each surface at five subdivisions per mesh interval and averages CT at offsets −1, 0 and +1 voxel along each local normal. All three renders use the same grayscale range.
