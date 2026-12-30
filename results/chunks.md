# When the CT cache is incomplete

On a dense Zarr v2 scan, add `--require-chunks` to [repair](../START.md#work-on-your-own-scroll), [extend or span](../EXTEND.md). Restore missing blocks from the same scan and level, then rerun. The check only covers blocks requested during the fit. It cannot detect a wrong registration, a stored black block or incorrect bytes under a valid key.

A sparse array may intentionally omit chunks. By default Lamina warns once on the first affected read and continues with the array's fill value. Without a defined fill value it stops. Even in strict mode, a stored all-zero chunk is valid. A requested box can include points outside the final trace.

## One extension, six simulated cache failures

We replayed [PHerc0139 w059 site 2](edges.md#follow-the-turn-on-winding-059) with a trusted strip 64 cells wide. We verified the 132 CT blocks, then omitted keys from temporary views. Each run started with the same blank 80 × 80 target. These are perturbations of one previously examined location. We observed the failure locally and have no field incidence estimate.

**2.2.0 wrote all six incomplete runs silently.** With only metadata it still reported `6400 traced, 0 pinned`. Four runs crossed the 10% failure threshold. Version 2.2.1 warned on all six and produced byte-identical XYZ files in default mode. Strict mode stopped all six before writing a mesh, including two that would have passed. This check prevented four bad exports in this replay and recovered zero surfaces by itself.

| Omitted keys | Coverage | Large or missing | P90 (voxels) | Default (s) | Strict (s) |
|---|---:|---:|---:|---:|---:|
| None | 98.61% | 6.72% | 5.321 | 12.57 | 14.58, wrote |
| First read center, 1 key | 98.78% | 6.67% | 5.258 | 11.35 | 0.32, stopped |
| Z chunk 49, 33 keys | 98.98% | 8.05% | 5.553 | 10.47 | 0.11, stopped |
| Z chunk 50, 33 keys | 93.30% | 16.95% | 6.590 | 9.92 | 0.18, stopped |
| Z chunk 51, 33 keys | 95.44% | 10.66% | 4.916 | 9.82 | 0.08, stopped |
| Z chunk 52, 33 keys | 94.09% | 13.27% | 5.741 | 9.46 | 0.07, stopped |
| All 132 | 59.14% | 61.45% | 12.619 | 8.72 | 0.22, stopped |

Coverage counts reference normal matches. A missing match or an error of at least half the winding spacing counts against all 6,400 queries. P90 uses matched distances only. Geometry columns describe the default outputs. Strict runs that stopped have no predictions or scores. Times are single wall-clock runs of the 2.2.1 command including local I/O, excluding cache setup and scoring. The [published solver comparisons](edges.md) apply only to complete inputs.

## Reproduce from a checkout

```sh
python -m benchmark.edge_chunks --fetch --cache work/ct --out work/check
```

Omit `--fetch` with a populated cache. The [replay](../benchmark/edge_chunks.py) writes the default surfaces, the complete strict surface and `scores.json` in a new directory. It checks each diagnostic and compares the complete prediction to the archived output. Example from the installed CLI when one block was absent in the first 24-block read:

```text
Warning: Missing CT chunks in this read: 1/24 (first key 50/18/21). Check the cache or confirm intentional sparse storage. Continuing with Zarr fill values. Use --require-chunks for a dense scan.
```

We installed the [2.2.1 ZIP](../downloads/lamina-ct-2.2.1.zip) outside the checkout and reran the complete extension. We also ran strict repair on the [real PHerc0814 gap of 1,158 vertices](../TRIAL.md) with a complete compressed crop. The three coordinate files and offline review page there matched the prior version byte for byte. With only crop metadata, strict repair reported 27/27 missing blocks on its first read and wrote neither the mesh nor the review page. There is no reference surface inside that gap.

The native VC3D converter read both complete-input proposals with exact float32 coordinates and the expected triangles. The w059 crop contained 11,520 vertices and 22,594 triangles. The full PHerc0814 proposal contained 581,028 vertices and 1,144,470 triangles before [partial review](roundtrip.md).

Archive SHA-256 `c56d27d871943e8c0f4e598299564a997642820cee763aaaf90f335c3ade35f6`. [Data credits and terms](../ATTRIBUTION.md).
