"""Replay missing blocks on the published w059 extension without changing the CT cache."""

import argparse
import io
import json
import shutil
import time
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from lamina import cli, extend

from . import edge_demo, edge_score
from .harness import evaluate


def solve(args, dest, strict, incomplete):
    err = io.StringIO()
    start = time.perf_counter()
    with redirect_stdout(io.StringIO()), redirect_stderr(err):
        try:
            extend.main(
                [*args, "--out", str(dest)] + (["--require-chunks"] if strict else [])
            )
        except SystemExit as exc:
            if not (strict and incomplete and exc.code == 2 and not dest.exists()):
                raise
        else:
            if strict and incomplete:
                raise RuntimeError("Incomplete cache accepted in strict mode")
    if err.getvalue().count("Missing CT chunks") != int(incomplete):
        raise RuntimeError(err.getvalue() or "Expected a missing chunk diagnostic")
    return round(time.perf_counter() - start, 3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument(
        "--out", type=Path, required=True, help="New directory for predictions"
    )
    args = parser.parse_args()
    info, case, k, s, seed, command, _ = edge_demo.setup(args.out)
    volume = edge_demo.prepare(info, args.cache, args.fetch)
    keys = edge_demo.keys(info)[1:]
    center = np.array(info["reads_zyx"][0]).mean(axis=1).astype(int) // 128
    point = "/".join(map(str, center))
    groups = {"full": set(), "one": {point}}
    for key in keys:
        groups.setdefault(key.split("/")[0], set()).add(key)
    groups["empty"] = set(keys)
    records = {}
    for label, omit in groups.items():
        with TemporaryDirectory() as tmp:
            for key in [".zarray", *keys]:
                if key in omit:
                    continue
                link = Path(tmp) / key
                link.parent.mkdir(parents=True, exist_ok=True)
                try:
                    link.symlink_to((volume / key).resolve())
                except OSError:
                    shutil.copyfile(volume / key, link)
            cmd = [*command, "--volume", tmp]
            dest = args.out / f"{label}.tifxyz"
            strict = args.out / f"{label}-strict.tifxyz"
            default_s = solve(cmd, dest, False, bool(omit))
            strict_s = solve(cmd, strict, True, bool(omit))
            actual = cli._sheet(dest)[0]
            np.testing.assert_array_equal(actual[~s], seed[~s])
            if not omit:
                np.testing.assert_array_equal(cli._sheet(strict)[0], actual)
            records[label] = {
                "missing": len(omit),
                "default_s": default_s,
                "strict_s": strict_s,
            }
            print(label, records[label], flush=True)

    with np.load(edge_score.BUNDLE) as data:
        p, n, _, _, surfaces = edge_score.unpack(data, case)
    full = cli._sheet(args.out / "full.tifxyz")[0]
    np.testing.assert_allclose(full[s], surfaces["V1"][s], atol=0.01, rtol=0)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        np.savez(folder / "arrays.npz", P=p, N=n, K=k, S=s)
        (folder / "case.json").write_text(json.dumps(case))
        for label, row in records.items():
            actual = cli._sheet(args.out / f"{label}.tifxyz")[0]
            row.update(evaluate(folder, actual))
            print(label, row)
    (args.out / "scores.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
