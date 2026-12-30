"""Replay both span penalties from frozen coordinates or check a fresh CT fit."""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

from lamina import bends, span, stretch

from . import context_replay as cr
from .context_other import other
from .edge_fit import EdgeVolume

MANIFEST = json.loads(Path(__file__).with_suffix(".json").read_text())
NEW = MANIFEST["cases"]
CASES = cr.CASES + NEW
BUNDLES = cr.ROOT / "examples/span_stiff"
TABLE = cr.ROOT / "results/span_stiff.csv"


def load(case):
    """Earlier cases reuse all original arrays, including the default fit."""
    name = case["name"] + ".npz"
    with np.load(BUNDLES / name) as data:
        arrays = dict(data)
    with np.load(cr.BUNDLES / name) as original:
        if arrays.keys() & set(original.files):
            raise ValueError("Attempt to replace a frozen field")
        arrays.update(original)
    return arrays


def new_inputs(mesh):
    """Rebuild public source positions locally and check the frozen mask draw."""
    for item, expected in zip(other(mesh, next_pair=True), NEW, strict=True):
        case, p, n, k, s, _ = item
        if case != expected:
            raise ValueError("Changed position")
        for old, current in zip(cr.layout(case), (k, s), strict=True):
            np.testing.assert_array_equal(old, current)
        yield case, {"truth": p[s], "normal": n[s], "anchors": p[k]}


def fit(case, method, anchors, cache):
    k, s = cr.layout(case)
    seed = np.full((*k.shape, 3), -1.0)
    seed[k] = anchors.astype("f4")
    vol = EdgeVolume(cache, key=case.get("ct"))
    start = time.process_time()
    q = span.trace(seed, k, s, vol, stiff=method == "Stiff")
    cpu = time.process_time() - start - vol.read_cpu
    np.testing.assert_array_equal(q[~s], seed[~s])
    return {
        method: q[s],
        method + "_seconds": cpu,
        method + "_blocks": len(vol.seen),
        method + "_digest": vol.digest.hexdigest(),
    }


def rows(case, data):
    p, n, k, s, seed = cr.unpack(case, data)
    group = (
        "new"
        if case in NEW
        else ("matched" if case["name"] in cr.REFERENCES else "transfer_dev")
    )
    base = None
    for method in ("Span", "Stiff"):
        xyz = data[method]
        q = seed.copy()
        q[s] = xyz
        peak = stretch.peak(xyz)[0]
        quads = len(bends.cells(q, k | s, s))
        metrics, bad = cr.local(case, p, n, k, s, method, xyz)
        if base is None:
            base = bad
            retry = peak >= MANIFEST["gate"]
        yield {
            "case": case["name"],
            "group": group,
            "layout": case["case"]["layout"],
            **metrics,
            "fixed": int((base & ~bad).sum()),
            "added": int((bad & ~base).sum()),
            "bends": quads,
            "peak": round(peak, 5),
            "retry": int(retry),
            "cpu": round(float(data[method + "_seconds"]), 4),
            "blocks": int(data[method + "_blocks"]),
            "sha256": str(data[method + "_digest"]),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[c["name"] for c in CASES])
    parser.add_argument("--fit", choices=("Span", "Stiff"))
    parser.add_argument("--cache", type=Path)
    parser.add_argument(
        "--new",
        action="store_true",
        help="Run both fits on two new positions from the raw public meshes and CT",
    )
    parser.add_argument("--mesh", type=Path, help="Public mesh cache for --new")
    parser.add_argument("--out", type=Path, help="New folder for paired tifxyz crops")
    args = parser.parse_args()
    if args.new and (not args.mesh or not args.cache or args.fit):
        parser.error("--new needs --mesh and --cache and runs both fits. Omit --fit")
    if args.fit and not args.cache:
        parser.error("Supply --cache to check a CT fit")
    cases = NEW if args.new else cr.CASES
    if args.case and args.case not in {c["name"] for c in cases}:
        parser.error("Select --new only for a new location")
    if args.mesh and not args.new:
        parser.error("--mesh is used with --new")
    ledger = []
    inputs = new_inputs(args.mesh) if args.new else ((c, None) for c in cases)
    for case, data in inputs:
        if args.case and args.case != case["name"]:
            continue
        if args.new:
            for method in ("Span", "Stiff"):
                data.update(fit(case, method, data["anchors"], args.cache))
        else:
            data = load(case)
            if args.fit:
                actual = fit(case, args.fit, data["anchors"], args.cache)
                np.testing.assert_allclose(
                    actual[args.fit], data[args.fit], rtol=0, atol=0.01
                )
                key = args.fit + "_digest"
                if actual[key] != str(data[key]):
                    raise ValueError("Changed CT slab reads")
        if args.out:
            cr.export(
                args.out / case["name"],
                case,
                data,
                methods=("Input", "Span", "Stiff", "Reference"),
            )
        ledger.extend(rows(case, data))
        print(case["name"], ledger[-2]["bad"], "->", ledger[-1]["bad"], flush=True)
    with TABLE.open() as f:
        expected = [
            r
            for r in csv.DictReader(f)
            if (r["group"] == "new") == args.new
            and (not args.case or args.case == r["case"])
        ]

    def comparable(row):
        return {k: str(v) for k, v in row.items() if k != "cpu"}

    if list(map(comparable, expected)) != list(map(comparable, ledger)):
        raise ValueError("Change in paired replay")
    print(len(ledger), "rows verified")


if __name__ == "__main__":
    main()
