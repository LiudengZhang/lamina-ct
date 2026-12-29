# Reusing a local CT window

The first phase pass uses long profiles. Later passes typically revisit a smaller part of the same array. [The reader](../lamina/window.py) caches one requested ZYX box of at most 128 MiB during a single command. A request outside that box replaces it. Larger requests bypass the cache. No cache survives the process. Use a read-only scan that stays unchanged for the duration of the repair.

We ran the same review-only command four times in each mode per gap, alternating the order within each pair. Both cases requested 12 Zarr slices per run without caching and one with caching. Each cached run served 11 slices from memory. **The HTML was byte-identical within each case.**

| Gap | Array data returned without reuse | With reuse | Median seconds without reuse | With reuse |
|---|---:|---:|---:|---:|
| 893 vertices | 379,721,948 bytes | 44,027,604 bytes | 9.19 | 4.98 |
| 1,158 vertices | 227,192,199 bytes | 27,582,560 bytes | 4.39 | 2.88 |

[All 16 runs including HTML hashes](read_cost.csv) · [Benchmark code](../benchmark/read_cost.py)

The byte counts measure the uncompressed arrays requested from Zarr. Disk I/O, network traffic and the number of physical chunks depend on the store. Elapsed time includes input loading, tracing, packaging and writing the editor. This was a shared CPU environment with concurrent work and a warm filesystem. The timing differences are illustrative. The test does not measure annotation time.

Rebuild the [two native examples](../TRIAL.md#locate-and-reproduce). Run from the repository root with one numerical thread. The benchmark sets the cache capacity to zero for the control and restores the normal reader for each cached run.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m benchmark.read_cost work/natural --repeat 4 --out work/timing.csv
```
