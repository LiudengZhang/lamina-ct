"""Offline smoke test for generated PHerc0814 editors. Optional dependency: Playwright."""

import argparse
import json
import tempfile
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright

from lamina import cli, merge


def check(browser, root, size, work, capture):
    path = root / f"gap_{size}.html"
    errors = []
    page = browser.new_page(
        viewport={"width": 1320, "height": 1070}, accept_downloads=True, offline=True
    )
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: (
            errors.append(r.url) if r.url.startswith(("http://", "https://")) else None
        ),
    )
    page.goto(path.resolve().as_uri())
    page.set_default_timeout(5000)
    assert not errors, errors
    assert page.locator("#xybox").is_visible()
    assert page.locator("#frames").get_attribute("max") == "16"
    page.locator("#showBase").check()
    if capture:
        page.screenshot(path=str(capture / f"preview_{size}.png"), full_page=True)

    def frame():
        return page.locator("#xycanvas").evaluate("c=>c.toDataURL()")

    before = frame()
    page.locator("#showNew").uncheck()
    assert before != frame()
    page.locator("#showNew").check()
    assert before == frame()
    page.locator("#nextZ").click()
    assert before != frame()
    page.locator("#prevZ").click()
    assert before == frame()
    page.locator("#showTexture").click()
    assert page.locator("#surfacetab").is_visible()
    page.locator("#site0").click()
    page.locator("#slider").press("ArrowRight")
    assert page.locator("#depth").inner_text() == "+0.50 vox"
    page.locator("#showXY").click()
    page.locator("#assessment summary").click()
    page.locator("#decision").select_option(label="Leave open or uncertain")
    page.locator("#reasonCode").select_option(label="CT is inconclusive")
    with page.expect_download() as event:
        page.locator("#noteSave").click()
    note = json.loads(Path(event.value.path()).read_text())
    assert note["decision"] == "Leave open or uncertain" and note["marked_sites"] == 1
    with page.expect_download() as event:
        page.locator("#save").click()
    edits = work / f"edits_{size}.zip"
    event.value.save_as(edits)
    if capture:
        event.value.save_as(capture / f"mark_{size}.zip")
    base = root / f"gap_{size}.tifxyz"
    out = work / f"new_{size}.tifxyz"
    merge.merge(base, path, edits, out)
    inp = cli._sheet(base)[0]
    result = cli._sheet(out)[0]
    original = cli._sheet(root / "meshes" / "PHerc0814_20250929040153.tifxyz")[0]
    target = np.any(original != inp, axis=-1)
    assert target.sum() == size and np.array_equal(inp[~target], result[~target])
    assert np.any(inp[target] != result[target])
    page.locator("#undo").click()
    assert before == frame()
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert not errors, errors
    page.close()
    print(
        size,
        "XY controls, half-voxel edit, local note, ZIP, merge, undo, mobile width OK",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--capture", type=Path)
    args = ap.parse_args()
    if args.capture:
        args.capture.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as d:
        browser = pw.chromium.launch(executable_path=args.chrome, headless=True)
        print("Chromium", browser.version)
        for n in (1158, 893):
            check(browser, args.root, n, Path(d), args.capture)
        browser.close()
