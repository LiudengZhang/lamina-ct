"""Fit the locked windows once, retaining proposal profiles for offline review."""

import argparse
import hashlib
import json
import tempfile
import time
from pathlib import Path

import numpy as np

from benchmark import build_holdouts, new_a, visible_sites
from lamina import alternative, polish
from lamina.flow import sample
from lamina.guidance import plan
from lamina.halfstep import midpoint


def fit(folder, info, cache, papyrus_fill):
    arrays = folder / "arrays.npz"
    if json.loads((folder / "case.json").read_text()) != info:
        raise ValueError("Wrong CT or window")
    with np.load(arrays) as z:
        k, s = z["K"], z["S"]
        if not (k | s).all() or (k & s).any() or s.sum() != 6400:
            raise ValueError("Invalid rim or target")
        q = np.full((*s.shape, 3), -1, dtype="f4")
        q[k] = z["P"][k]
    load = (
        new_a.load_crop
        if info["ct"] == new_a.SOURCE["ct"]
        else build_holdouts.load_crop
    )
    ct, origin = load(arrays, cache)
    result = {"ct_sha256": hashlib.sha256(ct.tobytes()).hexdigest()}

    def store(key, xyz, start):
        result[key + "_seconds"] = time.process_time() - start
        if not np.array_equal(xyz[k], q[k]):
            raise ValueError("Rim changed")
        result[key] = xyz[s]

    start = time.process_time()
    a = alternative.trace(q.copy(), k, s, ct, origin).astype("f4")
    store("Adaptive", a, start)
    b = polish.refine(a, k, s, ct, origin).astype("f4")
    store("Polish", b, start)
    mid = midpoint(a, b)
    store("HalfStep", mid, start)
    model = plan(mid, k, s)
    result["rays"] = sample(
        ct, origin, mid[k | s], model.normal[k | s], np.arange(-18, 19)
    ).reshape(*s.shape, 37)
    if papyrus_fill:
        from benchmark.run_pf import Cached, repair

        vol = Cached(info["ct"], cache)
        start = time.process_time()
        pf = repair(q.copy(), k, s, evidence=None, ct=vol)
        store("PF_CT", pf.apply(q.copy()).astype("f4"), start)
        result["pf_warnings"] = len(pf.export_issues())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--papyrus-fill", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    for info in json.loads(visible_sites.MANIFEST.read_text())["cases"]:
        name = info["name"]
        with tempfile.TemporaryDirectory() as cache:
            result = fit(args.mesh / name, info, Path(cache), args.papyrus_fill)
            np.savez_compressed(args.out / (name + ".npz"), **result)
        print(name, flush=True)


if __name__ == "__main__":
    main()
