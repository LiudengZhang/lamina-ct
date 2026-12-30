"""Export all eight evaluation bridges in level-zero coordinates, without CT access."""

import argparse
from pathlib import Path

import numpy as np

from lamina import cli, extend, sections

from .bridge_drift import NEW, ROOT, span


def export(root):
    root.mkdir(parents=True, exist_ok=False)
    (root / "CREDITS.txt").write_text(
        "PHerc1447 w062 and PHerc1667 w030. G. Angelotti et al., Vesuvius Challenge, 2026. CC BY-NC 4.0.\n"
        "Cropped meshes, simulated blanks, proposed bridges. Level-zero XYZ.\n"
        "https://github.com/LiudengZhang/lamina-ct/blob/main/ATTRIBUTION.md\n"
    )
    with (
        np.load(ROOT / "examples/bridge_next.npz") as data,
        np.load(ROOT / "examples/bridge_phase.npz") as phases,
    ):
        for case in NEW:
            key = case["name"] + "_"
            prefix = key + "0_"
            folder = root / case["name"]
            folder.mkdir()
            factor = 2 ** int(case["ct"].split("/")[-1])
            scale = 0.25 if factor == 1 else 0.05
            seed, k, s = span.inputs(data[key + "strip"], data[key + "far"])
            full = seed.copy()
            full[s] = data[prefix + "V1"]
            balanced = sections.balance(full, k, s, phases[prefix + "g"], "right")
            for name, xyz in [
                ("Input", seed),
                ("Original", full),
                ("Balanced", balanced),
            ]:
                mask = k if name == "Input" else k | s
                coords = np.where(
                    mask[..., None], xyz * factor + (factor - 1) / 2, -1
                ).astype("f4")
                cli._write(
                    folder / (name + ".tifxyz"),
                    coords,
                    {"scale": [scale] * 2},
                    mask.astype("u1") * 255,
                )


def verify(root, cache):
    """Exercise the real CLI with local CT, then compare with archived predictions."""
    for case in NEW:
        d = root / case["name"]
        source = d / "Input.tifxyz"
        raw, _, mask = cli._sheet(source)
        dest = d / "Live.tifxyz"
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
                "--balance-bridge",
                "--sections",
                str(d / "live.png"),
                "--volume",
                str(cache / case["ct"]),
                "--level",
                case["ct"].split("/")[-1],
                "--out",
                str(dest),
            ]
        )
        saved, _, flag = cli._sheet(dest)
        ref, _, expected = cli._sheet(d / "Balanced.tifxyz")
        np.testing.assert_array_equal(cli._sheet(source)[0], raw)
        np.testing.assert_array_equal(flag, expected)
        keep = (mask == 255) | (flag == 0)
        np.testing.assert_array_equal(saved[keep], raw[keep])
        np.testing.assert_allclose(saved, ref, rtol=0, atol=0.002)
        print(
            case["name"], "max absolute difference", abs(saved - ref).max(), flush=True
        )


def figure(maps, path):
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch

    fig, axes = plt.subplots(4, 6, figsize=(11.3, 8.3))
    colors = ["#e9eff1", "#37485a", "#008473", "#d95629"]
    fig.subplots_adjust(
        left=0.057, right=0.994, top=0.86, bottom=0.105, wspace=0.10, hspace=0.38
    )
    for name, old, new in maps:
        scan = name.split("_")[0]
        j = int(scan == "pherc1667")
        num = int(name.split("_")[-1])
        for c, values in enumerate([old, new, old * 2 + new * 3]):
            ax = axes[num - 10, j * 3 + c]
            image = values if c != 2 else np.where(old & new, 1, values)
            ax.imshow(
                image.astype(int),
                cmap=ListedColormap(colors),
                vmin=0,
                vmax=3,
                interpolation="nearest",
            )
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
            if c == 0 and j == 0:
                ax.set_ylabel(f"Window {num}", fontsize=10)
            label = [
                f"Base   {old.sum()}",
                f"Balanced   {new.sum()}",
                f"{(old & ~new).sum()} fixed   /   {(new & ~old).sum()} new",
            ][c]
            ax.set_title(label, fontsize=10, pad=4)
    fig.text(
        0.055,
        0.956,
        "Where the two-sided correction helps and hurts",
        fontsize=17,
        weight="bold",
    )
    for x, title in ((0.28, "PHerc1447   /   w062"), (0.76, "PHerc1667   /   w030")):
        fig.text(x, 0.908, title, ha="center", fontsize=13, weight="bold")
    fig.legend(
        handles=[
            Patch(facecolor=c, label=n)
            for c, n in zip(
                colors,
                ["Within tolerance", "Large error or miss", "Fixed", "Introduced"],
                strict=True,
            )
        ],
        loc="lower center",
        ncol=4,
        frameon=False,
        bbox_to_anchor=(0.5, 0.018),
    )
    fig.savefig(path, dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--verify-ct", type=Path, metavar="CACHE")
    args = parser.parse_args()
    export(args.out)
    if args.verify_ct:
        verify(args.out, args.verify_ct)
