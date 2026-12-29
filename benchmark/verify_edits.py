"""Replay saved Guide5 edits through generated offline panels, without a browser.

From the repository root, after the 57 guided trials, run

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmark/verify_edits.py ../freshA ../freshB ../atlas

Requires Node.js 24, the cached scans, case folders and guided/ outputs. No HTML
or ZIP is retained. CSV positions and suspect IDs are zero-based. Depths, fields
and simulated marks use selected-level voxels. TIFF comparisons use global
level-zero XYZ. A warning is advisory and leaves the original edits intact.
"""

import argparse
import base64
import csv
import hashlib
import io
import json
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import tifffile
from guided_test import intersect, load_case

from lamina import panel
from lamina.consistency import suspect
from lamina.guidance import plan

ROOT = Path(__file__).resolve().parents[1]
DRIVER = """
const moves = MARKS;
const flag = suspect(moves);
const field = response(moves);
const updated = corrected(field);
const overflow = field.some(v => Math.abs(v) > 18);
const bytes = !updated || overflow ? null : patchZip(updated,h,w,data.scale,provenance(moves));
process.stdout.write(JSON.stringify({
    flag, overflow, in_crop: Boolean(updated),
    field: Buffer.from(field.buffer).toString("base64"),
    zip: bytes && Buffer.from(bytes).toString("base64")
}));
"""


def execute(data, marks):
    # Execute only code generated here from the project's local templates.
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "review.html"
        panel.save(path, data)
        page = path.read_text(encoding="utf8")
    script, marker, _ = page.split("<script>", 1)[1].partition("// UI")
    if not marker:
        raise ValueError("Missing editor kernel")
    driver = DRIVER.replace("MARKS", json.dumps(marks, allow_nan=False))
    result = subprocess.run(
        ["node", "-"],
        input=script + driver,
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    )
    return json.loads(result.stdout)


def unpack(payload, data, marks):
    with ZipFile(io.BytesIO(base64.b64decode(payload))) as bundle:
        review = json.loads(bundle.read("review.json"))
        meta = json.loads(bundle.read("proposal.tifxyz/meta.json"))
        xyz = np.stack(
            [
                tifffile.imread(io.BytesIO(bundle.read(f"proposal.tifxyz/{axis}.tif")))
                for axis in "xyz"
            ],
            -1,
        )
    entries = [
        {"row": r + data["offset"][0], "col": c + data["offset"][1], "shift": shift}
        for (r, c), shift in zip(data["sites"], marks, strict=True)
    ]
    if (
        review["panel_id"] != panel.fingerprint(data)
        or review["source"] != data["title"]
        or review["level"] != data["level"]
        or review["origin_rc"] != data["offset"]
        or review["sites"] != entries
        or meta["scale"] != data["scale"]
        or meta["format"] != "tifxyz"
        or xyz.shape != (70, 70, 3)
        or xyz.dtype != np.float32
        or not np.isfinite(xyz).all()
    ):
        raise ValueError("Invalid TIFF, scale or review metadata")
    np.testing.assert_array_equal(meta["bbox"], [xyz.min((0, 1)), xyz.max((0, 1))])
    return xyz


def verify(work, f):
    name = f.parent.name
    folder = work / "guided"
    saved = json.loads((folder / f"{name}.json").read_text())
    source = json.loads(f.with_name("case.json").read_text())
    q = np.load(folder / f"{name}_Adaptive.npy")
    with np.load(f) as z:
        k, s = z["K"], z["S"]
    if (
        name != saved["name"]
        or name != source["name"]
        or not np.array_equal(k, ~s)
        or s.sum() != 1600
        or k.shape != (70, 70)
    ):
        raise ValueError("Unexpected case or grid")
    ct, origin = load_case(f, work)
    digest = hashlib.sha256(ct).hexdigest()
    if digest != saved["ct_hash"]:
        raise ValueError("CT SHA-256 mismatch")
    level = int(source["ct"].split("/")[-1])
    factor = 2**level
    offset = (factor - 1) / 2
    # ATLAS-15k has 2-voxel nodes. atlas_panel.choose keeps every other node.
    # The panel's row/column coordinates index that decimated chart.
    stride = 2 if name.startswith("atlas_") else 1
    start = np.array(source["origin"])
    if (start % stride).any():
        raise ValueError("Misaligned ATLAS origin")
    if stride == 2:
        scale = [0.25, 0.25]
    else:
        meta = work / "meshes" / source["surface"] / "meta.json"
        scale = json.loads(meta.read_text())["scale"]
    data = panel.package(
        q, k, s, ct, origin, scale, level=level, grid_origin=start // stride, title=name
    )
    del ct
    model = plan(q, k, s)
    if data["sites"] != saved["sites"] or data["sites"] != model.sites.tolist():
        raise ValueError("Site list mismatch")
    # Only after the panel is fixed, read the reference and repeat the simulator.
    with np.load(f) as z:
        p = z["P"]
    np.testing.assert_array_equal(q[k], p[k])
    values = np.array(
        [intersect(p, k | s, q[r, c], model.normal[r, c]) for r, c in model.sites]
    )
    values = np.round(values * 2) / 2
    marks = [float(x) if np.isfinite(x) else None for x in values]
    if marks != saved["depths"]:
        raise ValueError("Depth responses changed")
    ids = np.flatnonzero(np.isfinite(values))
    py_flag = suspect(model.gram, ids, values[ids])
    py_field = model.response(ids, values[ids])
    guided = np.load(folder / f"{name}_Guide5.npy")
    np.testing.assert_array_equal(model.apply(q, ids, values[ids]).astype("f4"), guided)
    js = execute(data, marks)
    if js["flag"] != py_flag:
        raise ValueError("JavaScript warning disagrees with Python")
    field = np.frombuffer(base64.b64decode(js["field"]), "<f8").reshape(k.shape)
    np.testing.assert_allclose(field, py_field, rtol=0, atol=1e-10)
    maximum = float(abs(field).max())
    predicted = (q.astype(float) + field[..., None] * model.normal) * factor + offset
    inside = ((predicted >= data["low"]) & (predicted <= data["high"])).all()
    if js["overflow"] != (maximum > 18) or js["in_crop"] != bool(inside):
        raise ValueError("Inconsistent export bounds")
    allowed = js["zip"] is not None
    if allowed != bool(inside and maximum <= 18):
        raise ValueError("Unexpected export state")
    err_max = err_mean = ulp = None
    if allowed:
        xyz = unpack(js["zip"], data, marks)
        rim = (q[k].astype(float) * factor + offset).astype("f4")
        np.testing.assert_array_equal(xyz[k], rim)
        if (xyz < data["low"]).any() or (xyz > data["high"]).any():
            raise ValueError("Rounded TIFF outside CT")
        expected = (guided.astype(float) * factor + offset).astype("f4")
        # Both coordinate arrays contain positive float32s. A level transform
        # after float32 rounding can differ from rounding after the transform.
        ulp = int(abs(xyz.view("i4").astype("i8") - expected.view("i4")).max())
        if ulp > 1:
            raise ValueError(f"Export differs from Guide5 by {ulp} float32 ULPs")
        error = abs(xyz[s].astype(float) - expected[s])
        err_max, err_mean = float(error.max()), float(error.mean())
    return {
        "case": name,
        "source_surface": source["surface"],
        "ct": source["ct"],
        "level": level,
        "ct_sha256": digest,
        "panel_id": panel.fingerprint(data),
        "scale": scale[0],
        "source_stride": stride,
        "origin_rc": " ".join(map(str, start)),
        "sites_rc": " ".join(f"{r}/{c}" for r, c in model.sites),
        "source_sites_rc": " ".join(
            f"{r}/{c}" for r, c in start + stride * model.sites
        ),
        "depths_vox": " ".join("skip" if x is None else f"{x:g}" for x in marks),
        "accepted": len(ids),
        "suspect_site": py_flag,
        "zero_ct_pct": data["missing"],
        "low_signal_warning": int(data["missing"] >= 1),
        "max_abs_field_vox": f"{maximum:.9g}",
        "max_field_diff_vox": f"{np.max(abs(field - py_field)):.4g}",
        "max_tiff_diff_l0": err_max,
        "mean_tiff_diff_l0": err_mean,
        "max_float32_ulp": ulp,
        "in_crop": int(inside),
        "preview_overflow": int(js["overflow"]),
        "export_allowed": int(allowed),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, nargs=3)
    parser.add_argument("--out", type=Path, default=Path("results/replay.csv"))
    args = parser.parse_args()
    expected = set()
    for group in ("freshA", "freshB", "atlas"):
        with (ROOT / "results" / f"{group}.csv").open() as stream:
            expected.update(row["case"] for row in csv.DictReader(stream))
    jobs = [
        (w, f) for w in args.work for f in sorted((w / "cases2").glob("*/arrays.npz"))
    ]
    if len(jobs) != 57 or {f.parent.name for _, f in jobs} != expected:
        raise ValueError("Expected the 57 published cases, once each")
    rows = []
    for i, (w, f) in enumerate(jobs, 1):
        try:
            row = verify(w, f)
        except Exception as exc:
            raise RuntimeError(f"Verification failed for {f.parent.name}") from exc
        rows.append(row)
        print(
            i,
            row["case"],
            "flag",
            row["suspect_site"],
            "max shift",
            row["max_abs_field_vox"],
            "ULP",
            row["max_float32_ulp"],
            "allowed",
            row["export_allowed"],
            flush=True,
        )
    args.out.parent.mkdir(exist_ok=True, parents=True)
    with args.out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    blocked = [r["case"] for r in rows if not r["export_allowed"]]
    if blocked:
        raise SystemExit(f"Blocked exports {blocked}")
    print(f"Verified all {len(rows)} exports. See {args.out}.")


if __name__ == "__main__":
    main()
