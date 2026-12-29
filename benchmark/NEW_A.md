# PHerc1447 · native dense winding 062

This study hides 16 squares on a scroll outside the original four-scroll study. Each case asks a solver to recover missing coordinates on an existing papyrus trace using a complete, fixed rim and local raw CT. These are spatial tests on one winding. They do not provide 16 independent scrolls or evidence of newly read text.

## Data and coordinates

Use the [dense reference mesh](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc1447/segments/20260928183145-w062/mesh/intermediate/tifxyz_flattened/meta.json) from segment 20260928183145-w062 and [native CT level 0](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc1447/volumes/20250521151220-8.640um-1.2m-116keV-masked.zarr/0/.zarray) from volume 20250521151220. The dense grid has 1,167 rows and 2,216 columns. Its own metadata identifies XYZ coordinates in native CT voxels, an isotropic pitch of 8.64 µm and a grid scale of 0.25. Use the dense flattened intermediate directly. The normalized grid at 0.05 has a different spacing.

The reference has nominally four voxels per grid step. The median edge length across the selected windows was 4.001 voxels. A 40 × 40 target spans approximately **1.38 mm** on each axis and 1.91 mm², counting one cell per vertex. This is a smaller physical target than the original 1.92 mm sites. The complete 70 × 70 window spans approximately 2.42 mm. Keep PHerc1447 results separate when interpreting the effect of physical hole size. The study uses native mesh samples and requires no interpolation or registration transform.

## Sampling and inputs

The [builder](new_a.py) checks SHA-256 digests of the mesh metadata and three TIFF channels. It erodes the finite positive vertex mask twice with a four-neighbour structuring element. For each of the 16 draws, NumPy's default generator with initial seed `202612291447` samples uniformly from the remaining row-major list of fully valid 70 × 70 windows. The next draw excludes any window overlapping a prior selection. Selection depends only on mesh validity. Physical CT crops can overlap.

Each case contains 3,300 fixed vertices in a 15-cell rim and 1,600 hidden vertices. `P[K]` is the approved geometry. `S` selects the hidden square, at zero-based rows and columns 15–54 inclusive. The reference `P[S]` and normals `N` are reserved for evaluation. The [simulated review](guided_test.py) fixes the requested locations before revealing a correction. Each correction uses one normal-line intersection with the reference surface, rounded to the nearest half voxel. This simulates what a reviewer could supply. It does not measure actual reviewer accuracy or time. `E` is the thin-plate estimate made with all hidden XYZ coordinates zeroed. The CT loader encloses `E[K | S]` with 56 voxels on each side and returns a ZYX array with a global XYZ origin. The scoring scale uses nominal layer spacing 122.2 µm, or 14.14 native voxels. This is a convention shared with the original masked tests.

## Rebuild and run the comparison solver

From the repository root, use the [benchmark environment](README.md), including Papyrus Fill 0.5.0 at [revision 4c1baa3a](https://github.com/bullardji/papyrus-fill/tree/4c1baa3a8063ba91cecbcdbe501c4a8a2be9ed86). Reserve about 2.1 GiB of disk space.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python benchmark/new_a.py freshA --fetch-ct
python benchmark/run_pf.py --case-folder freshA/cases2 --cache freshA/cache --out freshA/baseline --modes ct
```

The builder emits `freshA/sites_a.json` and checks its SHA-256 against `5288441d112dd6a1d13122f7bbc054f3b318fca0ff7feceaeac45e515b1e116b`. Each directory under `freshA/cases2/` contains `arrays.npz` and `case.json`. The second command writes proposed meshes and export flags into `freshA/baseline/ct/`. Papyrus Fill requests additional CT chunks from the same scan through its own sampler.

Giorgio Angelotti et al., [Vesuvius Challenge – CT Scans of Herculaneum Papyri](https://github.com/ScrollPrize/open-data), 2026. The scans, traces, cropped volumes and masked mesh derivatives retain [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). See [project credits](../ATTRIBUTION.md) for the reused thin-plate code and comparison methods.

## Input checks

A second reconstruction reproduced the masks, mesh arrays, metadata and case origins byte for byte. A direct Zarr reader independently matched all 16 uncompressed CT crops. At the archived mesh vertices, trilinear sampling of the CT returned zero at **0 of 52,800 rim vertices** and **0 of 25,600 hidden vertices**. This check is descriptive and uses the reference only after selection. It cannot guarantee the absence of artifacts between the sampled coordinates.

For a compact check of the original CT bytes, collect the 16 lower-case hexadecimal hashes printed by the builder in case order, separated by newlines and with a trailing newline. Their combined SHA-256 should be `46fee8f81345896843af425e575ed1c4d71b1b8c51317c16fef4253b07eb862d`. With a populated cache, an independent check from the repository root is

```sh
python benchmark/new_a.py freshA --fetch-ct | awk '/^pherc1447_w062__/ {print $2}' | sha256sum
```
