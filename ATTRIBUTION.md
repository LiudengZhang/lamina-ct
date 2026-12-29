# Credits and licenses

## Lamina

The original Lamina source code is released under the [MIT License](LICENSE). The benchmark includes two functions from RectoLocalScrollSolvers with their original MIT notice. The scans, traces and materials derived from them have separate terms below.

## Vesuvius Challenge data

Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone and colleagues. *Vesuvius Challenge – CT Scans of Herculaneum Papyri*. Vesuvius Challenge, 2026. See the [full dataset citation](https://scrollprize.org/data#how-to-cite), [open data repository](https://github.com/ScrollPrize/open-data) and [AWS registry](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/).

The CT volumes, registered surfaces and M7 predictions used here come from Vesuvius Challenge open data under [Creative Commons Attribution–NonCommercial 4.0 International](https://creativecommons.org/licenses/by-nc/4.0/) (CC BY-NC 4.0). We release the derived surface data, benchmark masks, CT images and surface renders under CC BY-NC 4.0 as well. Please retain the source attribution and license link, indicate any further changes and observe the noncommercial restriction when sharing these materials.

The scripts download selected inputs on demand. The table links to scan metadata at the array level used for scoring and to the corresponding geometry sources.

| Scroll | CT volume and level | Surface source |
|---|---|---|
| PHerc0139 | [20250728140407, L0](https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/volumes/20250728140407-9.362um-1.2m-113keV-masked.zarr/0/.zarray) | [w056 and w059 examples](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9/examples) |
| PHerc0211 | [20250821151803, L0](https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0211/volumes/20250821151803-9.362um-1.2m-113keV-masked.zarr/0/.zarray) | [Five cases from the PHerc0211 sheet](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9/benchmark/finetune_pherc0211) |
| PHerc0841 | [20260319124803, L2](https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0841/volumes/20260319124803-2.403um-0.2m-77keV-masked.zarr/2/.zarray) | [w00 registered tifxyz](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0841/segments/20260220213127-w00/mesh/20260220213127-on-20260319124803-2.403um.tifxyz/meta.json) |
| PHerc1667 | [20251217075048, L2](https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc1667/volumes/20251217075048-2.399um-0.2m-78keV-masked.zarr/2/.zarray) | [w030 registered tifxyz](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc1667/segments/20251220020000-w030_2025122002_flatboi/mesh/20251220020000-on-20251217075048-2.399um.tifxyz/meta.json) |

The Vesuvius Challenge surface segmentation team produced the M7 prediction arrays for [PHerc0139](https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr/0/.zarray) and [PHerc0211](https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0211/representations/predictions/surfaces/20250821151803-surface-20260413222639-surface-m7-L0-th0.2.zarr/0/.zarray). The comparison uses them in the M7 and hybrid Papyrus Fill runs. Lamina uses CT and approved mesh vertices.

**Changes to the source material.** We cropped scan volumes, sampled existing traces, hid selected vertices and generated new proposals for the missing coordinates. For PHerc0841 and PHerc1667 we transformed level-0 XYZ coordinates into the level-2 voxel frame. The figures sample CT along surfaces, adjust grayscale contrast, overlay section traces and display geometric errors. The [reproduction guide](benchmark/README.md) describes the masks, transforms, scores and figure generation. The results are local reconstructions for evaluation.

## Upstream methods and benchmark code

- **RectoLocalScrollSolvers, SurfNet and the recto local solver** by Mihajlo Nestorović (nestorvfx). We use [revision 54435f43](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9). The [upstream MIT license](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/LICENSE) covers the software. Its [data notice](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/benchmark/finetune_pherc0211/LICENSE.md) covers the PHerc0211 sheet and cases. The PHerc0139 example geometry also derives from Vesuvius Challenge open data.
- **Reused functions.** [build_holdouts.py](benchmark/build_holdouts.py) retains the complete MIT notice, copyright © 2026 nestorvfx, for `place_blocks` from [surfnet/eval/cases.py](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/surfnet/eval/cases.py) and `thin_plate_fill` from [surfnet/infer/surface.py](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/surfnet/infer/surface.py). Preserve that notice with copies or substantial portions of these routines.
- **Scoring and published baselines.** [harness.py](benchmark/harness.py) independently implements the forward score described in [the upstream evaluation code](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9/surfnet/eval). [reference_scores.json](benchmark/reference_scores.json) extracts published measurements and links each one to its source row. The [upstream supplement](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/SUPPLEMENTARY.md) defines the method abbreviations.
- **Papyrus Fill** by the Papyrus Fill contributors, copyright © 2026. [Revision 4c1baa3a](https://github.com/bullardji/papyrus-fill/tree/4c1baa3a8063ba91cecbcdbe501c4a8a2be9ed86) supplies the version 0.5.0 comparison solver under its [MIT license](https://github.com/bullardji/papyrus-fill/blob/4c1baa3a8063ba91cecbcdbe501c4a8a2be9ed86/LICENSE). [run_pf.py](benchmark/run_pf.py) imports this separately installed package and provides a local cache for public Zarr chunks.
- **Volume Cartographer (VC3D)** in [ScrollPrize/villa](https://github.com/ScrollPrize/villa) defines the community tifxyz mesh format and provides GrowPatch. GrowPatch figures in the published comparisons through the upstream benchmark.

The release does not distribute full CT volumes, M7 arrays or trained model weights. Lamina has no learned checkpoint.

## Interactive editor and additional trials

- [PHerc1447 w062](benchmark/NEW_A.md) uses segment 20260928183145-w062 with native CT 20250521151220. [PHerc0814](benchmark/NEW_B.md) uses a registered trace on volume 20260309142202 at CT level two. The source links, sampling procedures and coordinate transforms appear in each protocol.
- [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k) by Qualzz20 supplies the additional patch geometry and metadata. Its dataset card specifies MIT for the collection. The underlying Vesuvius Challenge scans retain their own license. We subsampled vertices, extracted windows and used the corresponding public Zarr arrays. The [ATLAS builder](benchmark/atlas_panel.py) checks the source shard digests. The [replay table](results/replay.csv) identifies the selected patches.
- The worked example includes a cropped, contrast-scaled CT stack, a predicted mesh and simulated shifts from the published PHerc0814 trace. These data, the exported geometry and rendered figures retain [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The original editor software is MIT. No personal annotations or model weights are included.

- The [paired repair data](examples/paired.zip) contain 22 cropped and masked reference surfaces, normals and two sets of predictions in tifxyz format. These derivatives retain CC BY-NC 4.0. The archive includes credits, source paths and the ATLAS collection license. [Region manifest](benchmark/region_manifest.json)

The [57-case archive](examples/review57.npz) contains cropped XYZ proposals and withheld target coordinates from the two scans and ATLAS collection credited above. It includes a chart manifest, source paths, transformation notes, data credits and the ATLAS MIT notice. Derived geometry retains CC BY-NC 4.0. The [simulated reviews](benchmark/REVIEW.md) also use the 22 paired and eight irregular cases described here. No human annotations were collected for these simulations.

## PHerc0814 field examples

G. Angelotti et al., *Vesuvius Challenge – CT Scans of Herculaneum Papyri*, 2026. [Dataset and citation](https://scrollprize.org/data#how-to-cite) · [Auto-grown mesh metadata](https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0814/segments/20250929040153-auto_grown_20250929040153260/mesh/20250929040153-on-20260309142202-2.399um.tifxyz/meta.json) · [Registered level-two CT](https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0814/volumes/20260309142202-2.399um-0.2m-78keV-masked.zarr/2/.zarray)

The [two field examples](TRIAL.md) use segment 20250929040153-auto_grown_20250929040153260 on scan 20260309142202. The source has missing coordinates in both locations. We cropped the mesh, estimated new surfaces from local boundary coordinates and CT, sampled and adjusted the contrast of CT slices and displayed proposed traces. The [irregular test](results/irregular.md) transfers the smaller hole's outline to the [22 earlier regions](benchmark/NEW_REGIONS.md). The data, kit geometry, screenshots, adjusted samples and derived surfaces retain [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Lamina's original software is MIT. These examples do not represent official annotation decisions.

## Irregular repair examples on PHerc1447 and PHerc1667

The [eight-region bundle](examples/eight.npz) and [figures](results/eight.md) use the PHerc1447 w062 and PHerc1667 w030 charts credited above. We extracted disjoint small windows, transferred the PHerc0814 outline, withheld the inner geometry and computed alternative surface repairs. The [manifest](benchmark/eight.json) lists each mesh, scan and location. G. Angelotti et al., *Vesuvius Challenge – CT Scans of Herculaneum Papyri*, 2026. [Data and citation](https://scrollprize.org/data#how-to-cite). The bundle contains geometry and derived predictions under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). It includes outputs from Papyrus Fill 0.5.0 and the credited thin-plate routine. No model weights or raw CT volumes are included.
