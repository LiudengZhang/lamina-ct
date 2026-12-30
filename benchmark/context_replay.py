"""Offline paired replay for 160-square spans. Optional mesh and fresh CT checks."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from lamina import cli, fast, span, tiles
from lamina.halfstep import midpoint

from .build_holdouts import thin_plate_fill
from .context_cases import FILE
from .context_other import other
from .edge_fit import EdgeVolume
from .match_cases import read_mesh, window
from .review_budget import evaluate, largest

ROOT = FILE.parents[1]
BUNDLES = ROOT / "examples" / "context"
TABLE = ROOT / "results" / "context.csv"
REFERENCES = json.loads(FILE.read_text())
TRANSFER = json.loads(FILE.with_name("context_other.json").read_text())
CASES = [r["case"] for r in REFERENCES.values()] + TRANSFER
METHODS = ("Plain", "Direct", "Span")


def layout(case):
    with np.load(FILE.with_suffix(".npz")) as masks:
        k = masks[case.get("mask", case["name"])]
    if "mask" in case:
        k = k[12:-12, 12:-12]
    start = (len(k) - 160) // 2
    s = np.zeros_like(k)
    s[start:-start, start:-start] = True
    if (k & s).any() or k.sum() != case.get("known_cells", k.sum()):
        raise ValueError("Unexpected context mask")
    return k, s


def reference(mesh):
    for row in REFERENCES.values():
        case = row["case"]
        p, n = window(read_mesh(mesh, case["surface"]), case)
        k, s = layout(case)
        yield case, p, n, k, s
    for item in other(mesh):
        yield item[:5]


def solve(method, seed, k, s, vol):
    """Only K has coordinates. The finished fit is rounded as in tifxyz."""
    if np.any(seed[~k] != -1):
        raise ValueError("Only approved cells may have XYZ")
    if method == "Span":
        return span.trace(seed, k, s, vol)[s]
    if method == "Plain":
        return fast._phase(
            seed,
            k,
            s,
            vol,
            (0, 0, 0),
            False,
            tiles.profiles,
            reg=4,
            periods=(9, 12, 16),
        )[s].astype("f4")
    if method != "Direct":
        raise ValueError(method)
    base = fast._phase(seed, k, s, vol, (0, 0, 0), False, tiles.profiles)
    a, b = tiles._refine(base, k, s, vol, (0, 0, 0), None, s)
    return midpoint(a[s], b[s])


def local(case, p, n, k, s, method, xyz):
    q = np.where(k[..., None], p, -1.0).astype("f4")
    # Include export to level zero and re-import at the selected CT level.
    factor = 2 ** int(case.get("ct", "0").split("/")[-1])
    off = (factor - 1) / 2
    q[s] = (
        (xyz.astype(float) * factor + off).astype("f4").astype(float) - off
    ) / factor
    bad, score, missing = evaluate(
        p.astype("f4"), n.astype("f4"), q, k, s, s, case["spacing_vox"]
    )
    return {
        "method": method,
        "score": score,
        "bad": int(bad.sum()),
        "missing": missing,
        "coverage": round(1 - missing / 25600, 7),
        "wrong": round(float(bad.sum()) / 25600, 7),
        "fail": int(bad.sum() > 2560),
        "largest": int(largest(bad)),
    }, bad


def unpack(case, data):
    k, s = layout(case)
    p = np.full((*k.shape, 3), -1.0)
    n = np.zeros_like(p, dtype="f4")
    p[k] = data["anchors"]
    p[s] = data["truth"]
    n[s] = data["normal"]
    seed = np.where(k[..., None], p.astype("f4"), -1.0).astype(float)
    at = np.min(np.argwhere(s), axis=0)
    a, b = span.select(seed, None, at)
    np.testing.assert_array_equal(k, a)
    np.testing.assert_array_equal(s, b)
    return p, n, k, s, seed


def replay(case, data, fit=None, cache=None):
    name = case["name"]
    p, n, k, s, seed = unpack(case, data)
    ref = REFERENCES.get(name)
    if ref:
        for method in ("G", "S5", "GF4CmedK", "RF", "E"):
            a = ref[method]
            yield {
                "method": method,
                "source": "published",
                "score": round(100 * a["score"], 4),
                "coverage": a["coverage"],
                "wrong": a["wrong_sheet"],
                "fail": int(a["wrong_sheet"] > 0.1),
                "seconds": ref["published_seconds"].get(method, ""),
            }
        e = thin_plate_fill(np.where(k[..., None], p, 0), k, s)
        row, _ = local(case, p, n, k, s, "ThinPlate", e[s])
        if (
            abs(row["wrong"] - ref["E"]["wrong_sheet"]) > 0.00025
            or round(row["coverage"], 4) != ref["E"]["coverage"]
            or round(row["score"] / 100, 4) != ref["E"]["score"]
            or row["fail"] != int(ref["E"]["wrong_sheet"] > 0.1)
        ):
            raise ValueError(f"Control mismatch for {name}")
        yield {**row, "source": "local"}
    errors = {}
    for method in METHODS:
        key = (
            "Span"
            if method == "Direct" and case["case"]["layout"] == "between"
            else method
        )
        xyz = data[key]
        if fit == method:
            vol = EdgeVolume(cache, key=case.get("ct"))
            fresh = solve(method, seed, k, s, vol)
            np.testing.assert_allclose(fresh, xyz, rtol=0, atol=0.01)
            if vol.digest.hexdigest() != str(data[key + "_digest"]):
                raise ValueError(f"Changed CT reads for {name}")
            print(name, method, "CT verified")
        row, bad = local(case, p, n, k, s, method, xyz)
        errors[method] = bad
        yield {
            **row,
            "source": "local" if key == method else "identical",
            "seconds": round(float(data[key + "_seconds"]), 3),
            "blocks": int(data[key + "_blocks"]),
            "ct_sha256": str(data[key + "_digest"]),
            "black": int(data["black"]) if key == "Span" else "",
            **{
                prefix + base: int((a & ~b).sum())
                for base, prev in errors.items()
                if base != method
                for prefix, a, b in (("fixed_vs_", prev, bad), ("added_vs_", bad, prev))
            },
        }


def export(folder, case, data, *, methods=("Input", "Plain", "Span", "Reference")):
    """Write separate level-zero meshes. Keep hidden coordinates out of Input."""
    p, _, k, s, seed = unpack(case, data)
    factor = 2 ** int(case.get("ct", "0").split("/")[-1])
    off = (factor - 1) / 2
    scale = (
        case["pitch_um"] / 47.46
        if "pitch_um" in case
        else (0.25 if factor == 1 else float(np.float32(0.05)))
    )
    folder.mkdir(parents=True)
    (folder / "case.json").write_text(json.dumps(case, indent=2) + "\n")
    (folder / "CREDITS.txt").write_text(
        "Derived from G. Angelotti et al., Vesuvius Challenge, 2026. CC BY-NC 4.0. See ATTRIBUTION.md in Lamina-CT. Synthetic mask on real geometry.\n"
    )
    for method in methods:
        q = seed.copy()
        mask = k.copy()
        if method != "Input":
            q[s] = p[s] if method == "Reference" else data[method]
            mask |= s
        q[mask] = q[mask] * factor + off
        dest = folder / (method + ".tifxyz")
        cli._write(
            dest, q.astype("f4"), {"scale": [scale, scale]}, mask.astype("u1") * 255
        )
        xyz, _, flags = cli._sheet(dest)
        np.testing.assert_array_equal(xyz, q.astype("f4"))
        np.testing.assert_array_equal(flags, mask * 255)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--mesh",
        type=Path,
        help="Verify original source meshes and repeat the location draw",
    )
    p.add_argument("--fit", choices=METHODS, help="Recompute a method from CT")
    p.add_argument("--case", choices=[c["name"] for c in CASES])
    p.add_argument("--cache", type=Path)
    p.add_argument("--out", type=Path, help="Write fresh local tifxyz examples")
    p.add_argument(
        "--write",
        type=Path,
        help="Write a fresh CSV instead of checking the frozen one",
    )
    args = p.parse_args()
    if args.fit and not args.cache:
        p.error("--fit requires --cache")
    if args.write and args.case:
        p.error("Write the complete panel only")
    refs = iter(reference(args.mesh)) if args.mesh else None
    rows = []
    for case in CASES:
        name = case["name"]
        with np.load(BUNDLES / (name + ".npz")) as data:
            if refs:
                c, p, n, k, s = next(refs)
                if c != case:
                    raise ValueError(name)
                a, b = layout(case)
                for left, right in (
                    (a, k),
                    (b, s),
                    (p[k], data["anchors"]),
                    (p[s].astype("f4"), data["truth"]),
                    (n[s].astype("f4"), data["normal"]),
                ):
                    np.testing.assert_array_equal(left, right)
            if args.case and name != args.case:
                continue
            if args.out:
                export(args.out / name, case, data)
            for row in replay(case, data, args.fit, args.cache):
                rows.append(
                    {
                        "case": name,
                        "group": "matched" if name in REFERENCES else "transfer",
                        "layout": case["case"]["layout"],
                        **row,
                    }
                )
            print(name, rows[-1]["bad"], "bad or missing")
    if args.write:
        with args.write.open("x", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=list(dict.fromkeys(k for row in rows for k in row)),
                lineterminator="\n",
            )
            writer.writeheader()
            writer.writerows(rows)
    else:
        with TABLE.open() as f:
            csv_rows = csv.DictReader(f)
            expected = [r for r in csv_rows if not args.case or r["case"] == args.case]
            if expected != [
                {k: str(r.get(k, "")) for k in csv_rows.fieldnames} for r in rows
            ]:
                raise ValueError("Published comparison changed")
        print(len(rows), "rows verified")


if __name__ == "__main__":
    main()
