"""Recreate all 13 small PHerc0139 side extensions in the published subset80.

These one-sided research cases have no enclosing rim. Only the approved
strip P[K], its location K and target mask S are available to the solver.
Keep P[S], normals and all positions outside K | S out of CT selection.
The archived E includes unused reference margins to reproduce upstream.
Vesuvius Challenge open data and derived meshes retain CC BY-NC 4.0.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from benchmark.build_holdouts import thin_plate_fill
from benchmark.harness import KEYS, URL, evaluate
from benchmark.match_cases import check_control, read_mesh, window
from benchmark.match_reference import METHODS, _lines

REFERENCE = Path(__file__).with_suffix(".json")
EXAMPLE = "0139_w056__04_extend_side_k40_s40__L1"


def masks(case):
    """Center S and place K immediately to its left, following surfnet/eval/cases.py."""
    n = case["extent"]
    spec = case["case"]
    width, size = spec["known"], spec["size"]
    if (
        case["kind"] != "extend"
        or spec["kind"] != "extend"
        or spec["layout"] != "side"
        or size not in (40, 80)
        or width not in (40, 64)
        or n != size + 2 * width + 24
    ):
        raise ValueError("Expected a small one-sided extension with upstream padding")
    start = 12 + width
    rows = slice(start, start + size)
    k = np.zeros((n, n), bool)
    k[rows, 12:start] = True
    s = np.zeros_like(k)
    s[rows, rows] = True
    if k.sum() != case["known_cells"] or s.sum() != case["target_cells"]:
        raise ValueError("Wrong strip or target area")
    return k, s


def extract(root):
    """Verify the pinned sources and retain all eligible rows in subset order."""
    root = Path(root)
    names = [
        line.split()[1]
        for line in _lines(root, "subset80.txt")
        if line and not line.startswith("#")
    ]
    if len(names) != 80 or len(set(names)) != 80:
        raise ValueError("Expected 80 distinct case names")
    refs = {}
    for filename, methods in METHODS.items():
        seen = set()
        for number, line in enumerate(_lines(root, filename), 1):
            item = json.loads(line)
            case = item["case"]
            name = case["name"]
            if name in seen:
                raise ValueError("Duplicate upstream score")
            seen.add(name)
            spec = case["case"]
            if (
                case["kind"] != "extend"
                or spec["layout"] != "side"
                or spec["size"] not in (40, 80)
            ):
                continue
            masks(case)
            del case["methods"]
            row = refs.setdefault(name, {"case": case})
            if case != row["case"]:
                raise ValueError("Cases differ between published methods")
            for method in methods:
                values = {k: item["methods"][method][k] for k in KEYS}
                if values["cells"] != case["target_cells"]:
                    raise ValueError("The published score covers a different area")
                values["source"] = f"{URL}/docs/results/{filename}#L{number}"
                row[method] = values
        if seen != set(names):
            raise ValueError("Incomplete comparison")
    if len(refs) != 13:
        raise ValueError("Expected 13 side extensions of 40 or 80 cells")
    add_timings(root, refs)
    return {name: refs[name] for name in names if name in refs}


def add_timings(root, refs):
    """Join timings to exact published scores at the pinned revision."""
    payload = (root / "docs/results/ways.json").read_bytes()
    if hashlib.sha256(payload).hexdigest() != (
        "8eda9e90af4b282cff730d0848364a4ca38b589bd626a002d7571ddc2226439f"
    ):
        raise ValueError("Published timings changed")
    ways = json.loads(payload)
    for name, row in refs.items():
        timings = ways[name]["methods"]
        if any(
            abs(timings[key]["score"] - row[key]["score"] * 100) > 1e-6
            for key in ("G", "S5", "GF4CmedK", "RF")
        ):
            raise ValueError("Mismatched timing and score")
        row["published_seconds"] = {
            key: timings[key]["seconds"] for key in ("G", "S5", "GF4CmedK", "RF")
        }


def load():
    return json.loads(REFERENCE.read_text())


def check_example(upstream, arrays):
    folder = upstream / "examples" / "extension_1.9mm"
    if json.loads((folder / "case.json").read_text())["name"] != EXAMPLE:
        raise ValueError("Unexpected example")
    with np.load(folder / "arrays.npz") as z:
        for key in ("P", "V", "K", "S", "E"):
            np.testing.assert_array_equal(arrays[key], z[key])
        np.testing.assert_allclose(arrays["N"], z["N"], atol=1e-7, rtol=0)


def build(out, cache, upstream=None):
    refs = load()
    if upstream and extract(upstream) != refs:
        raise ValueError("Published rows differ from edge_cases.json")
    out.mkdir(parents=True, exist_ok=False)
    surface = None
    for name, row in refs.items():
        case = row["case"]
        if surface != case["surface"]:
            surface = case["surface"]
            xyz = read_mesh(cache, surface)
        p, normal = window(xyz, case)
        k, s = masks(case)
        e = thin_plate_fill(np.where(k[..., None], p, 0), k, s)
        e[~(k | s)] = p[~(k | s)]
        arrays = {
            "P": p.astype("f4"),
            "V": np.ones_like(k),
            "K": k,
            "S": s,
            "N": normal.astype("f4"),
            "E": e.astype("f4"),
        }
        folder = out / name
        folder.mkdir()
        (folder / "case.json").write_text(json.dumps(case, indent=2) + "\n")
        np.savez_compressed(folder / "arrays.npz", **arrays)
        if upstream and name == EXAMPLE:
            check_example(upstream, arrays)
        actual = evaluate(folder, arrays["E"])
        delta = check_control(actual, row["E"])
        print(
            f"{name} E {actual['score']:.4f} threshold count delta {delta:+}",
            flush=True,
        )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("--cache", type=Path)
    ap.add_argument(
        "--upstream",
        type=Path,
        help="Verify original files and check the distributed example",
    )
    args = ap.parse_args()
    build(args.output, args.cache or args.output.parent / "meshes", args.upstream)


if __name__ == "__main__":
    main()
