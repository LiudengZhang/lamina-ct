# Follow-up on 22 previously unused regions

These 22 regions come from **14 previously sampled scans**. They test generalization to new locations within familiar scans. A new location can have similar papyrus structure and overlapping CT context. Keep these measurements separate from the earlier 57 cases.

## Replay from the supplied proposals

Install `requirements.txt` and run `python -m benchmark.replay_pairs` from the repository root. The [replay](replay_pairs.py) recomputes the blend from each pair of fixed input meshes, verifies the rim and scores the four methods in the [December table](../DECEMBER.md). It reads [paired.zip](../examples/paired.zip) directly. With `--out repairs` it writes the 22 level-zero tifxyz surfaces to a new folder. All predictions finish before the scoring code opens any reference array. The exact XYZ hashes describe the original build. The replay also checks scores to 0.01 points to allow for numerical differences.

To rebuild the pack after completing the CT workflow below, run `python -m benchmark.pair_pack ../prospective --out rebuilt.zip`. The builder checks the recorded output hashes and expects the original floating-point results. Compression libraries can change binary ZIP bytes. The replay checks the digest of the distributed archive.

## Selection before scoring

We fixed the [window manifest](region_manifest.json) before running the comparison on these targets. Its SHA-256 is `838188a43872e16836cbecf792871440b40fe62965432a38857b0cb65e4374ab`. The [builder](new_regions.py) verifies the manifest, including a digest of every 70 × 70 XYZ array stored as little-endian float32 in row-major order. It reads geometry to determine eligibility. No CT intensities, solver outputs, simulated responses or previous scores enter selection.

| Source | New regions | Nominal hole width | Relation to earlier windows |
| --- | ---: | ---: | --- |
| [PHerc1447 w062](NEW_A.md) | 5 | 1.38 mm | Full 70 × 70 windows disjoint in chart space |
| [PHerc0814](NEW_B.md) | 5 | 1.92 mm | Only approved rims overlap in chart space |
| [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k) | 12 | 1.38–1.50 mm | One new patch on each of 12 scan identifiers with disjoint XYZ boxes |

The 10 native chart windows use seed `2026122901`, separately initialized on each chart. Erode the finite positive XYZ mask by two steps with four-neighbor connectivity. Exclude earlier windows, then choose a uniformly random valid top-left origin from the remaining row-major list. Exclude all intersecting windows after each new draw. Keep the first five draws on each chart.

PHerc0814 had **no room for an additional fully disjoint 70 × 70 window**. On this chart only, exclude the central 54 × 54 nodes of each earlier window during placement. This allows at most eight rows or columns of overlap per old/new pair. There are 2,903 shared fixed vertices in total. No new target intersects any earlier window, and no earlier target intersects a new window. All five new windows are mutually disjoint. The full earlier windows are excluded on PHerc1447.

For ATLAS, repeat the [original rules](GUIDED.md) on the same two shards, skipping both earlier source patch IDs on each scan. Keep the first further eligible chart per scan whose entire sampled 70 × 70 XYZ bounding box is disjoint from both previous boxes on that scan. PHerc0268 lacked a qualifying third patch. The remaining 12 identifiers each contributed one new patch.

## Reproduction

From the project root, use the [benchmark environment](README.md#setup). The builder requires the original mesh files, both ATLAS shards and the original case geometry. Rebuild those only if absent. Earlier results and CT caches are unnecessary.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Skip these three commands if the earlier geometry is already available
python benchmark/new_a.py ../freshA
python benchmark/new_b.py ../freshB
python benchmark/atlas_panel.py ../atlas
# Build the new cases and cache the raw CT crops
python benchmark/new_regions.py ../prospective --parent .. --fetch-ct
python benchmark/run_pf.py --case-folder ../prospective/cases2 \
  --cache ../prospective/cache --out ../prospective/baseline --modes ct
```

Use a new work directory with roughly 3 GiB available for the additional CT and outputs. The Papyrus Fill sampler may request extra chunks. All cases mask the central 40 × 40 vertices and leave a complete 15-vertex collar. For an automated comparison use only `P[K]`, the known and solve masks, and CT as inputs. The thin plate `E` is derived entirely from the approved coordinates. Reserve `P[S]` and `N` for evaluation.

Sources and licensing follow the [data credits](../ATTRIBUTION.md). The CT scans and their derived data retain [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

## Run both automated comparisons

After the steps above, use the same checkout with Node.js 24 for the optional editor tests. The comparison and CLI replay need only Python and the benchmark packages. Output paths name tracked files. Use a clean working copy if preserving earlier output.

```sh
sha256sum -c results/auto.sha256
python benchmark/auto_compare.py ../prospective --workers 3 --out results/auto.csv
python benchmark/check_cli.py ../prospective --workers 3 --out results/auto_cli.csv
python benchmark/auto_fig.py ../prospective --scores results/auto.csv --out results/auto.jpg
python benchmark/auto_report.py
```

The [plan](AUTO_PROTOCOL.md) defines the primary and secondary comparisons. The script loads Papyrus Fill CT results, regenerates v1 and Adaptive from the rim and local CT, then applies a single registration step to Adaptive. Separately, it computes the arithmetic mean of the two inputs and a geometry-weighted blend. The inputs to the final step are float32 proposals. All 1,600 hidden vertices are evaluated, including the positions used in earlier simulated reviews of other regions.

The [round-trip check](../results/auto_cli.csv) builds local Zarr crops and writes input tifxyz files with invalid XYZ inside each hole. It invokes the same command handlers as the installed entry points and rereads the written TIFFs. All 66 comparisons (22 × Adaptive, Polish and Blend) preserved approved vertices and matched reference program outputs exactly after the selected-level conversion. This checks coordinate I/O, independently of any claim about the physical sheet.

The report also reads the [development table](../results/auto_dev.csv). To regenerate it from the [earlier guided experiments](GUIDED.md), run

```sh
python benchmark/auto_compare.py ../validation ../quilt ../freshA ../freshB ../atlas \
  --reuse-development --out results/auto_dev.csv --workers 2
python benchmark/auto_report.py
```

An extra CT-profile comparison and fixed averages of earlier correction variants were explored during development. Their small or inconsistent improvements over the geometric rule did not justify additional complexity. The [new-region table](../results/auto.md) reports the fixed methods and all their comparison rows.
