# PHerc0814 · blind scroll B

These 15 enclosed gaps use one native trace from PHerc0814. This scroll was absent from the Lamina development set and the earlier 24-hole and nine-repair panels. All sites were fixed before CT scoring. They share the same sheet and are **15 sites on one scroll**, with possible overlap between padded CT boxes.

## Rebuild

From the repository root with the [benchmark dependencies](README.md) and Papyrus Fill 0.5.0 installed, allow about 2 GiB of storage and run

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python benchmark/new_b.py freshB --fetch-ct
python benchmark/run_pf.py --case-folder freshB/cases2 --cache freshB/cache --out freshB/baseline --modes ct
```

The builder downloads and checks the mesh, reconstructs the masked tasks and materializes CT chunks in the cache. Omit `--fetch-ct` to build just the masks and geometry. Each of the 15 directories `freshB/cases2/pherc0814_46527__hole40_00` through `_14` contains `arrays.npz` and `case.json`. The second command writes unfiltered Papyrus Fill CT proposals and diagnostic flags to `freshB/baseline/ct/`. Its own CT requests share the same cache.

## Source and geometry

- **Mesh.** [Segment 20260226000000-46527_2um_try2](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0814/segments/20260226000000-46527_2um_try2/mesh/20260226000000-on-20260309142202-2.399um.tifxyz/meta.json), registered to volume `20260309142202`. The selected chart has 426 × 691 nodes, including 175,568 with positive XYZ. It was selected for its native sampling density. The measured median spacing along the two chart axes was 19.97 and 19.99 level-zero voxels, computed on positive adjacent XYZ pairs. No mesh resampling or interpolation is required. The [builder](new_b.py) verifies SHA-256 for `meta.json` and each coordinate TIFF.
- **Scan.** [PHerc0814 masked CT at level 2](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0814/volumes/20260309142202-2.399um-0.2m-78keV-masked.zarr/2/.zarray), 9.596 µm per voxel. Convert each coordinate from 2.399 µm level-zero voxels into level-two voxels using `(XYZ − 1.5) / 4`. A spot check on level-zero chunk `74/117/121` found a mean absolute intensity difference of 0.263 on the 0–255 scale between 4 × 4 × 4 block means and their level-two samples in chunk `18/29/30`.
- **Placement.** We requested 16 nonoverlapping 70 × 70 windows from the existing `place_blocks` routine, using NumPy's default generator with seed `202612290814`. A window must be fully valid after two iterations of binary erosion and cannot intersect earlier accepted windows. After 100,000 candidate draws, 15 were accepted. The builder checks all 15 origins in order and uses every accepted window. It does not select sites by CT intensity, apparent ease or solver output.
- **Masks.** The central 40 × 40 nodes are hidden. The other 3,300 form a 15-cell collar. The nominal mesh pitch is 20 full-resolution voxels, about 47.98 µm per cell, or five level-two voxels. Each hidden square spans approximately 1.92 mm per side. The 24,000 hidden nodes cover a nominal 55.25 mm² in the flat chart. The closest hidden nodes of any two windows are 152.5 level-two voxels apart, about 1.46 mm in the scan. The nominal 122.2 µm spacing in the score is a fixed benchmark convention.
- **Data isolation.** Only approved XYZ at `P[K]`, requested mask `S` and CT enter an unassisted repair. `E` is a thin plate computed after removing all hidden positions. Its bounds plus 56 voxels on each side determine the CT crop. `new_b.load_crop(path, cache)` returns a ZYX uint8 volume and the XYZ coordinates of its first voxel at level 2. Full reference `P` and unit normals `N` are for evaluation. For guided experiments, reveal only the prespecified requested coordinates and report their number separately.

Public scans and traces from Giorgio Angelotti et al., *Vesuvius Challenge – CT Scans of Herculaneum Papyri* (2026), [Vesuvius Challenge open data](https://github.com/ScrollPrize/open-data). Cropped, transformed and masked geometry and CT retain [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Reused geometry routines and their license appear in [build_holdouts.py](build_holdouts.py).
