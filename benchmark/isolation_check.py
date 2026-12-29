"""Replay straight exclusions across two PHerc0814 gaps in Chromium offline.

Each split removes one row or column of target vertices, then compares the
effect of an eight-voxel mark on the far side. The output ZIPs can also be
passed to benchmark/native_readback.py. These are controlled editing trials.
Neither the exclusion nor the shifts represent a verified physical tear.
"""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from playwright.sync_api import sync_playwright

from benchmark.partial_check import exported
from lamina import cli, merge


def roundtrip(
    page, folder, tag, size, html, src, base, source_xyz, target, patch0, kept
):
    """Check both full-sheet import modes against the actual browser download."""
    archive = folder / f"{tag}_{size}.zip"
    note, patch = exported(page, archive)
    prefix = "partial-v1/isolated-v1/"
    if page.is_checked("#opposed"):
        assert note["strategy"] == "opposed-v1"
        prefix += "opposed-v1/"
    assert note["panel_id"] == prefix + page.evaluate("data.id")
    assert note["isolated"] is True
    left = target & ~kept
    np.testing.assert_array_equal(np.flatnonzero(left), note["open_indices"])
    np.testing.assert_array_equal(patch[left], -1)
    np.testing.assert_array_equal(patch[~target], patch0[~target])
    preview = np.array(page.evaluate("Array.from(updated)")).reshape(patch.shape)
    np.testing.assert_array_equal(patch[kept], preview[kept].astype("f4"))
    r, c = note["origin_rc"]
    h, w = target.shape
    expected = source_xyz.copy()
    expected[r : r + h, c : c + w][target] = patch[target]
    with TemporaryDirectory() as tmp:
        for origin in (src, base):
            dest = Path(tmp) / ("from_" + origin.name)
            merge.merge(origin, html, archive, dest, source=origin == src)
            np.testing.assert_array_equal(cli._sheet(dest)[0], expected)
    return patch


def split(page, axis, size, export, capture=None):
    """Exercise one median split through the same code as the exclusion brush."""
    label = ("row", "col")[axis]

    def click(name):
        page.locator("#" + name).click()

    def field():
        return np.array(page.evaluate("Array.from(field)")).reshape(grid.shape)

    def mark(i, value):
        click(f"site{i}")
        assert page.is_enabled("#slider")
        page.locator("#slider").evaluate(
            "(el,v)=>{el.value=v;el.dispatchEvent(new Event('input'))}", value
        )
        assert page.evaluate("moves")[i] == value
        np.testing.assert_allclose(field()[tuple(sites[i])], value, rtol=0, atol=1e-8)

    click("showTexture")
    grid = np.array(page.evaluate("Array.from(grid)")).reshape(page.evaluate("[h,w]"))
    sites = np.array(page.evaluate("sites"))
    target = grid == 2
    assert target.sum() == size and not page.is_visible("#isolated")
    coordinate = np.indices(grid.shape)[axis]
    cut = int(np.median(coordinate[target]))
    line = np.flatnonzero(target & (coordinate == cut))
    page.evaluate("ids=>changeCut(ids,true)", line.tolist())
    kept = np.array(page.evaluate("Array.from(visible)")).reshape(grid.shape) == 2
    assert not (kept & (coordinate == cut)).any()
    assert page.is_visible("#isolated") and not page.is_checked("#isolated")
    assert not field().any()
    click("isolated")
    assert not field().any()  # Idle isolation cannot move a single vertex.
    click("undo")
    assert not page.is_checked("#isolated") and not field().any()

    ids = [i for i, rc in enumerate(sites) if kept[tuple(rc)]]
    first = ids[0]
    side = np.sign(sites[first, axis] - cut)
    near = kept & ((coordinate - cut) * side > 0)
    far = kept & ((coordinate - cut) * side < 0)
    assert near.any() and far.any()
    same = next(i for i in ids[1:] if near[tuple(sites[i])])
    other = next(i for i in ids[1:] if far[tuple(sites[i])])
    mark(first, 8)
    global_field = field()
    before = abs(global_field[far])
    assert before.max() > 0
    if capture:
        page.locator(".grid").screenshot(path=str(capture / "before.png"))
    click("isolated")
    if capture:
        page.locator(".grid").screenshot(path=str(capture / "after.png"))
    local = field()
    assert not local[far].any()
    np.testing.assert_allclose(local[tuple(sites[first])], 8, rtol=0, atol=1e-8)
    click("undo")
    assert not page.is_checked("#isolated")
    np.testing.assert_array_equal(field(), global_field)
    click("isolated")
    np.testing.assert_array_equal(field(), local)
    export(label, kept, far)

    # Opposing moves on the same side must not reach the idle side. A third
    # mark on that idle side must leave the first two marks' region untouched.
    mark(same, -5)
    standard = field()
    assert not standard[far].any()
    click("opposed")
    mixed = field()
    assert not mixed[far].any()
    assert np.max(abs(mixed[near] - standard[near])) > 0.01
    export(label + "_opposed", kept, far)
    mark(other, 2.5)
    both = field()
    np.testing.assert_array_equal(both[near], mixed[near])
    mark(first, 4)
    np.testing.assert_array_equal(field()[far], both[far])
    click("undo")
    np.testing.assert_array_equal(field(), both)
    click("undo")
    np.testing.assert_array_equal(field(), mixed)
    click("clearCuts")
    assert page.evaluate("omitted.length") == 0 and not page.is_visible("#isolated")
    assert not page.is_checked("#isolated")
    np.testing.assert_array_equal(
        field().ravel(), page.evaluate("Array.from(opposedResponse(moves))")
    )
    click("undo")
    assert page.is_checked("#isolated") and page.is_checked("#opposed")
    np.testing.assert_array_equal(field(), mixed)
    origin = int(page.evaluate("data.offset")[axis])
    print(
        f"{size} {label} {origin + cut} | site {first + 1} +8 | "
        f"{size - int(kept.sum())} open | {int(far.sum())} on far side | "
        f"peak {before.max():.3f} -> 0 voxels | "
        f"{int((before > 2).sum())} -> 0 above two voxels",
        flush=True,
    )


def check(browser, root, folder, size, capture=False):
    src = root / "meshes" / "PHerc0814_20250929040153.tifxyz"
    base = root / f"gap_{size}.tifxyz"
    html = root / f"gap_{size}.html"
    source_xyz = cli._sheet(src)[0]
    initial = cli._sheet(base)[0]
    changed = (source_xyz != initial).any(axis=-1)
    assert changed.sum() == size
    page = browser.new_page(
        offline=True, accept_downloads=True, viewport={"width": 1320, "height": 1130}
    )
    page.set_default_timeout(7500)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: (
            errors.append(r.url) if r.url.startswith(("http:", "https:")) else None
        ),
    )
    page.goto(html.resolve().as_uri())
    r, c = page.evaluate("data.offset")
    h, w = page.evaluate("[h,w]")
    win = np.s_[r : r + h, c : c + w]
    target = changed[win]
    patch0 = initial[win]
    assert target.sum() == size

    def export(tag, kept, far):
        patch = roundtrip(
            page, folder, tag, size, html, src, base, source_xyz, target, patch0, kept
        )
        np.testing.assert_array_equal(patch[far], patch0[far])

    split(page, 0, size, export, folder if capture and size == 893 else None)
    page.reload()
    split(page, 1, size, export)
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--chrome")
    parser.add_argument(
        "--capture",
        action="store_true",
        help="Save before and after views for the 893 row split",
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chrome, headless=True)
        print("Chromium", browser.version)
        for size in (1158, 893):
            check(browser, args.root, args.out, size, args.capture)
        browser.close()
    print("Eight browser exports matched all sixteen full-sheet merges.")
