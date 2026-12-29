# Reproduce the interactive repair study

For a quick trial open the [example archive](../examples/PHerc0814.zip). To inspect the published tables, see [main study](../results/guided.md), [transfer to Papyrus Fill](../results/external.md), [single-mark errors](../results/wrong_layer.md), [timing](../results/edit_cost.md) and the [per-case replay record](../results/replay.csv).

## Inputs and setup

Use the [benchmark environment](README.md#setup), including Papyrus Fill 0.5.0 at the pinned commit, PyArrow and curl. Node.js 24 runs the JavaScript checks. The standalone page only needs a browser. Allow about 10 GiB for the 57 new cases, plus space for Python packages. Use new work directories. Commands below run from the checkout and place work directories beside it. Output commands that name `results/` regenerate those files.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
sha256sum -c results/guided_frozen.sha256
python -m pytest -q
python benchmark/new_a.py ../freshA --fetch-ct
python benchmark/new_b.py ../freshB --fetch-ct
python benchmark/atlas_panel.py ../atlas --ct
for group in freshA freshB atlas
do
  python benchmark/run_pf.py --case-folder "../$group/cases2" \
    --cache "../$group/cache" --out "../$group/baseline" --modes ct
  python benchmark/guided_test.py "../$group" "results/$group.csv" --workers 3
done
python benchmark/site_control.py ../freshA ../freshB --out results/control.csv
python benchmark/site_control.py ../atlas --out results/control_atlas.csv
python benchmark/guided_summary.py
python benchmark/guide_fig.py ../freshA ../freshB --out results/guide.jpg
python benchmark/practice.py ../freshB ../practice --site 12
```

The selection rules and geometry for [PHerc1447](NEW_A.md) and [PHerc0814](NEW_B.md) were set before scoring. Both use native chart samples. The thin plate determines each CT crop from the rim. The two scans differ in grid pitch and CT level. The guided report also reads the four archived development CSVs. See below for regenerating those.

**The ATLAS panel.** We chose shards 4 and 6 of [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k) for scroll diversity. [The script](atlas_panel.py) verifies both SHA-256 digests. It excludes PHerc0211, already used for development, takes PHerc0306B only from shard 6, and requires the source patch's `3DINK_PRIZE_ALLOWED` field. This surface repair evaluation does not train or enter a 3D ink model. The flag concerns patch geometry alone. It makes no guarantee about surrounding CT.

Each original chart is subsampled every second vertex along both axes, giving a nominal four-voxel step. Use the fully valid 70 × 70 window closest to the center. Keep the first two eligible patches in file order per identifier with disjoint 3D bounding boxes. This gives 26 cases on 13 identifiers with nominal gaps of 1.38–1.50 mm. The sample is sparse and deliberately covers multiple identifiers. It cannot represent the full distribution of ATLAS patches.

## Solver and simulation

The v1 solver and the optional adaptation use only known vertices, a target mask and CT. The [adaptive fit](../lamina/alternative.py) compares phase residuals and observed curvature along approved stencils. The bending weight is 0.42 times the weighted phase residual mean square divided by the curvature mean square floored at 1e−8, clipped to 6–64. This empirical rule was developed with the original 24 holes. Open edges use v1.

The [review planner](../lamina/guidance.py) solves for a scalar normal displacement on editable vertices, fixed to zero on approved vertices. The precision matrix is the squared bending operator plus 0.003 times the squared first-difference operator. Five sites are chosen greedily by predicted reduction in integrated variance, with more weight where the CT proposal departs from the minimum-bending patch. For any subset of accepted marks, solve the corresponding small covariance system. Applying its coefficients to the stored response columns interpolates the shifts. Directions remain fixed to the initial normals.

The [frozen code](../results/guided_frozen.sha256) specifies the fit, selection, simulated answers and benchmark. The simulation reads the withheld trace after fixing the proposal and the five sites. A query uses the nearest intersection with the published triangles within ±16 CT voxels along the normal, rounded to 0.5 voxel. A miss consumes a request. Shifts can come from a triangle touching additional reference vertices. The results measure geometric interpolation given such depth feedback. They do not establish what an annotator could see in that CT.

The scorer measures absolute normal error against published surface points. Full credit extends through two voxels and then falls linearly to zero at half the nominal 122.2 µm spacing. Missing coverage earns zero. Every method excludes all five queried positions, even for the one-mark and automated cases. The fixed-site control instead excludes the union of both plans. Equal case weighting gives more weight to the two heavily sampled scrolls. The ATLAS-only result and all per-identifier rows are included in the report. A score on this scale is neither an ink score nor a topology check.

## Replays and exploratory checks

```sh
python benchmark/verify_edits.py ../freshA ../freshB ../atlas --out results/replay.csv
python benchmark/external_guide.py ../freshA ../freshB ../atlas --out results/external.csv
python benchmark/wrong_layer.py ../freshA ../freshB ../atlas --out results/wrong_layer.csv
```

The first command checks the saved CT, selected sites, simulated depths and exported coordinates against the Python predictions using the embedded JavaScript. All 57 trial exports passed. At level zero 54 exported TIFF grids matched the transformed Guide5 coordinates exactly. Three differed by up to one float32 rounding step (at most 0.001954 voxel). The check uses Node.js and Python. Graphical browser behavior and VC3D import were not tested. The other two checks reuse the same cases after reviewing the initial results. The transfer study chooses new sites from Papyrus Fill's proposals. The stress test offsets a single accepted mark by one nominal layer where the shifted depth fits the permitted range. The live warning leaves the choice with the reviewer. The automatic omission scores are hypothetical.

## Reused development panels

Rebuild the [24 holes](HOLES.md) and [nine-tile field](QUILT.md) including Papyrus Fill, using `../validation` and `../quilt` as work directories. Then run

```sh
python benchmark/guided_test.py ../validation results/dev24.csv --workers 3
python benchmark/guided_test.py ../quilt results/dev9.csv --workers 3
python benchmark/site_control.py ../validation --out results/control_dev.csv
python benchmark/site_control.py ../quilt --out results/control_dev9.csv
python benchmark/guided_summary.py
python benchmark/guide_quilt.py ../quilt results/guide_quilt.jpg --export ../quilt/reviewed_meshes
```

The optional field export requires a new directory. Inspect the four level-zero tifxyz meshes against PHerc1667 scan 20251217075048. The development cases and nine shared-rim tiles do not contribute to the 57-case average.
