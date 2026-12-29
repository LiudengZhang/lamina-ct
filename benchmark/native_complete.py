"""Exercise all three bundled editors offline, then verify 14 meshes in VC3D."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from playwright.sync_api import sync_playwright

from benchmark.native_readback import run
from benchmark.partial_check import exported


def edit(browser, kits, work, size):
    name = f"gap_{size}" if size else "PHerc0814"
    html = work / (name + ".html" if size else "Lamina_PHerc0814.html")
    with ZipFile(kits / (name + ".zip")) as z:
        html.write_bytes(z.read(html.name))
    errors = []
    page = browser.new_page(
        offline=True, accept_downloads=True, viewport={"width": 1320, "height": 1130}
    )
    page.set_default_timeout(10000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: (
            errors.append(r.url) if r.url.startswith(("http:", "https:")) else None
        ),
    )
    page.goto(html.resolve().as_uri())
    files = []

    def click(key):
        page.locator("#" + key).click()

    def save(filename, expected):
        path = work / (filename + ".zip")
        review, xyz = exported(page, path)
        assert not errors, errors
        assert [s["shift"] for s in review["sites"]] == expected
        indices = review.get("open_indices", [])
        np.testing.assert_array_equal(np.flatnonzero((xyz == -1).all(-1)), indices)
        files.append(path)
        return indices

    if not size:
        click("reveal")
        assert save("worked", [-2.5, -3.5, -7, 3, 1]) == []
    else:
        click("showTexture")
        click("site0")
        page.locator("#slider").press("ArrowRight")
        assert save(f"mark_{size}", [0.5, None, None, None, None]) == []
        click("undo")
        marks = [None] * 5
        if size == 1158:
            click("cutWeak")
        else:
            click("site1")
            page.locator("#slider").press("ArrowRight")
            marks[1] = 0.5
            page.locator('[data-mode="cut"]').click()
            box = page.locator("#topview")
            box.scroll_into_view_if_needed()
            # Replay the 46-vertex stroke in grid cells, independent of screen DPI.
            for rc in ((36, 28), (36, 29), (37, 29), (37, 30)):
                pt = box.evaluate(
                    """(el,[r,c])=>{
                  const rect=el.getBoundingClientRect(),f=Math.min(rect.width/stride,rect.height/rows);
                  return [rect.left+(rect.width-f*stride)/2+(c*step+.5)*f,
                          rect.top+(rect.height-f*rows)/2+(r*step+.5)*f];
                }""",
                    rc,
                )
                page.mouse.click(*pt)
        left = save(f"partial_{size}", marks)
        assert len(left) == (292 if size == 1158 else 46)
        click("cutAll")
        assert len(save(f"all_open_{size}", [None] * 5)) == size
        click("undo")
        for i, shift in ((1, -4), (4 if size == 1158 else 2, 5)):
            click(f"site{i}")
            page.locator("#slider").evaluate(
                "(el,v)=>{el.value=v;el.dispatchEvent(new Event('input'))}", shift
            )
            marks[i] = shift
        click("opposed")
        assert page.is_checked("#opposed")
        assert save(f"mixed_{size}", marks) == left
    page.close()
    return files


def check(args, work):
    if not __debug__:
        raise RuntimeError("Run without Python optimization so checks remain active")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chrome, headless=True)
        print("Offline Chromium", browser.version)
        files = [
            f
            for size in (None, 893, 1158)
            for f in edit(browser, args.kits, work, size)
        ]
        browser.close()
    assert len(set(files)) == 9
    for size in (893, 1158):
        for kind in ("input", "proposal"):
            run(args.tool, args.kits / f"gap_{size}.zip", f"{kind}_{size}.tifxyz")
    run(args.tool, args.kits / "PHerc0814.zip", "base.tifxyz")
    for path in files:
        print(path.name)
        run(args.tool, path, "proposal.tifxyz")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", default="vc_tifxyz2obj")
    parser.add_argument("--kits", type=Path, default=Path("examples"))
    parser.add_argument("--chrome")
    parser.add_argument(
        "--out", type=Path, help="Keep editors and exports in a fresh directory"
    )
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        check(args, args.out)
    else:
        with TemporaryDirectory() as tmp:
            check(args, Path(tmp))
