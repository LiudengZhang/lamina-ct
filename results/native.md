# Checking Lamina meshes with Volume Cartographer

We passed **14 meshes** (five bundled meshes and nine offline Chromium exports) to the official Linux [VC3D release](https://github.com/ScrollPrize/villa/releases/tag/vc3d-archive-latest-501806473), using its native `vc_tifxyz2obj` utility. The [utility loads tifxyz through QuadSurface](https://github.com/ScrollPrize/villa/blob/583a11aa0c5ccdb2b9bc2a772b2a6bb52c100519/volume-cartographer/apps/src/vc_tifxyz2obj.cpp#L443-L455). This checks the native loader and meshing path. It does not establish registration in a live annotation project or correct sheet selection.

| PHerc0814 patch | Exported vertices | Triangles |
|---|---:|---:|
| Input with 893 missing vertices | 3,040 | 5,696 |
| 893 automatic and edited, each | 3,933 | 7,616 |
| Input with 1,158 missing vertices | 3,234 | 6,056 |
| 1,158 automatic and edited, each | 4,392 | 8,520 |
| Worked example base and edited, each | 4,900 | 9,522 |
| 893 with 46 left open, standard and opposing marks, each | 3,887 | 7,488 |
| 1,158 with 292 left open, standard and opposing marks, each | 4,100 | 7,820 |
| Rejected 893 and 1,158 | Same counts as both inputs | Same counts as both inputs |

Every exported XYZ triple matched the corresponding input value exactly after reading the OBJ decimal coordinates as float32. We mapped each UV pair back to a mesh row and column using the source scale. Every full quad contributed two triangles, with [the diagonal from lower left to upper right](https://github.com/ScrollPrize/villa/blob/583a11aa0c5ccdb2b9bc2a772b2a6bb52c100519/volume-cartographer/core/include/vc/core/util/SurfaceMeshing.hpp#L25-L28). No triangle crossed an incomplete quad. Only vertices supporting full quads appear in the OBJ. Holes remain open because this run disables inpainting and decimation.

[Complete 14-mesh log](native_complete.log) · [Offline test](../benchmark/native_complete.py) · [Partial repair walkthrough](../PARTIAL.md)

The [original 12-mesh run](native.log) used the worked edit and omitted the two opposing-mark exports. The [13-mesh run](review_native.log) included both opposing-mark exports but omitted the worked edit. The complete run combines these cases using fresh downloads from all three bundled editors. These counts overlap.

The editor now cuts complete quads along the same diagonal as this converter. The earlier editor could display a segment from an incomplete quad, and its diagonal differed on nonplanar cells. The original scoring protocol is unchanged to preserve comparisons. Updated output metadata also drops stale surface areas and recomputes the bounding box. The solver still uses stricter checks for trusted vertices than the native viewer.

We also loaded [72 exported crops](native_eight.log) from the [eight-region replay](eight.md#quick-replay-without-ct). All 72 had exact float32 XYZ and expected connectivity. These are nine exports from each of eight inputs. They include the reference surface, the mesh with the simulated gap and the seven estimates.

```sh
python -m benchmark.replay_eight --out work/eight-patches
python benchmark/native_readback.py --tool /path/to/vc_tifxyz2obj --surface work/eight-patches/pherc*/*.tifxyz
```

## Reproduce

Use the Linux x86-64 AppImage from revision `583a11aa0c5ccdb2b9bc2a772b2a6bb52c100519` (SHA-256 `3931aa61634d60b652495595c47e84347f16240c513edbec008c04b698b37123`) or an equivalent installed converter. For the AppImage use the [upstream naming convention](https://github.com/ScrollPrize/villa/blob/583a11aa0c5ccdb2b9bc2a772b2a6bb52c100519/.github/workflows/vc3d-linux.yml#L160-L165) to expose the utility.

From the repository root, install the [runtime dependencies](../requirements.txt), Playwright and Chromium. The complete test uses the three archives in `examples/`. After setup it requires no network or external CT files.

```sh
python -m pip install -r requirements.txt playwright
python -m playwright install chromium
python -m benchmark.native_complete --tool /path/to/vc_tifxyz2obj
```

To use an installed Chromium, skip the browser installation and add `--chrome /path/to/chromium`. Add `--out work/native` to keep the three HTML files and nine downloads in a new directory. The test runs the bundled editor scripts locally. Use a trusted checkout.

- The worked example exports its five simulated shifts.
- Both field examples export a half-voxel edit at site 1, a partial repair, a full rejection and a partial repair with opposing shifts of −4 and +5 voxels.
- For the smaller gap the brush keeps the half-voxel edit at site 2 and excludes 46 vertices. The larger gap uses the weak-area shortcut, leaving 292 open. Both tests check that the same vertices stay open after switching to opposing marks.

For the five bundled meshes alone or a separate small patch, run the following without Playwright.

```sh
python benchmark/native_readback.py --tool /path/to/vc_tifxyz2obj
python benchmark/native_readback.py --tool /path/to/vc_tifxyz2obj --surface my_patch.tifxyz
```

To recheck the saved archives without reopening a browser, use `python benchmark/native_readback.py --tool /path/to/vc_tifxyz2obj --edits work/native/*.zip` after the complete run with `--out work/native`. The separate [full-sheet merge test](../PARTIAL.md#reproduce-the-browser-test) produces six ZIPs and requires the original registered sheet.

A [separate test](../PARTIAL.md#test-a-cut-with-independent-edits) checks eight more edits on repairs split by an open strip. The [second readback log](native_isolation.log) includes the same five original kit meshes.

The test uses temporary OBJ files, so use local patches instead of whole-scroll grids.

The script allows 0.00000051 voxel absolute error for the OBJ writer's six decimal places and reports exact float32 agreement separately. Distinct working directories help keep simultaneous exports separate. The exported `proposal.tifxyz` folder is a local patch. Do not replace a full project with it.
