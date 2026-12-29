"""Combine two already-filled proposals on a shared chart and voxel frame."""

import argparse
from pathlib import Path

import numpy as np
from lamina.blend import blend
from scipy.ndimage import find_objects, label

from .cli import _read_region, _sheet, _write


def run(args):
    inputs = (args.adaptive.resolve(), args.papyrus.resolve())
    out = args.out.resolve()
    if out.exists() or any(p in out.parents for p in inputs):
        raise ValueError("Choose a new output folder outside both inputs")
    a, ameta, amask = _sheet(inputs[0])
    b, bmeta, bmask = _sheet(inputs[1])
    if a.shape != b.shape or ameta["scale"] != bmeta["scale"]:
        raise ValueError("Input dimensions and scale must agree")
    k, s = (_read_region(path, a.shape[:2]) for path in (args.known, args.solve))
    m = k | s
    if (
        not k.any()
        or not s.any()
        or (k & s).any()
        or label(m)[1] != 1
        or s.sum() > 6400
    ):
        raise ValueError("Use a connected local region with disjoint rim and target")
    for q, mask in ((a, amask), (b, bmask)):
        if (q[m][:, 2] <= 0).any() or (mask is not None and (mask[m] != 255).any()):
            raise ValueError("Each proposal must cover every rim and target vertex")
    win = find_objects(m.astype("u1"))[0]
    if max(a[win].shape[:2]) > 260:
        raise ValueError("Restrict both masks to a single small gap and its collar")
    update = blend(a[win], b[win], k[win], s[win])[s[win]]
    if not np.isfinite(update).all() or (update[:, 2] <= 0).any():
        raise ValueError("Invalid combined coordinates")
    a[s] = update
    _write(out, a, ameta, amask)
    print(f"Wrote {out} with {int(s.sum())} combined vertices")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name, text in (
        ("adaptive", "Adaptive proposal, complete tifxyz"),
        ("papyrus", "Papyrus Fill proposal, complete tifxyz"),
        ("known", "Binary approved collar PNG"),
        ("solve", "Binary editable interior PNG"),
        ("out", "New output tifxyz directory"),
    ):
        parser.add_argument("--" + name, type=Path, required=True, help=text)
    try:
        run(parser.parse_args(argv))
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
