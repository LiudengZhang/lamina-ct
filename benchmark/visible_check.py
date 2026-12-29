"""Replay ten local CT edits in a browser and compare the actual exported meshes."""

import argparse
import io
import itertools
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from playwright.sync_api import sync_playwright

from benchmark.match_demo import KITS
from benchmark.partial_check import exported
from benchmark.refresh_editors import read_data
from benchmark.visible_demo import HTML, KIT, errors, layout, simulate
from lamina import cli, merge


def check(browser, kit, out, tmp):
    with ZipFile(kit) as z, np.load(io.BytesIO(z.read("reference.npz"))) as arrays:
        ref = dict(arrays)
    initial = errors(ref, ref["Q"])
    page = browser.new_page(
        offline=True, accept_downloads=True, viewport={"width": 1320, "height": 1130}
    )
    problems = []
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on(
        "request",
        lambda r: (
            problems.append(r.url)
            if r.url.startswith(("http://", "https://"))
            else None
        ),
    )
    page.set_default_timeout(12000)
    for label, archive, filename in [
        ("original", KITS / "depth_w057.zip", "w057.html"),
        ("relocated", kit, HTML),
    ]:
        html = tmp / filename
        with ZipFile(archive) as z:
            html.write_bytes(z.read(filename))
        data = read_data(html.read_bytes())
        ids = layout(data, ref["signal"])
        r, c = data["offset"]
        inp = tmp / (label + ".tifxyz")
        xyz = np.full((r + data["h"], c + data["w"], 3), -1, "f4")
        xyz[r:, c:] = ref["Q"]
        cli._write(inp, xyz, {"scale": data["scale"]}, None)
        page.goto(html.as_uri())
        node = page.locator
        for i, delta in enumerate([(0, 0), *itertools.product((-1, 1), repeat=2)]):
            node("#reset").click()
            values, expected = simulate(data, ref, ids, delta)
            if label == "relocated" and i == 0:
                node("#reveal").click()
            else:
                for site, d in zip(ids, values, strict=True):
                    node(f"#site{site}").click()
                    assert node("#darkBox").is_hidden()
                    node("#slider").evaluate(
                        "(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",
                        d,
                    )
            assert not node("#darkBox").is_visible()
            patch = out / f"{label}_{i}.zip"
            record, actual = exported(page, patch)
            expected_marks = [None] * len(data["sites"])
            for site, d in zip(ids, values, strict=True):
                expected_marks[site] = d
            assert [m["shift"] for m in record["sites"]] == expected_marks
            np.testing.assert_array_equal(actual, expected)
            merged = tmp / f"{label}_{i}.tifxyz"
            merge.merge(inp, html, patch, merged)
            np.testing.assert_array_equal(cli._sheet(merged)[0][r:, c:], actual)
            mask = errors(ref, actual)
            print(
                label,
                delta,
                "remaining",
                mask.sum(),
                "added",
                (mask & ~initial).sum(),
                flush=True,
            )
        assert not problems, problems
    page.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kit", type=Path, default=KIT)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--chromium", type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path=args.chromium)
        print("Chromium", browser.version, flush=True)
        check(browser, args.kit, args.out, Path(tmp))
        browser.close()


if __name__ == "__main__":
    main()
