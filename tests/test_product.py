"""Exercise the public installation archive and both real review kits offline."""

import hashlib
import io
import json
from zipfile import ZipFile

import numpy as np
import pytest
import tifffile

from benchmark.package_cli import ROOT, package
from benchmark.refresh_editors import read_data
from lamina import cli, example


def test_source_package(tmp_path):
    path = package(tmp_path)
    with ZipFile(path) as z:
        prefix = path.stem + "/"
        assert z.testzip() is None
        for file in ("START.md", "LICENSE", "requirements.txt", "pyproject.toml"):
            assert z.read(prefix + file) == (ROOT / file).read_bytes()
        for file in (ROOT / "lamina").iterdir():
            if file.suffix in (".js", ".py", ".html"):
                assert z.read(prefix + "lamina/" + file.name) == file.read_bytes()
        assert path.stat().st_size < 1_000_000
    with pytest.raises(FileExistsError):
        package(tmp_path)


@pytest.mark.parametrize("size", [893, 1158])
def test_public_example(size, tmp_path, monkeypatch):
    # Pad the public crop to its original grid offset. No full sheet or network.
    panel = tmp_path / "case.html"
    with ZipFile(ROOT / "examples" / f"gap_{size}.zip") as z:
        panel.write_bytes(z.read(f"gap_{size}.html"))
        data = read_data(panel.read_bytes())
        assert example.PANELS[data["id"]] == size
        crop = np.stack(
            [
                tifffile.imread(io.BytesIO(z.read(f"input_{size}.tifxyz/{a}.tif")))
                for a in "xyz"
            ],
            axis=-1,
        )
    r, c = data["offset"]
    xyz = np.pad(crop, ((r, 1), (c, 1), (0, 0)), constant_values=-1)
    base = tmp_path / "source.tifxyz"
    cli._write(base, xyz, {"scale": data["scale"]}, None)
    sites = [{"row": r + y, "col": c + x, "shift": None} for y, x in data["sites"]]
    edits = tmp_path / "edits.zip"
    with ZipFile(edits, "x") as z:
        z.writestr("review.json", json.dumps({"panel_id": data["id"], "sites": sites}))
    dest = tmp_path / "output.tifxyz"
    with pytest.raises(ValueError, match="original full"):
        example.apply(panel, edits, dest, base)
    assert not dest.exists()
    hashes = [
        hashlib.sha256((base / name).read_bytes()).hexdigest()
        for name in ("meta.json", "x.tif", "y.tif", "z.tif")
    ]
    monkeypatch.setitem(example.SOURCE, "sha256", hashes)
    example.apply(panel, edits, dest, base)
    assert np.any(cli._sheet(dest)[0] != xyz, axis=-1).sum() == size
    np.testing.assert_array_equal(cli._sheet(base)[0], xyz)
    with pytest.raises(ValueError, match="new output"):
        example.apply(panel, edits, dest, base)
