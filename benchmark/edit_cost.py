"""Time Lamina's saved edit kernel and summarize guided_test.py wall times."""

import argparse
import base64
import csv
import hashlib
import json
import platform
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ("freshA", "freshB", "atlas")
BENCH = """
const groups = [1, 3, 5], warmup = 256, rounds = 30, batch = 64;
const costs = groups.map(() => []);
const inputs = groups.map(m => Array.from({length:17}, (_,i) =>
  sites.map((_,j) => j < m ? ((7*i+5*j)%17-8)/2 : null)));
let checksum = 0;
function measure(batchNo) {
  for (let k=0; k<groups.length; k++) {
    const row=(k+batchNo)%groups.length;
    for (let j=0; j<batch; j++) {
      const i=batchNo*batch+j, edits=inputs[row][i%17];
      const t=process.hrtime.bigint();
      const field=response(edits), points=corrected(field);
      const dt=process.hrtime.bigint()-t;
      if (!points) throw Error("Invalid correction");
      const mark=i%groups[row], p=index(mark);
      if (Math.abs(field[p]-edits[mark]) > 1e-8) throw Error("Pin moved");
      checksum += points[p*3] + 2*points[p*3+1] + 3*points[p*3+2];
      if (batchNo*batch >= warmup) costs[row].push(Number(dt)/1e6);
    }
  }
}
for (let i=0; i<warmup/batch+rounds; i++) measure(i);
if (!Number.isFinite(checksum)) throw Error("Nonfinite output");
console.log(JSON.stringify({node:process.version,groups,warmup,rounds,batch,costs,checksum}));
"""


def editor(path):
    # Require byte-for-byte equality with local code and a canonical JSON payload.
    page = path.read_text(encoding="utf8").split("<script>", 1)[1].split("// UI", 1)[0]
    raw = page.split("const data=", 1)[1].split(";\nconst decode=", 1)[0]
    data = json.loads(raw)
    if (
        (data["h"], data["w"], data["level"]) != (80, 80, 0)
        or data["low"] != [2649, 2058, 6262]
        or len(data["sites"]) != 5
        or base64.b64decode(data["grid"]).count(2) != 1600
    ):
        raise ValueError("Expected PHerc0139 hole_1.9mm review data")
    folder = ROOT / "lamina"
    source = (folder / "review.html").read_text(encoding="utf8")
    template = source.split("<script>", 1)[1].split("// UI", 1)[0]
    template = template.replace("/* PATCH_ZIP */", (folder / "export.js").read_text())
    encoded = json.dumps(data, allow_nan=False, separators=(",", ":"))
    script = template.replace("/* CASE_DATA */", encoded.replace("<", "\\u003c"))
    if script != page:
        raise ValueError("Regenerate the review page using the current checkout")
    result = subprocess.run(
        ["node", "-"],
        text=True,
        input=script + BENCH,
        stdout=subprocess.PIPE,
        check=True,
    )
    digest = hashlib.sha256(template.encode()).hexdigest()
    return json.loads(result.stdout), data["id"], digest


def python_times(parent, group):
    with (ROOT / "results" / f"{group}.csv").open() as f:
        expected = {row["case"] for row in csv.DictReader(f)}
    folder = parent / group / "guided"
    if not expected or expected != {p.stem for p in folder.glob("*.json")}:
        raise ValueError(f"Missing or unexpected case timing files in {folder}")
    records = {}
    for name in sorted(expected):
        log = json.loads((folder / f"{name}.json").read_text())
        t = np.asarray(log["timings_sec"], dtype=float) * 1000
        if (
            log["name"] != name
            or t.shape != (3,)
            or not (np.isfinite(t) & (t > 0)).all()
        ):
            raise ValueError(f"Invalid timings for {name}")
        records[name] = t
    return records


def pair(times, digits):
    return " / ".join(f"{n:.{digits}f}" for n in np.percentile(times, [50, 95]))


def report(path, parent):
    records = {g: python_times(parent, g) for g in GROUPS}
    js, panel_id, digest = editor(path)
    cpu = Path("/proc/cpuinfo")
    model = (
        next(
            (
                s.split(":", 1)[1].strip()
                for s in cpu.read_text().splitlines()
                if s.startswith("model name")
            ),
            platform.machine(),
        )
        if cpu.exists()
        else platform.machine()
    )
    lines = [
        "# Computation time per correction",
        "",
        "## Updating one prepared patch",
        "",
        (
            f"Node.js {js['node']} on {platform.system()} {platform.machine()} ({model}) ran "
            "the offline editor’s `response(moves)` and `corrected(field)` together. The "
            "PHerc0139 1.9 mm demo has an 80 × 80 grid with 1,600 editable vertices. "
            "Each call solves for the marked sites, propagates the shifts, copies the XYZ grid "
            "and checks the updated coordinates against the crop bounds."
        ),
        "",
        "| Active sites | Calls timed | Median / p95 per call (ms) |",
        "|---:|---:|---:|",
    ]
    for m, samples in zip(js["groups"], js["costs"]):
        lines.append(f"| {m} | {len(samples):,} | {pair(samples, 4)} |")
    lines.extend(
        [
            "",
            (
                f"After {js['warmup']} warm-up calls per setting, {js['rounds']} rounds each ran "
                f"one batch of {js['batch']} calls per setting, rotating the order. "
                "The first 1, 3 or 5 sites received a repeating sequence of 17 simulated edit vectors "
                "in half-voxel increments from −4 to +4. Unmarked sites were free to move. "
                "Each call was timed individually with `process.hrtime.bigint()`. After each timer "
                "stopped, the script checked one rotating pin and accumulated its XYZ coordinates "
                f"into a checksum ({js['checksum']:.3f} including warm-up)."
            ),
            "",
            (
                f"Panel `{panel_id}` matched the checkout’s code up to `// UI`. "
                "The script template including the exporter and excluding case data "
                f"has SHA-256 `{digest}`."
            ),
            "",
            (
                "**Scope.** These repeated calls share one case and one warmed Node process. "
                "They exclude starting Node, loading the page, decoding data, choosing a depth, "
                "redrawing the canvases, writing a ZIP and opening the output. No operator time, "
                "browser latency or annotation accuracy was measured."
            ),
            "",
            "## Preparing a repair",
            "",
            (
                "The [guided experiment](guided.md) captured three wall times per 70 × 70 patch "
                "with 1,600 editable vertices. Columns show **median / p95 in milliseconds** "
                "across cases. V1 and Adaptive are alternative starting proposals. Planning is "
                "an additional step performed once on the Adaptive proposal."
            ),
            "",
            "| Panel | Cases | V1 trace | Adaptive trace | Five-site plan |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for label, group in [
        *records.items(),
        ("Pooled", {k: v for g in records.values() for k, v in g.items()}),
    ]:
        columns = np.array(list(group.values())).T
        cells = " | ".join(pair(x, 1) for x in columns)
        lines.append(f"| {label} | {len(group)} | {cells} |")
    lines.extend(
        [
            "",
            (
                "[guided_test.py](../benchmark/guided_test.py) used `time.perf_counter()` in "
                "fixed order with CT already in memory. Both traces include float32 conversion. "
                "Planning includes computing normals, choosing sites and precomputing the response "
                "matrix. These timings exclude fetching CT, building the display stack, packaging "
                "the HTML, simulating answers and scoring. The original logs omit per-run CPU load "
                "and concurrency. Each case ran once and some cases share a scroll. "
                "Both tables use NumPy’s linear percentiles. No outliers were removed."
            ),
            "",
            "## Reproduce",
            "",
            (
                "Use the repository root and Node.js 24. Generate the demo in an unused directory. "
                "For Python timings use the three work directories containing `guided/CASE.json` "
                "from the guided experiment, or rebuild them using its data instructions and the "
                "optional loop below. The loop reruns the experiment and replaces its work files. "
                "New measurements will vary with hardware and load."
            ),
            "",
            "```sh",
            "export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1",
            "python demo.py --case hole_1.9mm --review --work ../edit_demo",
            "# Only if rebuilding the timing logs from prepared cases and cached CT",
            "for group in freshA freshB atlas; do",
            '  python benchmark/guided_test.py "../$group" "../$group/timed.csv" --workers 1 --skip-refit',
            "done",
            "python benchmark/edit_cost.py ../edit_demo/hole_1.9mm/review.html --parent .. > results/edit_cost.md",
            "```",
            "",
            "<details><summary>Recorded Python wall times per case in milliseconds</summary>",
            "",
            "```csv",
            "case,v1_ms,adaptive_ms,plan_ms",
        ]
    )
    for group in records.values():
        for name, t in group.items():
            lines.append(name + "," + ",".join(f"{v:.6f}" for v in t))
    return "\n".join(lines + ["```", "", "</details>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "page", type=Path, help="Saved PHerc0139 hole_1.9mm review.html"
    )
    parser.add_argument("--parent", type=Path, default=Path(".."))
    args = parser.parse_args()
    print(report(args.page, args.parent), end="")
