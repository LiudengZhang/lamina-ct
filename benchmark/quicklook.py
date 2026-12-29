"""Build matched, method-masked views from either distributed field kit.

Uses the editor's own triangle, contrast and XY transforms offline.
Requires matplotlib, Playwright and Chromium.
"""

import argparse
import base64
import io
import tempfile
from pathlib import Path
from zipfile import ZipFile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from playwright.sync_api import sync_playwright

RENDER = """
([index, which]) => {
  const canvas = document.createElement('canvas');
  const curves = which ? [[which === 1 ? prior : xyz,'#51ffd9']] : [];
  paintPlane(canvas,stack,voxels,index,curves,grid,w,h,data.zoom);
  return [stack.start[2]+index,canvas.toDataURL().split(',')[1]];
}
"""


def render(browser, folder, size, out):
    with ZipFile(folder / f"gap_{size}.zip") as archive:
        html = archive.read(f"gap_{size}.html")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "panel.html"
        path.write_bytes(html)
        page = browser.new_page(offline=True)
        page.goto(path.as_uri())
        # Reverse order on the second case. No randomized or independent reading.
        order = [0, 1, 2] if size == 893 else [0, 2, 1]
        bg, ink = "#F5F6F3", "#102935"
        fig = plt.figure(figsize=(13.6, 10.4), facecolor=bg)

        def text(x, y, label, bold=False, font=13):
            fig.text(
                x / 13.6,
                1 - y / 10.4,
                label,
                color=ink,
                va="center",
                fontsize=font,
                weight="bold" if bold else "normal",
            )

        text(
            0.19,
            0.32,
            f"PHerc0814    /    {size:,} missing vertices    /    Which trace follows the same sheet?",
            True,
            17,
        )
        for col, label in enumerate(("CT only", "Trace A", "Trace B")):
            text(0.83 + col * 4.22, 0.82, label, True, 14)
        width = 4.14
        height = width * 190 / 272
        for row, frame in enumerate((7, 8, 9)):
            top = 1.08 + 2.97 * row
            for col, which in enumerate(order):
                z, encoded = page.evaluate(RENDER, [frame, which])
                img = plt.imread(io.BytesIO(base64.b64decode(encoded)), format="png")
                assert img.shape[:2] == (760, 1088)
                ax = fig.add_axes(
                    [
                        (0.83 + col * 4.22) / 13.6,
                        1 - (top + height) / 10.4,
                        width / 13.6,
                        height / 10.4,
                    ]
                )
                ax.axis("off")
                ax.imshow(img, interpolation="bilinear")
            text(0.11, top + height / 2 - 0.13, "L2 z", font=11)
            text(0.11, top + height / 2 + 0.12, str(z), True, 12)
        text(
            0.83,
            10.15,
            "Gold   fixed sheet         Green   candidate         Both may cross a tear. Check the wider stack before using a patch.",
            font=12,
        )
        fig.savefig(out / f"compare_{size}.jpg", dpi=145, pil_kwargs={"quality": 94})
        plt.close(fig)
        page.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kits", type=Path, default=Path("examples"))
    ap.add_argument("--out", type=Path, default=Path("results"))
    ap.add_argument("--chrome")
    args = ap.parse_args()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=args.chrome, headless=True)
        for size in (893, 1158):
            render(b, args.kits, size, args.out)
        b.close()
