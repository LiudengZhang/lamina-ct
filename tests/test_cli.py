"""I/O and isolation checks. These fixtures are not performance benchmarks."""

import json

import numpy as np
import pytest
import tifffile as tif
import zarr
from PIL import Image

from lamina import cli


@pytest.fixture
def local(tmp_path):
    sheet, volume = tmp_path / "s.tifxyz", tmp_path / "ct.zarr" / "0"
    sheet.mkdir()
    rows, cols = np.mgrid[:9, :9]
    xyz = np.stack((105 + cols * 3, 206 + rows * 3, rows * 0 + 350), -1).astype("f4")
    known = (rows > 0) & (rows < 4)
    solve = (rows >= 4) & (rows < 8)
    xyz[solve] = 999  # Deliberately invalid target geometry.
    for i, a in enumerate("xyz"):
        tif.imwrite(sheet / f"{a}.tif", xyz[..., i])
    tif.imwrite(sheet / "mask.tif", np.uint8(~solve) * 255)
    (sheet / "meta.json").write_text(
        json.dumps({"scale": [1 / 3, 1 / 3], "format": "tifxyz"})
    )
    for name, m in [("known", known), ("solve", solve)]:
        Image.fromarray(np.uint8(m) * 255).save(tmp_path / f"{name}.png")
    ct = zarr.open_array(
        str(volume), mode="w", shape=(100, 40, 35), chunks=(50, 20, 35), dtype="u1"
    )
    ct[:] = np.broadcast_to(
        (120 + 50 * np.cos(np.arange(100)[:, None, None] / 2)).astype("u1"), ct.shape
    )
    args = [
        "--sheet",
        str(sheet),
        "--volume",
        str(volume),
        "--origin",
        "100",
        "200",
        "300",
        "--known",
        str(tmp_path / "known.png"),
        "--solve",
        str(tmp_path / "solve.png"),
        "--out",
        str(tmp_path / "out.tifxyz"),
    ]
    return args, xyz, known, solve


def test_command(local, tmp_path):
    args, xyz, _, solve = local
    cli.main(args)
    out = tmp_path / "out.tifxyz"
    result = np.stack([tif.imread(out / f"{a}.tif") for a in "xyz"], -1)
    np.testing.assert_array_equal(result[~solve], xyz[~solve])
    assert np.isfinite(result).all() and np.all(result[solve] < 400)
    assert np.all(tif.imread(out / "mask.tif") == 255)
    meta = json.loads((out / "meta.json").read_text())
    assert meta["scale"] == [1 / 3, 1 / 3]
    np.testing.assert_allclose(meta["bbox"], [result.min((0, 1)), result.max((0, 1))])
    with pytest.raises(SystemExit):
        cli.main(args)  # No overwrite.


def test_pin_and_isolation(local, tmp_path, monkeypatch):
    args, xyz, approved, area = local
    pins = tmp_path / "pins.csv"
    pins.write_text("row,col,x,y,z\n4,3,114.5,218,350\n")

    def check(seed, known, solve, volume, origin):
        assert known[4, 3] and not solve[4, 3] and known.sum() == approved.sum() + 1
        assert np.all(seed[~known] == -1)
        assert np.array_equal(seed[approved], xyz[approved])
        assert np.array_equal(origin, (100, 200, 300))
        assert volume.shape == (100, 40, 35)
        return np.broadcast_to([112, 201, 350], seed.shape)

    monkeypatch.setattr(cli, "trace", check)
    cli.main(args + ["--pins", str(pins)])
    x = tif.imread(tmp_path / "out.tifxyz/x.tif")
    assert x[4, 3] == 114.5
    np.testing.assert_array_equal(x[~area], xyz[~area, 0])


@pytest.mark.parametrize(
    "line",
    [
        "-1,2,110,220,340",
        "3,2,110,220,340",
        "4,2,NaN,220,340",
        "4,2,110,220,390\n4,2,110,220,391",
    ],
)
def test_bad_pins(local, tmp_path, line):
    pins = tmp_path / "pins.csv"
    pins.write_text("row,col,x,y,z\n" + line + "\n")
    with pytest.raises(SystemExit):
        cli.main(local[0] + ["--pins", str(pins)])
    assert not (tmp_path / "out.tifxyz").exists()


def test_reject_invalid_inputs(local, tmp_path):
    args = local[0]
    for extra in (
        ["--solve", str(tmp_path / "known.png")],
        ["--origin", "0", "0", "0"],
        ["--out", str(tmp_path / "s.tifxyz/sub")],
    ):
        with pytest.raises(SystemExit):
            cli.main(args + extra)
    assert not (tmp_path / "out.tifxyz").exists()


def test_pyramid_and_hidden_coordinates(local, tmp_path):
    args, xyz, known, target = local
    cli.main(args)
    match = np.stack(
        [tif.imread(tmp_path / "out.tifxyz" / f"{a}.tif") for a in "xyz"], -1
    )
    raw = xyz * 4 + 1.5
    raw[target] = -1
    for i, a in enumerate("xyz"):
        tif.imwrite(tmp_path / "s.tifxyz" / f"{a}.tif", raw[..., i])
    args[-1] = str(tmp_path / "pyramid.tifxyz")
    cli.main(args + ["--level", "2"])
    scaled = np.stack(
        [tif.imread(tmp_path / "pyramid.tifxyz" / f"{a}.tif") for a in "xyz"], -1
    )
    np.testing.assert_array_equal(scaled[~target], raw[~target])
    np.testing.assert_allclose(scaled[target], match[target] * 4 + 1.5, atol=0.0002)
