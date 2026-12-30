"""Run matched full-coverage fits on sparse and artificially clipped CT."""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

from lamina import bends, span

from . import span_stiff as st
from .context_other import other
from .context_replay import CASES, ROOT, export, layout, local, unpack
from .edge_fit import EdgeVolume

PLAN = json.loads(Path(__file__).with_suffix(".json").read_text())
TABLE = ROOT / "results/span_sparse.csv"


class Clipped:
    """Zero only the voxels below the fixed Z plane, before interpolation."""

    def __init__(self, volume, cut):
        self.volume = volume
        self.shape = volume.shape
        self.cut = cut

    def __getitem__(self, key):
        data = self.volume[key].copy()
        data[: max(0, self.cut - key[0].start)] = 0
        return data


def inputs(group, mesh):
    if group in ("later", "severe"):
        for item, case in zip(
            other(mesh, sparse_pair=True), PLAN["cases"], strict=True
        ):
            draw, p, n, k, s, _ = item
            if draw != case:
                raise ValueError("Changed site")
            for mask, expected in zip((k, s), layout(case), strict=True):
                np.testing.assert_array_equal(mask, expected)
            yield case, {"anchors": p[k], "truth": p[s], "normal": n[s]}
    elif group == "development":
        yield from st.new_inputs(mesh)
    else:
        for case in CASES:
            if group == "control" or case["name"] in PLAN["stress"]:
                yield case, st.load(case)


def predict(case, anchors, cache, quantile, original=None):
    k, s = layout(case)
    seed = np.full((*k.shape, 3), -1.0)
    seed[k] = anchors.astype("f4")
    cut = (
        int(np.floor(np.quantile(seed[k, 2], quantile)))
        if quantile is not None
        else None
    )
    vol = EdgeVolume(cache, key=case.get("ct"))
    ct = Clipped(vol, cut) if cut is not None else vol
    start = time.process_time()
    zeros = span.zero_anchors(ct, np.zeros(3), seed[k])
    preview = time.process_time() - start - vol.read_cpu
    active = zeros >= PLAN["gate"] * k.sum()
    fits = {}
    for name in ("Span", "Aware"):
        if name == "Span" and original is not None:
            fits[name] = original
            continue
        if name == "Aware" and not active:
            xyz, cpu = fits["Span"]
            fits[name] = (xyz, cpu + preview)
            continue
        checks = {}
        before = vol.read_cpu
        start = time.process_time()
        q = span.trace(seed, k, s, ct, checks=checks, zero_aware=name == "Aware")
        cpu = time.process_time() - start - (vol.read_cpu - before)
        np.testing.assert_array_equal(q[~s], seed[~s])
        if name == "Aware":
            assert checks["masked"] and checks["zero_anchors"] == zeros
        fits[name] = (q[s], cpu)
    return fits, zeros, cut, active


def run(group, case, data, cache, out=None):
    original = None
    if group == "control":
        original = (data["Span"], float(data["Span_seconds"]))
    fits, zeros, cut, active = predict(
        case,
        data["anchors"],
        cache,
        {"clipped": 0.5, "severe": 0.8}.get(group),
        original,
    )
    p, n, k, s, q = unpack(case, data)
    rows = []
    for name, (xyz, cpu) in fits.items():
        data[name] = xyz
        q[s] = xyz
        record, bad = local(case, p, n, k, s, name, xyz)
        if name == "Span":
            base = bad
        rows.append(
            dict(
                case=case["name"],
                group=group,
                cut="" if cut is None else cut,
                anchors=int(k.sum()),
                zeros=zeros,
                active=int(active),
                **record,
                fixed=int((base & ~bad).sum()),
                added=int((~base & bad).sum()),
                bends=len(bends.cells(q, k | s, s)),
                cpu=round(cpu, 4),
            )
        )
    if out:
        export(
            out / group / case["name"],
            case,
            data,
            methods=("Input", "Span", "Aware", "Reference"),
        )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--group",
        choices=("development", "later", "control", "clipped", "severe"),
        required=True,
    )
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--mesh", type=Path)
    parser.add_argument("--case")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.group in ("development", "later", "severe") and not args.mesh:
        parser.error("Supply --mesh for raw source positions")
    with TABLE.open() as f:
        expected = [
            row
            for row in csv.DictReader(f)
            if row["group"] == args.group
            and (not args.case or row["case"] == args.case)
        ]
    if not expected:
        parser.error("No matching task")
    observed = []
    for case, data in inputs(args.group, args.mesh):
        if args.case and case["name"] != args.case:
            continue
        rows = run(args.group, case, data, args.cache, args.out)
        print(case["name"], rows[0]["bad"], "->", rows[1]["bad"], flush=True)
        observed.extend(rows)

    def compare(rows):
        return [{k: str(v) for k, v in row.items() if k != "cpu"} for row in rows]

    if compare(observed) != compare(expected):
        raise ValueError("Replay changed")
    print(len(observed), "rows verified")


if __name__ == "__main__":
    main()
