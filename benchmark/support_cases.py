"""Does a contiguous low-CT warning overlap known geometric failures?

Run after building ../freshA, ../freshB and ../atlas (benchmark/GUIDED.md)
and ../prospective (benchmark/NEW_REGIONS.md). This uses Adaptive outputs.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from guided_test import load_case, measure

from lamina.support import support


def evaluate(root, group):
    for f in sorted((root / "cases2").glob("*/arrays.npz")):
        name = f.parent.name
        meta = json.loads(f.with_name("case.json").read_text())
        with np.load(f) as z:
            k, s = z["K"], z["S"]
        if s.sum() != 1600 or k.sum() != 3300 or (k & s).any():
            raise ValueError(f"Unexpected masks for {name}")
        folder = "guided" if group == "development" else "auto"
        q = np.load(root / folder / (name + "_Adaptive.npy"))
        ct, origin = load_case(f, root)
        result = support(q, k, s, ct, origin)
        # Read withheld reference only after the warning decision. As in the
        # automatic comparison, evaluate all 1600 hidden vertices.
        with np.load(f) as z:
            metrics = measure(z["P"], z["N"], q, k, s, s, meta["spacing_vox"])
        yield dict(
            panel=group,
            case=name,
            largest=result["largest"],
            flag=int(result["flagged"]),
            reason=result["reason"],
            **metrics,
            failure=int(metrics["bad_pct"] > 10),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dev", type=Path, nargs=3, required=True)
    p.add_argument("--later", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    rows = [row for root in args.dev for row in evaluate(root, "development")]
    later = list(evaluate(args.later, "later"))
    if (
        len(rows) != 57
        or len(later) != 22
        or len({r["case"] for r in rows + later}) != 79
    ):
        raise ValueError("Expected the 57 development patches and 22 later locations")
    with args.out.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows + later)
