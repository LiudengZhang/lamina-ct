"""Run the compact-panel CLI, edit two sites offline and verify the actual export."""

import argparse
import base64
import io
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


def expected(data, moves):
    import numpy as np

    h, w = data["h"], data["w"]

    def field(name, n):
        return np.frombuffer(base64.b64decode(data[name]), "<f8").reshape(h, w, n)

    y, x = np.indices((h, w))
    sites = np.array(data["sites"])
    kernel = field("kernel", len(sites)).copy()
    for i, (r, c) in enumerate(sites):
        kernel[..., i] *= np.exp(-((y - r) ** 2 + (x - c) ** 2) / (2 * 8**2))
    gram = kernel[tuple(sites.T)]
    n = len(moves)
    coeff = np.linalg.solve(gram[:n, :n], moves)
    displacements = kernel[..., :n] @ coeff
    xyz = field("xyz", 3)
    dest = xyz + field("normal", 3) * displacements[..., None]
    return dest.astype("f4"), kernel, gram


def run(out, chromium, tool):
    out.mkdir(parents=True, exist_ok=False)
    kit = Path("examples/visible_w057.zip")
    src, pagefile = out / "visible_w057.html", out / "shorter.html"
    with ZipFile(kit) as z:
        src.write_bytes(z.read("visible_w057.html"))
    moves = [4.0, 5.0]
    subprocess.run(
        [
            sys.executable,
            "-m",
            "lamina.compact",
            "--review",
            str(src),
            "--out",
            str(pagefile),
        ],
        check=True,
    )
    patch = out / "two_marks.zip"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=chromium,
            args=[
                "--disable-gpu",
                "--single-process",
                "--no-zygote",
                "--disable-software-rasterizer",
                "--disable-background-networking",
                "--js-flags=--optimize-for-size",
            ],
        )
        print("Chromium", browser.version, flush=True)
        page = browser.new_page(
            offline=True,
            accept_downloads=True,
            viewport={"width": 900, "height": 710},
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
        page.goto(pagefile.resolve().as_uri())
        node = page.locator
        for site, d in enumerate(moves):
            node(f"#site{site}").click()
            node("#slider").evaluate(
                "(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",
                d,
            )
        with page.expect_download() as event:
            node("#save").click()
        event.value.save_as(patch)
        assert not problems, problems
        page.close()
        browser.close()

    import json

    import numpy as np
    import tifffile

    from benchmark import native_readback
    from benchmark.refresh_editors import read_data
    from benchmark.visible_demo import errors
    from lamina import cli, merge

    with ZipFile(kit) as z, np.load(io.BytesIO(z.read("reference.npz"))) as arrays:
        ref = dict(arrays)
    original = read_data(src.read_bytes())
    compact = read_data(pagefile.read_bytes())
    assert compact["id"] != original["id"]
    assert compact["sites"] == original["sites"]
    assert compact["texture"] == original["texture"]
    want, kernel, gram = expected(original, moves)
    encoded = np.frombuffer(base64.b64decode(compact["kernel"]), "<f8").reshape(
        kernel.shape
    )
    np.testing.assert_allclose(encoded, kernel, atol=1e-12, rtol=1e-12)
    np.testing.assert_allclose(compact["gram"], gram, atol=1e-12, rtol=1e-12)
    print("Independent Gaussian columns and Gram matrix verified")
    print(
        "Changed panel fields",
        sorted(
            k for k in set(original) | set(compact) if original.get(k) != compact.get(k)
        ),
    )
    with ZipFile(patch) as z:
        record = json.loads(z.read("review.json"))
        actual = np.stack(
            [
                tifffile.imread(io.BytesIO(z.read(f"proposal.tifxyz/{a}.tif")))
                for a in "xyz"
            ],
            -1,
        )
    assert [entry["shift"] for entry in record["sites"]] == moves + [None] * 3
    np.testing.assert_array_equal(actual, want)
    print(
        "Manual shifts",
        moves,
        "browser ZIP and independent float32 XYZ identical, no network requests",
    )
    before = errors(ref, ref["Q"])
    after = errors(ref, actual)
    print(
        "Before",
        before.sum(),
        "after",
        after.sum(),
        "fixed",
        (before & ~after).sum(),
        "added",
        (after & ~before).sum(),
    )
    inp, dest, wrong = out / "base.tifxyz", out / "merged.tifxyz", out / "wrong.tifxyz"
    r, c = original["offset"]
    xyz = np.full((r + original["h"], c + original["w"], 3), -1, "f4")
    xyz[r:, c:] = ref["Q"]
    cli._write(inp, xyz, {"scale": original["scale"]}, None)
    merge.merge(inp, pagefile, patch, dest)
    np.testing.assert_array_equal(cli._sheet(inp)[0], xyz)
    xyz[r:, c:] = want
    np.testing.assert_array_equal(cli._sheet(dest)[0], xyz)
    print("Whole copy identical to independent result, input unchanged")
    try:
        merge.merge(inp, src, patch, wrong)
    except ValueError as e:
        assert "another panel" in str(e) and not wrong.exists()
        print("Original HTML rejected compact ZIP before writing", e)
    else:
        raise AssertionError("Original accepted compact export")
    if tool:
        native_readback.run(tool, patch, "proposal.tifxyz")
        native_readback.convert(tool, dest)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--chromium", type=Path)
    p.add_argument("--tool", type=Path)
    args = p.parse_args()
    run(args.out, args.chromium, args.tool)
