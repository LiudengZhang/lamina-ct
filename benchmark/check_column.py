"""Compare the old and corrected worked example in offline Chromium."""

import argparse
import tempfile
from pathlib import Path
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

MEASURE = """
c => {
  const d = c.getContext('2d').getImageData(0,0,c.width,c.height).data;
  let cols = 0;
  for (let x=0; x<c.width; x++) {
    let n=0;
    for (let y=0; y<c.height; y++) if (d[4*(y*c.width+x)]>0) n++;
    if (n>40) cols++;
  }
  return [c.width,c.height,cols];
}
"""


def capture(browser, archive, folder, name, results):
    html = folder / f"{name}.html"
    with ZipFile(archive) as pack:
        html.write_bytes(pack.read("Lamina_PHerc0814.html"))
    page = browser.new_page(
        viewport={"width": 1320, "height": 1070}, offline=True, accept_downloads=True
    )
    page.goto(html.as_uri())
    page.locator("#reveal").click()
    page.locator("#site2").click()
    canvas = page.locator("#b")
    canvas.screenshot(path=str(results / f"column_{name}.png"))
    count = canvas.evaluate(MEASURE)
    print(name, count)
    with page.expect_download() as event:
        page.locator("#save").click()
    path = folder / f"{name}.zip"
    event.value.save_as(path)
    page.close()
    with ZipFile(path) as pack:
        return count, [pack.read(f"proposal.tifxyz/{axis}.tif") for axis in "xyz"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("old", type=Path)
    ap.add_argument("--current", type=Path, default=Path("examples/PHerc0814.zip"))
    ap.add_argument("--out", type=Path, default=Path("results"))
    ap.add_argument("--chrome")
    args = ap.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path=args.chrome, headless=True)
        print("Chromium", browser.version)
        before, a = capture(browser, args.old, Path(tmp), "before", args.out)
        after, b = capture(browser, args.current, Path(tmp), "after", args.out)
        browser.close()
        assert before == [970, 200, 200] and after == [970, 200, 970]
        assert a == b
        print("X, Y and Z exports match byte for byte")
