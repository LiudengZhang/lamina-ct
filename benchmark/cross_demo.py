"""Export or verify the twelve held-out bridge pairs from the transverse study."""

import argparse
from pathlib import Path

import numpy as np

from lamina import cli, extend, sections

from .cross_bridge import EXAMPLES, additional


def export(root, cache=None):
    root.mkdir(parents=True, exist_ok=False)
    (root / "CREDITS.txt").write_text(
        "PHerc1447 w062 and PHerc1667 w030. G. Angelotti et al., Vesuvius Challenge, 2026. CC BY-NC 4.0.\n"
        "Cropped meshes, simulated gaps and CT fits in level-zero XYZ.\n"
        "https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\n"
    )
    for (case, d, key, args, g, _, _), data in additional(EXAMPLES):
        if d:
            continue
        folder = root / case["name"]
        folder.mkdir()
        level = int(case["ct"].split("/")[-1])
        factor = 2**level
        scale = 0.25 if level == 0 else 0.05
        a, b, t = args
        # Match CLI precision. Round once at export after the level conversion.
        base = sections.balance(a, b, t, g, "right")
        cross = sections.balance(a, b, t, g, "right", extra=data[key + "extra"])
        for name, xyz in [("Input", a), ("Balanced", base), ("Cross", cross)]:
            mask = b if name == "Input" else b | t
            coords = np.where(
                mask[..., None], xyz * factor + (factor - 1) / 2, -1
            ).astype("f4")
            cli._write(
                folder / (name + ".tifxyz"),
                coords,
                {"scale": [scale] * 2},
                mask.astype("u1") * 255,
            )
        if cache:
            verify(folder, cache, case, level)


def verify(folder, cache, case, level):
    source = folder / "Input.tifxyz"
    raw, _, mask = cli._sheet(source)
    dest = folder / "Live.tifxyz"
    extend.main(
        [
            "--sheet",
            str(source),
            "--size",
            "80",
            "--strip",
            "40",
            "--at",
            "8",
            "48",
            "--direction",
            "right",
            "--bridge",
            "--cross-bridge",
            "--volume",
            str(cache / case["ct"]),
            "--level",
            str(level),
            "--out",
            str(dest),
            "--sections",
            str(folder / "live.png"),
        ]
    )
    result, _, flag = cli._sheet(dest)
    expected, _, valid = cli._sheet(folder / "Cross.tifxyz")
    np.testing.assert_array_equal(cli._sheet(source)[0], raw)
    np.testing.assert_array_equal(flag, valid)
    keep = (mask == 255) | (flag == 0)
    np.testing.assert_array_equal(result[keep], raw[keep])
    np.testing.assert_array_equal(result, expected)
    print(case["name"], "maximum difference", abs(result - expected).max(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--verify-ct", type=Path)
    args = parser.parse_args()
    export(args.out, args.verify_ct)
