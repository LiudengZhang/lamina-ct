"""Trace a ragged boundary in a published mesh without hiding any vertices."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from lamina import cli, extend, flow, support

from . import build_holdouts, new_b
from .edge_fit import EdgeVolume
from .edge_shapes import PREFIX

AT = (20, 586)


def run(root, out):
    """Use only the original missing cells. There is no answer key at this edge."""
    source = root / "meshes" / new_b.SURFACE
    p = build_holdouts.get_mesh(root, new_b.SOURCE)
    if next(extend.suggestions(p, None, 40, 40, follow=True), None) != (
        *AT,
        "up",
        1550,
    ):
        raise ValueError("The first suggested window has changed")
    k, s = extend.select(p, None, AT, "up", 40, 40, follow=True)
    np.testing.assert_array_equal(k[20:60, 586:626].sum(0), PREFIX)
    if s.sum() != 1550 or k.sum() != 1650:
        raise ValueError("Changed boundary")
    # Read through a checked array first. The production command below uses the
    # same boxes or reuses a larger one, without making further network requests.
    vol = EdgeVolume(root / "cache", native_0814=True)
    rr, cc = np.where(k | s)
    box = np.s_[rr.min() - 8 : rr.max() + 9, cc.min() - 8 : cc.max() + 9]
    a, t = k[box], s[box]
    seed = np.full((*a.shape, 3), -1.0, float)
    seed[a] = (p[k].astype(float) - 1.5) / 4
    q = flow.trace(seed, a, t, vol)
    extend.main(
        [
            "--sheet",
            str(source),
            "--at",
            *map(str, AT),
            "--direction",
            "up",
            "--size",
            "40",
            "--strip",
            "40",
            "--follow-edge",
            "--level",
            "2",
            "--volume",
            str(vol.cache / vol.key),
            "--out",
            str(out),
        ]
    )
    actual = cli._sheet(out)[0]
    np.testing.assert_array_equal(p[~s], actual[~s])
    np.testing.assert_array_equal(actual[s], (q[t] * 4 + 1.5).astype(p.dtype))
    local = actual[box].astype(float)
    local[a | t] = (local[a | t] - 1.5) / 4
    print(
        "Target XYZ SHA256",
        hashlib.sha256(actual[s].astype("<f4").tobytes()).hexdigest(),
    )
    print("Outside unchanged", int((~s).sum()))
    print(json.dumps(support.support(local, a, t, vol), sort_keys=True))
    print("Distinct blocks", len(vol.seen), "CT digest", vol.digest.hexdigest())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--cache",
        type=Path,
        required=True,
        help="Fetch the mesh and missing scan blocks here",
    )
    ap.add_argument("--out", type=Path, required=True, help="New tifxyz directory")
    args = ap.parse_args()
    if args.out.exists():
        ap.error("Use a new directory")
    run(args.cache, args.out)


if __name__ == "__main__":
    main()
