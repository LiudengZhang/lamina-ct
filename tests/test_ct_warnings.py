"""Warnings must not suppress fills or change coordinates on either CLI."""

import json

import numpy as np
import pytest
import zarr

from lamina import cli, extend, repair


def fixture_args(tmp_path, edge):
    row, col = np.indices((80, 104), dtype="f4")
    xyz = np.stack((col * 5 + 5, row * 5 + 5, row * 0 + 49), -1)
    if edge:
        xyz[~((row >= 20) & (row < 60) & (col >= 4) & (col < 44))] = -1
    else:
        xyz[20:60, 44:84] = -1
    sheet = tmp_path / "input.tifxyz"
    cli._write(sheet, xyz, {"scale": [0.2, 0.2]}, None)
    args = ["--sheet", str(sheet), "--at", "20", "44"]
    if edge:
        args.extend(["--direction", "right", "--strip", "40", "--size", "40"])
    return args


@pytest.mark.parametrize("edge", [False, True], ids=["repair", "extend"])
@pytest.mark.parametrize("scene", ["zero", "target_dark", "half", "normal"])
def test_write_warning(tmp_path, edge, scene, capsys, monkeypatch):
    path = tmp_path / "scan.zarr"
    scan = zarr.open_array(
        str(path), mode="w", shape=(100, 420, 530), chunks=(25, 140, 265), dtype="u1"
    )
    scan[:] = 0
    if scene != "zero":
        scan[48:51] = 150
        if scene != "normal":
            start = 325 if scene == "half" else 225
            scan[:, 105:305, start:425] = 0
    args = fixture_args(tmp_path, edge) + ["--volume", str(path)]
    run = extend.main if edge else repair.main
    dest = tmp_path / "output"
    run(args + ["--out", str(dest)])
    msg = capsys.readouterr().out
    assert ("first 20 cells" in msg) == edge
    assert ("CT warning" in msg) == (scene != "normal")
    if scene == "zero":
        assert "No CT signal" in msg and "1600/1600 all-zero" in msg
        assert "row 20, column 44" in msg
        if not edge:
            page = tmp_path / "check.html"
            run(args + ["--review", str(page)])
            text = capsys.readouterr().out
            assert "CT path, level and --origin" in text and "weak area: 0/" not in text
            data = json.JSONDecoder().raw_decode(
                page.read_text().split("const data=", 1)[1]
            )[0]
            assert data["support"]["no_signal"] is True
    elif scene != "normal":
        count = 800 if scene == "half" else 1600
        assert f"Largest weak region spans {count} vertices" in msg
        assert "Inspect row 39, column " in msg
    xyz = cli._sheet(dest)[0]
    assert (xyz[20:60, 44:84] > 0).all()
    # Repeat the same fit with the extra CT read disabled.
    monkeypatch.setattr(cli, "support", lambda *args: {"flagged": False})
    control = tmp_path / "control"
    run(args + ["--out", str(control)])
    assert xyz.tobytes() == cli._sheet(control)[0].tobytes()


@pytest.mark.parametrize(
    "kind,expected",
    [("missing", "does not exist"), ("v3", "Only Zarr v2"), ("group", "scan.zarr/0")],
)
def test_volume_errors(tmp_path, kind, expected, capsys):
    path = tmp_path / "scan.zarr"
    if kind == "group":
        zarr.open_group(str(path), mode="w")
    if kind == "v3":
        path.mkdir()
        (path / "zarr.json").write_text('{"zarr_format": 3, "node_type": "array"}')
    dest = tmp_path / "output"
    with pytest.raises(SystemExit) as exc:
        repair.main(
            fixture_args(tmp_path, False) + ["--volume", str(path), "--out", str(dest)]
        )
    assert exc.value.code == 2 and expected in capsys.readouterr().err
    assert not dest.exists()
    assert path.exists() == (kind != "missing")
