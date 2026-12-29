"""Compare ten independent single-depth edits with actual offline browser exports."""

import argparse
import csv
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from playwright.sync_api import sync_playwright

from lamina import cli, merge

from .match_demo import CASES, KITS, measure
from .match_visibility import REFERENCE
from .partial_check import exported
from .refresh_editors import read_data


def check(browser, key, root):
    with ZipFile(KITS / f"depth_{key}.zip") as kit:
        html = root / (key + ".html")
        html.write_bytes(kit.read(html.name))
        with np.load(io.BytesIO(kit.read("reference.npz"))) as z:
            start, target = z["Q"], z["S"]
    data = read_data(html.read_bytes())
    y, x = data["offset"]
    q = np.full((y + data["h"], x + data["w"], 3), -1, dtype="f4")
    q[y:, x:] = start
    base = root / (key + ".tifxyz")
    cli._write(base, q, {"scale": data["scale"]}, None)
    page = browser.new_page(offline=True, accept_downloads=True, locale="en-US")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: (
            errors.append(r.url) if r.url.startswith(("http://", "https://")) else None
        ),
    )
    page.set_default_timeout(8000)
    page.goto(html.as_uri())
    node = page.locator
    if key == "w057":
        node("#litSite").click()
        assert node("#slider").is_disabled()
        assert node("#count").inner_text().startswith("0 /")
        node("#probeEnd").click()
    with REFERENCE.open() as f:
        rows = [row for row in csv.DictReader(f) if row["case"] == CASES[key]]
    assert len(rows) == 5
    for row in rows:
        j = int(row["site"]) - 1
        node("#reset").click()
        node("#site" + str(j)).click()
        assert node("#oneEffect").is_hidden()
        assert node("#darkBox").is_visible() == (row["start_all_black"] == "True")
        node("#slider").evaluate(
            """(el,d)=>{el.value=d; el.dispatchEvent(new Event('input',{bubbles:true}));}""",
            float(row["depth_vox"]),
        )
        assert node("#darkBox").is_visible() == (row["mark_all_black"] == "True")
        path = root / f"{key}-{j + 1}.zip"
        record, xyz = exported(page, path)
        assert record["sites"][j]["shift"] == float(row["depth_vox"])
        assert sum(s["shift"] is not None for s in record["sites"]) == 1
        counts = measure(key, path)
        assert all(counts[k] == int(row[k]) for k in counts)
        other = target.copy()
        r, c = record["sites"][j]["row"], record["sites"][j]["col"]
        y, x = record["origin_rc"]
        other[r - y, c - x] = False
        dist = np.linalg.norm(xyz[other].astype(float) - start[other], axis=-1)
        # UI counts shifts before float32 rounding in the downloaded coordinates.
        moved = int(
            node("#oneEffect")
            .inner_text()
            .split("moves ")[1]
            .split()[0]
            .replace(",", "")
        )
        assert int((dist > 2.002).sum()) <= moved <= int((dist > 1.998).sum())
        node("#taper").check()
        localpath = root / f"{key}-{j + 1}-limited.zip"
        note, limited = exported(page, localpath)
        assert note["strategy"] == "local20-v1"
        assert note["sites"] == record["sites"]
        assert note["panel_id"] == "local20-v1/" + record["panel_id"]
        actual = root / f"{key}-{j + 1}.tifxyz"
        merge.merge(base, html, localpath, actual)
        np.testing.assert_array_equal(cli._sheet(actual)[0][y:, x:], limited)
        np.testing.assert_array_equal(limited[~other], xyz[~other])
        narrower = measure(key, localpath)
        if j == 0:
            assert narrower["after"] == {"w057": 472, "w058": 574}[key]
            node("#site1").click()
            node("#hold").click()
            assert not node("#taper").is_checked() and node("#oneMark").is_hidden()
            node("#undo").click()
            assert node("#taper").is_checked()
        node("#undo").click()
        assert not node("#taper").is_checked()
        print(
            key,
            j + 1,
            "dark",
            row["mark_all_black"],
            "shifted",
            moved,
            "remaining",
            counts["after"],
            "limited",
            narrower["after"],
            flush=True,
        )
    assert not errors, errors
    page.close()


def field_check(browser, root, td, out):
    """Apply a controlled depth on two existing PHerc0814 gaps with no reference."""
    out.mkdir(parents=True, exist_ok=False)
    for size in (893, 1158):
        page = browser.new_page(offline=True, accept_downloads=True)
        html = root / f"gap_{size}.html"
        src = root / "meshes/PHerc0814_20250929040153.tifxyz"
        base = root / f"gap_{size}.tifxyz"
        page.goto(html.resolve().as_uri())
        page.locator("#site0").click()
        page.locator("#slider").evaluate(
            "(el)=>{el.value=6; el.dispatchEvent(new Event('input',{bubbles:true}));}"
        )
        page.locator("#taper").check()
        patch = out / f"edited_{size}.zip"
        notice, xyz = exported(page, patch)
        assert notice["strategy"] == "local20-v1"
        r, c = notice["origin_rc"]
        h, w = xyz.shape[:2]
        for i, source in enumerate([src, base]):
            dest = Path(td) / f"merged_{size}_{i}.tifxyz"
            merge.merge(source, html, patch, dest, source=i == 0)
            fit = cli._sheet(dest)[0]
            orig = cli._sheet(source)[0]
            np.testing.assert_array_equal(xyz, fit[r : r + h, c : c + w])
            fit[r : r + h, c : c + w] = orig[r : r + h, c : c + w]
            np.testing.assert_array_equal(fit, orig)
        print(
            size,
            page.locator("#oneEffect").inner_text(),
            "both full-sheet writes exact",
            flush=True,
        )
        page.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chromium", type=Path)
    ap.add_argument(
        "--field", type=Path, help="Check both existing PHerc0814 holes instead"
    )
    ap.add_argument("--out", type=Path, help="New folder for field test exports")
    args = ap.parse_args()
    if bool(args.field) != bool(args.out):
        ap.error("Use --field and --out together")
    with sync_playwright() as p, TemporaryDirectory() as tmp:
        browser = p.chromium.launch(executable_path=args.chromium)
        if args.field:
            field_check(browser, args.field, tmp, args.out)
        else:
            for key in CASES:
                check(browser, key, Path(tmp))
        browser.close()


if __name__ == "__main__":
    main()
