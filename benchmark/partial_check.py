"""Exercise reversible exclusions and compare local and full-sheet outputs offline."""

import argparse
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import tifffile
from playwright.sync_api import sync_playwright

from lamina import cli, merge


def exported(page, path):
    with page.expect_download() as event:
        page.locator("#save").click()
    event.value.save_as(path)
    with ZipFile(path) as z:
        review = json.loads(z.read("review.json"))
        local = np.stack(
            [
                tifffile.imread(io.BytesIO(z.read(f"proposal.tifxyz/{a}.tif")))
                for a in "xyz"
            ],
            -1,
        )
    return review, local


def check(browser, root, work, size):
    src = root / "meshes" / "PHerc0814_20250929040153.tifxyz"
    base = root / f"gap_{size}.tifxyz"
    html = root / f"gap_{size}.html"
    page = browser.new_page(
        offline=True, accept_downloads=True, viewport={"width": 1320, "height": 1130}
    )
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: (
            errors.append(r.url) if r.url.startswith(("http:", "https:")) else None
        ),
    )
    page.goto(html.resolve().as_uri())
    page.set_default_timeout(5500)

    def click(name):
        return page.locator("#" + name).click()

    def remaining():
        return page.evaluate("omitted.length")

    def canvas():
        return page.locator("#xycanvas").evaluate("c=>c.toDataURL()")

    baseline = canvas()
    assert remaining() == 0 and not errors
    if size == 1158:
        assert page.locator("#signal").is_visible()
        click("inspectWeak")
        page.locator("#surfacetab").screenshot(path=str(work / "weak.png"))
        click("cutWeak")
        assert remaining() >= 271
        page.locator("#surfacetab").screenshot(path=str(work / "excluded.png"))
        click("showXY")
        assert baseline != canvas()
        page.locator("#xybox").screenshot(path=str(work / "section.png"))
        click("showTexture")
    else:
        assert page.locator("#signal").is_hidden()
        click("showTexture")
        click("site0")
        page.locator("#slider").press("ArrowRight")
        page.locator('[data-mode="cut"]').click()
        box = page.locator("#topview")
        box.scroll_into_view_if_needed()
        pt = box.evaluate("""el=>{
          const rect=el.getBoundingClientRect(),fit=Math.min(rect.width/stride,rect.height/rows);
          const [r,c]=sites[0];
          return [rect.left+(rect.width-fit*stride)/2+(c*step+.5)*fit,
                  rect.top+(rect.height-fit*rows)/2+(r*step+.5)*fit]
        }""")
        page.mouse.click(*pt)
        assert remaining() == 29 and page.locator("#slider").is_disabled()
        click("undo")
        assert remaining() == 0 and page.locator("#depth").inner_text() == "+0.50 vox"
        # Move a different site and keep it while brushing out site 1.
        click("unset")
        click("site1")
        page.locator("#slider").press("ArrowRight")
        box.scroll_into_view_if_needed()
        page.mouse.move(*pt)
        page.mouse.down()
        page.mouse.move(pt[0] + 19, pt[1] + 12, steps=4)
        page.mouse.up()
        assert remaining() > 29 and page.evaluate("moves[1]===0.5")
        cut = remaining()
        page.locator('[data-mode="restore"]').click()
        page.mouse.click(*pt)
        assert remaining() < cut
        click("undo")
        assert remaining() == cut
    left = remaining()
    archive = work / f"partial_{size}.zip"
    review, patch = exported(page, archive)
    assert len(review["open_indices"]) == left
    omit = np.all(patch == -1, axis=-1)
    np.testing.assert_array_equal(np.flatnonzero(omit), review["open_indices"])
    original = cli._sheet(src)[0]
    proposal = cli._sheet(base)[0]
    target = (original != proposal).any(-1)
    assert target.sum() == size
    r, c = review["origin_rc"]
    h, w = omit.shape
    with TemporaryDirectory() as tmp:
        for i, origin in enumerate((src, base)):
            dest = Path(tmp) / f"roundtrip_{i}.tifxyz"
            merge.merge(origin, html, archive, dest, source=(i == 0))
            xyz = cli._sheet(dest)[0]
            np.testing.assert_array_equal(xyz[~target], original[~target])
            np.testing.assert_array_equal(xyz[r : r + h, c : c + w], patch)
            assert (xyz[target, 2] < 0).sum() == left
        click("cutAll")
        assert remaining() == size
        all_open = work / f"all_open_{size}.zip"
        exported(page, all_open)
        dest = Path(tmp) / "no_fill.tifxyz"
        merge.merge(src, html, all_open, dest, source=True)
        np.testing.assert_array_equal(cli._sheet(dest)[0], original)
    click("undo")
    assert remaining() == left
    # Keep the omissions. Compare both strategies on the same two marks.
    ids = page.evaluate("sites.map((_,i)=>i).filter(i=>visible[index(i)]===2)")
    for i, value in zip(ids[:2], [-4, 5], strict=True):
        click(f"site{i}")
        page.locator("#slider").evaluate(
            "(el,v)=>{el.value=v;el.dispatchEvent(new Event('input'))}", value
        )
    standard = page.evaluate("Array.from(field)")
    click("opposed")
    assert "Local correction active" in page.inner_text("#opposedHint")
    assert (
        np.max(np.abs(np.array(standard) - page.evaluate("Array.from(field)"))) > 0.01
    )
    mixed = work / f"mixed_{size}.zip"
    note, patch = exported(page, mixed)
    assert note["panel_id"].startswith("partial-v1/opposed-v1/")
    assert note["open_indices"] == review["open_indices"]
    with TemporaryDirectory() as tmp:
        dest = Path(tmp) / "opposed.tifxyz"
        merge.merge(src, html, mixed, dest, source=True)
        xyz = cli._sheet(dest)[0]
        np.testing.assert_array_equal(xyz[~target], original[~target])
        np.testing.assert_array_equal(xyz[r : r + h, c : c + w], patch)
    click("undo")
    assert not page.is_checked("#opposed")
    assert page.evaluate("Array.from(field)") == standard
    click("clearCuts")
    assert remaining() == 0 and not errors, errors
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.close()
    print(
        f"{size}: {left} open, {size - left} kept. Both merges exactly match browser. Whole-gap rejection restores input XYZ."
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--chrome")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chrome, headless=True)
        print("Chromium", browser.version)
        for size in (1158, 893):
            check(browser, args.root, args.out, size)
        browser.close()
