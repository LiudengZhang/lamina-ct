import re

import numpy as np
import pytest
import zarr

from lamina import bridge_mark as mark
from lamina import cli


def test_dark_location_and_response():
    samples = np.zeros((80, 96, 37), dtype="f4")
    obs = mark.observe(samples)
    assert tuple(obs["sites"][2]) == (-1, -1)
    with pytest.raises(ValueError):
        mark.move(obs, 2, 0)
    samples[:] = 50 + 40 * np.sin(np.arange(37))
    samples[:, 48] = 0
    obs = mark.observe(samples)
    i, j = obs["sites"][2]
    assert i >= 0 and abs(j - 40) == 1
    assert not mark.permitted(obs, 1, 0)
    field = mark.move(obs, 2, 4)
    assert field[i, j] == 4
    assert not field[:, 40].any()
    assert abs(field).sum() < abs(mark.move(obs, 2, 4, bounded=False)).sum()
    for invalid in (-17, 17, np.nan, np.inf):
        with pytest.raises(ValueError):
            mark.move(obs, 2, invalid)


@pytest.mark.parametrize("direction", mark.DIRECTIONS)
def test_view_to_copy(tmp_path, capsys, direction):
    mesh = tmp_path / "mesh"
    ct = tmp_path / "vol"
    view = tmp_path / "view.png"
    output = tmp_path / "copy"
    r, c = np.indices((180, 180))
    xyz = np.stack((c + 1, r + 1, 0 * r + 30), axis=2).astype("f4")
    valid = np.zeros_like(r, bool)
    mark.outward(valid, direction)[50:130, 10:138] = True
    xyz[~valid] = -1
    cli._write(mesh, xyz, {"scale": [1, 1]}, valid.astype("u1") * 255)
    vol = zarr.open_array(
        str(ct), mode="w", shape=(64, 190, 190), chunks=(32, 95, 95), dtype="u1"
    )
    vol[:] = np.broadcast_to(
        (100 + 30 * np.sin(np.arange(64)))[:, None, None], vol.shape
    ).astype("u1")
    args = [
        "--sheet",
        str(mesh),
        "--volume",
        str(ct),
        "--direction",
        direction,
        "--at",
        "50",
        "50",
    ]
    mark.main(args + ["--view", str(view)])
    match = re.search(r"row (\d+) column (\d+). View ID (\w+)", capsys.readouterr().out)
    token = match[3]
    assert view.read_bytes().startswith(b"\x89PNG")
    for key, z in [("wrong", "2"), (token, "18")]:
        with pytest.raises(SystemExit):
            mark.main(args + ["--apply", key, z, "--out", str(output)])
        assert not output.exists()
    mark.main(args + ["--apply", token, "2", "--out", str(output)])
    edited, meta, mask = cli._sheet(output)
    keep = np.ones_like(valid)
    keep[50:130, 50:130] = False
    np.testing.assert_array_equal(edited[keep], xyz[keep])
    np.testing.assert_array_equal(mask, valid * 255)
    np.testing.assert_array_equal(cli._sheet(mesh)[0], xyz)
    assert meta["lamina_bridge_mark"]["view"] == token
    assert edited[int(match[1]), int(match[2]), 2] == 28
    with pytest.raises(SystemExit):
        mark.main(args + ["--view", str(view)])
