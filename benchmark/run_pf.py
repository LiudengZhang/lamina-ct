"""Run Papyrus Fill v0.5.0 (MIT) on the two PHerc0139 examples and five PHerc0211 public cases.

Set PYTHONPATH to papyrus-fill/src and the directory containing scroll_cache.py.
All outputs are proposals, including cases where the solver flags an export issue.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import scroll_cache as sc
from papyrus_fill.solver import repair
from papyrus_fill.volume import Volume


class Cached(Volume):
    """Fetch any missing Zarr blocks before the local reader can return a fill value."""

    def __init__(self, key, cache=sc.CACHE):
        self.key = key
        if (
            not key.startswith("PHerc")
            or ".." in key
            or not all(c.isalnum() or c in "/._-" for c in key)
        ):
            raise ValueError("Invalid dataset path")
        sc.ensure([key + "/.zarray"], cache)
        meta = json.loads((Path(cache) / key / ".zarray").read_text())
        if (
            meta["dtype"] != "|u1"
            or meta["dimension_separator"] != "/"
            or meta["order"] != "C"
            or len(set(meta["chunks"])) != 1
        ):
            raise ValueError(f"Unsupported Zarr metadata {key}")
        self.edge = meta["chunks"][0]
        self.compressed = meta["compressor"] is not None
        self.store = Path(cache)
        self.seen = set()
        self.sparse = set()
        super().__init__(self.store / self.key, self.store)

    def prefetch(self, plans):
        keys = {
            self.key + "/" + "/".join(map(str, c[::-1]))
            for _, lo, hi in plans
            for c in self.bounds(lo, hi)
        }
        new = sorted(keys - self.seen)
        sc.ensure(new, self.store)
        for key in new:
            path = self.store / key
            if not path.exists() or not path.stat().st_size:
                raise OSError(f"Missing Zarr block {path}")
            if path.with_name(path.name + ".sparse").exists():
                self.sparse.add(key)
            if not self.compressed and path.stat().st_size != self.edge**3:
                raise OSError(f"Incorrect block size {path}")
        self.seen.update(new)
        return len(keys)


def predict(case, mode, out, cache=sc.CACHE):
    meta = json.loads((case.parent / "case.json").read_text())
    name = meta["name"]
    if (
        not name
        or not all(c.isalnum() or c in "._-" for c in name)
        or name.startswith(".")
    ):
        raise ValueError("Invalid case identifier")
    scroll = "0211" if name.lower().startswith("pherc0211") else "0139"
    with np.load(case) as a:
        known, target = a["K"], a["S"]
        coords = np.full((*known.shape, 3), -1, dtype=np.float32)
        coords[known] = a["P"][known]
    if "ct" in meta and mode != "ct":
        raise ValueError("Additional held-out cases are CT-only")
    ct = (
        Cached(meta.get("ct", sc.volume_path(scroll, "ct")), cache)
        if mode in ("ct", "hybrid")
        else None
    )
    m7 = (
        Cached(sc.volume_path(scroll, "m7"), cache)
        if mode in ("m7", "hybrid")
        else None
    )
    t0 = time.perf_counter()
    res = repair(coords, known, target, evidence=m7, ct=ct)
    q = res.apply(coords)
    if not np.isfinite(q[target]).all() or not np.array_equal(
        coords[~target], q[~target]
    ):
        raise RuntimeError(f"Invalid proposal for {name}")
    seconds = time.perf_counter() - t0
    data = {
        "name": name,
        "mode": mode,
        "wall_seconds_including_download": round(seconds, 3),
        "flags": res.export_issues(),
        "stats": res.stats(),
        "sparse_ct": sorted(ct.sparse) if ct else [],
        "sparse_m7": sorted(m7.sparse) if m7 else [],
    }
    out = Path(out) / mode
    out.mkdir(exist_ok=True, parents=True)
    (out / (name + ".json")).write_text(json.dumps(data, indent=2))
    np.save(out / (name + ".npy"), q)
    print(mode, name, "done", round(seconds, 2), data["flags"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument(
        "--modes",
        nargs="+",
        choices=["ct", "m7", "hybrid"],
        default=["ct", "m7", "hybrid"],
    )
    parser.add_argument("--indices", nargs="+", type=int)
    parser.add_argument("--root", type=Path, default=sc.ROOT)
    parser.add_argument(
        "--case-folder",
        type=Path,
        help="Additional directory of subfolders with arrays.npz and case.json",
    )
    parser.add_argument("--cache", type=Path, default=sc.CACHE)
    args = parser.parse_args()
    paths = (
        sorted(args.case_folder.glob("*/arrays.npz"))
        if args.case_folder
        else sc.cases(args.root)
    )
    if not paths:
        parser.error("No cases found")
    for mode in args.modes:
        for i in args.indices or range(len(paths)):
            predict(paths[i], mode, args.out, args.cache)
