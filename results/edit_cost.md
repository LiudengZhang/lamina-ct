# Computation time per correction

## Updating one prepared patch

Node.js v24.24.0 on Linux x86_64 (AMD EPYC 9V74 80-Core Processor) ran the offline editor’s `response(moves)` and `corrected(field)` together. The PHerc0139 1.9 mm demo has an 80 × 80 grid with 1,600 editable vertices. Each call solves for the marked sites, propagates the shifts, copies the XYZ grid and checks the updated coordinates against the crop bounds.

| Active sites | Calls timed | Median / p95 per call (ms) |
|---:|---:|---:|
| 1 | 1,920 | 0.0826 / 0.2653 |
| 3 | 1,920 | 0.0991 / 0.8422 |
| 5 | 1,920 | 0.1158 / 0.7403 |

After 256 warm-up calls per setting, 30 rounds each ran one batch of 64 calls per setting, rotating the order. The first 1, 3 or 5 sites received a repeating sequence of 17 simulated edit vectors in half-voxel increments from −4 to +4. Unmarked sites were free to move. Each call was timed individually with `process.hrtime.bigint()`. After each timer stopped, the script checked one rotating pin and accumulated its XYZ coordinates into a checksum (175172190.315 including warm-up).

Panel `3d73ca1137cbc9c2e0d174e61435593ce53f473307ca328fa7146e90e066b720` matched the checkout’s code up to `// UI`. The script template including the exporter and excluding case data has SHA-256 `8bdd70c17725213780827b47251d39c6f384d418f05ceffda9d3dbd7ad4520c2`.

**Scope.** These repeated calls share one case and one warmed Node process. They exclude starting Node, loading the page, decoding data, choosing a depth, redrawing the canvases, writing a ZIP and opening the output. No operator time, browser latency or annotation accuracy was measured.

## Preparing a repair

The [guided experiment](guided.md) captured three wall times per 70 × 70 patch with 1,600 editable vertices. Columns show **median / p95 in milliseconds** across cases. V1 and Adaptive are alternative starting proposals. Planning is an additional step performed once on the Adaptive proposal.

| Panel | Cases | V1 trace | Adaptive trace | Five-site plan |
|---|---:|---:|---:|---:|
| freshA | 16 | 1833.4 / 2981.4 | 1744.7 / 2750.7 | 135.4 / 480.2 |
| freshB | 15 | 1850.8 / 5604.3 | 1585.1 / 2962.1 | 114.2 / 651.0 |
| atlas | 26 | 1040.1 / 1628.1 | 1120.6 / 1940.2 | 94.9 / 291.7 |
| Pooled | 57 | 1468.4 / 3294.8 | 1410.8 / 2714.9 | 114.2 / 443.1 |

[guided_test.py](../benchmark/guided_test.py) used `time.perf_counter()` in fixed order with CT already in memory. Both traces include float32 conversion. Planning includes computing normals, choosing sites and precomputing the response matrix. These timings exclude fetching CT, building the display stack, packaging the HTML, simulating answers and scoring. The original logs omit per-run CPU load and concurrency. Each case ran once and some cases share a scroll. Both tables use NumPy’s linear percentiles. No outliers were removed.

## Reproduce

Use the repository root and Node.js 24. Generate the demo in an unused directory. For Python timings use the three work directories containing `guided/CASE.json` from the guided experiment, or rebuild them using its data instructions and the optional loop below. The loop reruns the experiment and replaces its work files. New measurements will vary with hardware and load.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python demo.py --case hole_1.9mm --review --work ../edit_demo
# Only if rebuilding the timing logs from prepared cases and cached CT
for group in freshA freshB atlas; do
  python benchmark/guided_test.py "../$group" "../$group/timed.csv" --workers 1 --skip-refit
done
python benchmark/edit_cost.py ../edit_demo/hole_1.9mm/review.html --parent .. > results/edit_cost.md
```

<details><summary>Recorded Python wall times per case in milliseconds</summary>

```csv
case,v1_ms,adaptive_ms,plan_ms
pherc1447_w062__hole40_00,2320.973858,2124.905080,387.363522
pherc1447_w062__hole40_01,1605.270080,2664.454434,117.882683
pherc1447_w062__hole40_02,3253.633311,990.244601,132.938558
pherc1447_w062__hole40_03,2294.975781,1432.567631,669.567075
pherc1447_w062__hole40_04,1724.885585,1339.951146,88.300574
pherc1447_w062__hole40_05,1941.992538,2639.462585,187.918800
pherc1447_w062__hole40_06,2069.721868,883.686389,78.996875
pherc1447_w062__hole40_07,2434.680805,1883.402898,176.255651
pherc1447_w062__hole40_08,1018.141927,1346.459072,137.884860
pherc1447_w062__hole40_09,1503.072762,1262.845880,92.977087
pherc1447_w062__hole40_10,2296.615008,3009.601821,258.433026
pherc1447_w062__hole40_11,1468.391941,2658.478761,162.825732
pherc1447_w062__hole40_12,636.754873,1387.763201,92.324942
pherc1447_w062__hole40_13,761.095343,1685.441678,67.742182
pherc1447_w062__hole40_14,813.960428,2652.310641,88.881411
pherc1447_w062__hole40_15,2890.611243,1804.029582,417.026452
pherc0814_46527__hole40_00,1202.726175,1808.377605,82.473033
pherc0814_46527__hole40_01,2471.009257,2604.296146,253.767502
pherc0814_46527__hole40_02,1538.510695,2188.556988,1181.041572
pherc0814_46527__hole40_03,5580.048376,2916.607828,77.452202
pherc0814_46527__hole40_04,2778.427185,1552.350690,163.091525
pherc0814_46527__hole40_05,5660.965721,1266.790268,84.278175
pherc0814_46527__hole40_06,2898.231422,1434.596400,114.233087
pherc0814_46527__hole40_07,3459.327118,1585.120407,111.666452
pherc0814_46527__hole40_08,1137.667891,1417.980259,84.650958
pherc0814_46527__hole40_09,1850.829520,2430.775780,206.946269
pherc0814_46527__hole40_10,1561.179726,3068.107972,423.867881
pherc0814_46527__hole40_11,1713.819508,1618.485904,109.458895
pherc0814_46527__hole40_12,1998.413422,1235.257044,197.942437
pherc0814_46527__hole40_13,975.995597,1079.551538,150.271424
pherc0814_46527__hole40_14,1144.928571,871.352127,95.549288
atlas_PHerc0175A_0,1713.781433,1750.124461,225.512017
atlas_PHerc0175A_1,1371.017573,691.890079,81.407254
atlas_PHerc0175B_0,1640.998614,1554.529658,174.736157
atlas_PHerc0175B_1,1537.378505,1004.322569,79.347123
atlas_PHerc0191_0,654.845371,866.663950,68.297854
atlas_PHerc0191_1,793.934649,817.444032,76.366928
atlas_PHerc0257_0,1171.256197,1837.919086,76.269386
atlas_PHerc0257_1,1177.065630,1275.241347,88.635937
atlas_PHerc0268_0,1037.058762,708.531177,519.782510
atlas_PHerc0268_1,938.929004,1380.794999,94.565520
atlas_PHerc0306B_0,1382.102955,1224.144110,90.701529
atlas_PHerc0306B_1,1260.001822,1456.423892,95.220451
atlas_PHerc0343_0,611.113860,1065.904566,71.739905
atlas_PHerc0343_1,878.320731,1051.576808,132.791674
atlas_PHerc0358_0,1040.993330,1101.655157,118.131322
atlas_PHerc0358_1,870.217357,1315.124572,159.136785
atlas_PHerc0483A_0,948.905608,1410.842649,236.555899
atlas_PHerc0483A_1,1039.215047,1091.170498,159.236832
atlas_PHerc0483B_0,717.005705,824.467620,151.320778
atlas_PHerc0483B_1,1570.888881,1094.387744,63.840006
atlas_PHerc0490A_0,1124.050881,1139.593474,81.164701
atlas_PHerc0490A_1,595.705808,1032.391316,68.912873
atlas_PHerc0490B_0,1034.804935,1025.890698,69.261356
atlas_PHerc0490B_1,729.424979,1974.306234,216.313406
atlas_PHerc0800_0,1589.232187,1417.828118,106.831815
atlas_PHerc0800_1,1514.426371,2086.977406,310.101855
```

</details>
