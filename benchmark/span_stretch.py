"""Check post-fit stretch warnings and error localization on frozen spans."""

from time import process_time

import numpy as np

from lamina.bends import cells
from lamina.stretch import peak, warning

from .context_replay import BUNDLES, CASES, local, unpack


def main():
    cost = []
    for case in CASES:
        with np.load(BUNDLES / (case["name"] + ".npz")) as data:
            p, n, k, s, seed = unpack(case, data)
            q = seed.copy()
            q[s] = data["Span"]
            at = np.argwhere(s).min(axis=0)
            start = process_time()
            message = warning(q[s], at)
            cost.append(process_time() - start)
            ratio, r, c = peak(q[s])
            bends = len(cells(q, k | s, s))
            row, bad = local(case, p, n, k, s, "Span", q[s])
            assert (row["bad"] > 2560) == bool(row["fail"])
            y, x = np.indices((160, 160))
            region = (abs(y - r) <= 10) & (abs(x - c) <= 10)
            print(
                case["name"],
                bends,
                round(ratio, 3),
                row["bad"],
                int(bad[s].reshape(160, 160)[region].sum()),
                int(region.sum()),
                message,
                flush=True,
            )
    print("Mean warning CPU ms", 1000 * np.mean(cost))


if __name__ == "__main__":
    main()
