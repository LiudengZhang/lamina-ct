"""Find a first eligible 40-cell extension on eight native grids, without CT."""

import argparse
from pathlib import Path

from lamina.extend import suggestions

from . import build_holdouts, match_cases, new_a, new_b


def grids(root):
    for source in (
        new_b.SOURCE,
        new_a.SOURCE,
        build_holdouts.SOURCES["0841"],
        build_holdouts.SOURCES["1667"],
    ):
        yield source["surface"], build_holdouts.get_mesh(root, source)
    for surface in match_cases.MESHES:
        yield surface, match_cases.read_mesh(root / "meshes", surface)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--cache", type=Path, required=True, help="Fetch missing source meshes here"
    )
    args = ap.parse_args()
    for name, xyz in grids(args.cache):
        print(
            name,
            *[
                next(suggestions(xyz, None, 40, 40, follow), None)
                for follow in (False, True)
            ],
            flush=True,
        )


if __name__ == "__main__":
    main()
