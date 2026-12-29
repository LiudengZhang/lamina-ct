"""Check the shipped examples offline, including timed and untimed notes."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


def check(browser, kits, size, work, capture):
    path = work / f"gap_{size}.html"
    with ZipFile(kits / f"gap_{size}.zip") as z:
        path.write_bytes(z.read(path.name))
    page = browser.new_page(
        viewport={"width": 1320, "height": 1100}, offline=True, accept_downloads=True
    )
    page.set_default_timeout(9000)
    errors = []
    page.on("pageerror", lambda e: errors.append(e.stack or str(e)))
    page.on(
        "request",
        lambda r: (
            errors.append(r.url) if r.url.startswith(("http:", "https:")) else None
        ),
    )
    page.goto(path.as_uri())

    def click(key):
        page.locator("#" + key).click()

    def download(key):
        with page.expect_download() as event:
            click(key)
        return Path(event.value.path()).read_bytes()

    def inspect(rc):
        point = page.locator("#topview")
        point.scroll_into_view_if_needed()
        x, y = point.evaluate(
            """(el, [r,c])=>{
          const rect=el.getBoundingClientRect(),f=Math.min(rect.width/stride,rect.height/rows);
          return [rect.left+(rect.width-f*stride)/2+(c*step+.5)*f,
                  rect.top+(rect.height-f*rows)/2+(r*step+.5)*f]
        }""",
            rc,
        )
        page.mouse.click(x, y)
        assert page.evaluate("probeIndex") == rc[0] * page.evaluate("w") + rc[1]

    pristine = download("save")
    page.locator("#assessment summary").click()
    page.select_option("#decision", label="Leave open or uncertain")
    assert "timing" not in json.loads(download("noteSave"))
    click("timeToggle")
    if size == 1158:
        click("inspectWeak")
        assert page.evaluate("probeIndex===info.focus[0]*w+info.focus[1]")
        assert page.is_enabled("#probeXY")
        if capture:
            page.locator(".grid").screenshot(path=str(capture / "probe.png"))
    else:
        click("showTexture")
        click("probe")
    inspect(page.evaluate("stack.rc"))
    assert not page.is_enabled("#slider")
    click("a")
    click("b")
    assert page.evaluate("moves.every(v=>v===null)")
    click("probeXY")
    assert page.evaluate("Number($('frames').value)===stack.frame")
    assert "Cyan ring" in page.inner_text("#xyinfo")
    click("nextZ")
    assert "Cyan ring" not in page.inner_text("#xyinfo")
    click("showTexture")
    outside = page.evaluate("""()=>{
      const i=grid.findIndex((v,j)=>v===2&&!voxelAt(stack,data.zoom,updated.slice(3*j,3*j+3)));
      return [Math.floor(i/w),i%w];
    }""")
    inspect(outside)
    assert not page.is_enabled("#probeXY")
    assert "Outside" in page.inner_text("#probeText")
    assert pristine == download("save")
    click("probeEnd")
    click("hold")
    click("undo")
    click("timeToggle")
    note = json.loads(download("noteSave"))
    t = note["timing"]
    assert t["elapsed_ms"] > 0 and not t["running"]
    assert t["patch_download_requests"] == 1 and t["depth_changes"] == t["undo"] == 1
    assert t["probes"] == (3 if size == 1158 else 2) and t["distinct_xy_frames"] == 2
    assert note["marked_sites"] == 0 and note["left_open"] == 0
    assert not errors, errors
    assert pristine == download("save")
    # A second probe for the greatest local disagreement uses the original fit.
    click("peak")
    rc = [141, 1205] if size == 893 else [475, 1346]
    assert (
        page.evaluate("coord(probeIndex).reverse().map((v,i)=>v+data.offset[i])") == rc
    )
    assert page.is_visible("#peakNote") and not page.is_enabled("#slider")
    with_rim = page.evaluate("$('a').toDataURL()")
    click("rimLine")
    assert with_rim != page.evaluate("$('a').toDataURL()")
    click("rimLine")
    if capture and size == 893:
        page.locator(".grid").screenshot(path=str(capture / "disagreement.png"))
    assert download("save") == pristine
    click("probeEnd")
    # Introduce a deliberate discrepancy. Inspecting an alternative must
    # leave the mark record and exported mesh completely unchanged.
    for i, value in enumerate((12, 0, 0, 0, 0)):
        click(f"site{i}")
        page.locator("#slider").evaluate(
            "(el,v)=>{el.value=v;el.dispatchEvent(new Event('input'))}", value
        )
    assert page.evaluate("flagged") == 0
    click("verify")
    pinned = download("save")
    before = page.evaluate("$('a').toDataURL()")
    click("without")
    assert "Green is still the export" in page.inner_text("#impact")
    assert page.evaluate("comparison.every(v=>v===0)&&moves[0]===12")
    assert before != page.evaluate("$('a').toDataURL()")
    assert download("save") == pinned
    if capture and size == 893:
        page.locator(".grid .card").last.screenshot(
            path=str(capture / "omit_preview.png")
        )
    click("unset")
    assert page.evaluate("flagged===null&&comparison===null&&!$('without').checked")
    click("undo")
    assert pinned == download("save") and not page.is_checked("#without")
    click("site0")
    page.locator("#slider").evaluate(
        "el=>{el.value=7.5;el.dispatchEvent(new Event('input'))}"
    )
    assert page.evaluate("suspect(moves)===null&&flagged===0")
    assert page.locator("#conflict").get_attribute("data-kind") == "hint"
    assert "Optional check" in page.inner_text("#reason")
    mild = download("save")
    click("without")
    assert download("save") == mild
    click("undo")
    assert page.locator("#conflict").get_attribute("data-kind") == "warning"
    assert pinned == download("save")
    assert not errors, errors
    page.set_viewport_size({"width": 375, "height": 840})
    click("probe")
    inspect(page.evaluate("stack.rc"))
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    page.close()
    print(
        f"{size} vertices. Probe and undo preserved ZIP bytes. XY bounds, timer, offline and mobile checks passed."
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kits", type=Path, default=Path("examples"))
    ap.add_argument("--chrome")
    ap.add_argument("--capture", type=Path)
    args = ap.parse_args()
    if args.capture:
        args.capture.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path=args.chrome, headless=True)
        print("Chromium", browser.version)
        for size in (1158, 893):
            check(browser, args.kits, size, Path(tmp), args.capture)
        browser.close()
