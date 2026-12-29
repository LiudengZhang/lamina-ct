"""Combine registered proposals on a shared chart and voxel frame."""

import argparse
from pathlib import Path

import numpy as np
from scipy.ndimage import find_objects, label

from lamina.blend import blend

from .channels import add_ink_option
from .cli import _read_region, _sheet, _write
from .gate import gate


def run(args):
    inputs = [x.resolve() for x in (args.adaptive, args.papyrus, args.polished) if x]
    if len(inputs) < 2:
        raise ValueError(
            "Supply --papyrus for Blend or --polished for the optional gate"
        )
    out = args.out.resolve()
    if out.exists() or any(p in out.parents for p in inputs):
        raise ValueError("Choose a new output folder outside all inputs")
    a, ameta, amask = _sheet(inputs[0])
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
    win = find_objects(m.astype("u1"))[0]
    if max(a[win].shape[:2]) > 260:
        raise ValueError("Restrict both masks to a single small gap and its collar")

    def inspect(q, meta, mask):
        if a.shape != q.shape or ameta["scale"] != meta["scale"]:
            raise ValueError("Input dimensions and scale must agree")
        if (q[m][:, 2] <= 0).any() or (mask is not None and (mask[m] != 255).any()):
            raise ValueError("Each proposal must cover every rim and target vertex")
        return q[win].copy()

    local = inspect(a, ameta, amask)
    b = inspect(*_sheet(args.papyrus)) if args.papyrus else None
    if args.polished:
        p = inspect(*_sheet(args.polished))
        joined, w, u = gate(local, p, k[win], s[win], b)
        print(f"Alternative weight {u:.4f}, subsequent plate weight {w:.4f}")
    else:
        joined = blend(local, b, k[win], s[win])
    update = joined[s[win]]
    if not np.isfinite(update).all() or (update[:, 2] <= 0).any():
        raise ValueError("Invalid combined coordinates")
    a[s] = update
    _write(
        out,
        a,
        ameta,
        amask,
        source=inputs[0],
        keep_ink=getattr(args, "keep_ink", False),
    )
    print(f"Wrote {out} with {int(s.sum())} combined vertices")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    add_ink_option(parser, "--adaptive only")
    for name, text in (
        ("adaptive", "Adaptive proposal, complete tifxyz"),
        ("known", "Binary approved collar PNG"),
        ("solve", "Binary editable interior PNG"),
        ("out", "New output tifxyz directory"),
    ):
        parser.add_argument("--" + name, type=Path, required=True, help=text)
    parser.add_argument(
        "--papyrus", type=Path, help="Papyrus Fill CT proposal on the same chart"
    )
    parser.add_argument(
        "--polished",
        type=Path,
        help="Enable experimental gate with matching Polish result",
    )
    try:
        run(parser.parse_args(argv))
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
