"""Measure repeated local CT reads during the same fit with and without a window."""

import argparse
import csv
import hashlib
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from lamina import repair
from lamina.window import Window


def compare(root, size, repeat):
    origin = {893: (3551, 3289, 1539), 1158: (2849, 3634, 2976)}[size]
    at = {893: (115, 1196), 1158: (450, 1332)}[size]
    baseline = None
    for i in range(repeat):
        for enabled in (0, 1) if i % 2 == 0 else (1, 0):
            windows = []

            def create(arr, enabled=enabled, windows=windows):
                win = Window(arr) if enabled else Window(arr, max_bytes=0)
                windows.append(win)
                return win

            with tempfile.TemporaryDirectory() as d, patch("lamina.cli.Window", create):
                page = Path(d) / "review.html"
                start = time.perf_counter()
                repair.main(
                    [
                        "--sheet",
                        str(root / "meshes" / "PHerc0814_20250929040153.tifxyz"),
                        "--volume",
                        str(root / f"gap_{size}.zarr" / "2"),
                        "--level",
                        "2",
                        "--origin",
                        *map(str, origin),
                        "--at",
                        *map(str, at),
                        "--review",
                        str(page),
                    ]
                )
                elapsed = time.perf_counter() - start
                digest = hashlib.sha256(page.read_bytes()).hexdigest()
                if baseline is None:
                    baseline = digest
                if digest != baseline:
                    raise ValueError("The cached and uncached editors differ")
                (win,) = windows
                row = {
                    "gap": size,
                    "round": i + 1,
                    "cached": enabled,
                    "reads": win.reads,
                    "hits": win.hits,
                    "requested_bytes": win.bytes_read,
                    "seconds": round(elapsed, 4),
                    "html_sha256": digest,
                }
                print(row, flush=True)
                yield row


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--repeat", type=int, default=4)
    ap.add_argument("--out", type=Path, default=Path("results/read_cost.csv"))
    args = ap.parse_args()
    rows = [r for n in (893, 1158) for r in compare(args.root, n, args.repeat)]
    with args.out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
