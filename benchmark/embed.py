"""Embed each rendered plate losslessly in a self-contained SVG for GitHub."""
import base64
from pathlib import Path
from textwrap import fill

from PIL import Image

for name in ["quilt.jpg", "surface.jpg", "hole_xy.jpg", "paired.png", "xy.jpg"]:
    source = Path("results") / name
    with Image.open(source) as im:
        width, height = im.size
        mime = Image.MIME[im.format]
    data = fill(base64.b64encode(source.read_bytes()).decode("ascii"), 256)
    source.with_suffix(".svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">\n'
        f'<image width="{width}" height="{height}" xlink:href="data:{mime};base64,\n{data}"/>\n'
        '</svg>\n', encoding='ascii'
    )
