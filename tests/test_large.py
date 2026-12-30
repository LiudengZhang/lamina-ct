"""Bounded reads, exact mask isolation, and opt-in large-hole repair."""

import numpy as np
import pytest
import zarr

from benchmark.large_cases import load
from benchmark.large_replay import inputs
from lamina import cli, fast, flow, polish, repair, tiles
from lamina.window import Window


def plane(d=200):
    r, c = np.indices((d, d))
    return np.stack([100 + 4 * c, 150 + 4 * r, 180 + r * 0], axis=-1).astype("f4")


def test_enlarged_mask_requires_opt_in_and_full_rim(tmp_path, capsys):
    p = plane()
    p[20:180, 20:180] = -1
    k, s = repair.classify(p, None)
    with pytest.raises(ValueError, match="80"):
        repair.select(p, k, s, (20, 20))
    a, b = repair.select(p, k, s, (20, 20), max_side=160)
    assert a.sum() == 190**2 - 160**2
    np.testing.assert_array_equal(b, s)
    src = tmp_path / "sheet"
    cli._write(src, p, {"scale": [0.2, 0.2]}, None)
    args = ["--sheet", str(src), "--large"]
    repair.main([*args, "--list"])
    assert "1 eligible gap" in capsys.readouterr().out
    repair.main([*args, "--preview", "--at", "20", "20"])
    for extra in [["--review", "a.html"], ["--fast"], ["--half-step"], ["--polish"]]:
        with pytest.raises(SystemExit):
            repair.main([*args, "--at", "20", "20", *extra])
    assert list(tmp_path.iterdir()) == [src]
    p[19, 40, 2] += 100
    with pytest.raises(repair.BrokenRim):
        repair.select(p, k, s, (20, 20), max_side=160)
    p[180, 30] = -1
    with pytest.raises(ValueError, match="160"):
        repair.select(p, *repair.classify(p, None), (20, 20), max_side=160)


def test_approved_coordinates_are_the_only_input():
    k = np.ones((224, 224), bool)
    k[32:-32, 32:-32] = False
    p = plane(224)
    out = inputs(p, k, ~k)
    p[~k] = np.nan
    p[:16] = np.nan
    for other, orig in zip(inputs(p, k, ~k), out, strict=True):
        np.testing.assert_array_equal(other, orig)
    assert (out[0][~out[1]] == -1).all()


def test_spatial_tiles_preserve_voxel_sampling():
    rng = np.random.default_rng(7011)
    ct = rng.integers(0, 256, size=(72, 148, 292), dtype="u1")
    origin = np.array([240, 44, 1234])
    p = rng.uniform([6, 5, 4], [288, 143, 68], size=(170, 3))
    p[:3, 0] = [127.99, 128, 128.01]
    n = rng.normal(size=p.shape)
    n /= np.linalg.norm(n, axis=1)[:, None]
    steps = np.arange(-42, 43)
    reader = Window(ct)
    a = tiles.profiles(reader, origin, p + origin, n, steps)
    b = flow.sample(ct, origin, p + origin, n, steps)
    assert reader.reads > 1
    np.testing.assert_array_equal(a, b)


def test_full_command_matches_dense_solver_and_preserves_input(tmp_path):
    y, x = np.indices((53, 53))
    p = np.stack([20 + 4 * x, 20 + 4 * y, 63 + np.sin(y / 4)], axis=-1).astype("f4")
    src = tmp_path / "input"
    dest = tmp_path / "result"
    z = tmp_path / "ct"
    p[23:30, 23:30] = -1
    cli._write(src, p, {"scale": [0.25, 0.25]}, None)
    vol = np.random.default_rng(36).integers(0, 255, (128, 256, 256), dtype="u1")
    zarr.save(str(z), vol)
    repair.main(
        [
            "--large",
            "--sheet",
            str(src),
            "--at",
            "24",
            "24",
            "--volume",
            str(z),
            "--out",
            str(dest),
        ]
    )
    q = cli._sheet(dest)[0]
    k, s = repair.select(p, *repair.classify(p, None), (24, 24))
    a = fast.trace(p, k, s, vol)
    a[s] = a[s].astype("f4")
    b = polish.refine(a, k, s, vol)
    expected = 0.5 * (a[s] + b[s].astype("f4"))
    np.testing.assert_array_equal(q[s], expected.astype("f4"))
    np.testing.assert_array_equal(q[~s], p[~s])
    np.testing.assert_array_equal(cli._sheet(src)[0], p)


def test_design_and_denominators():
    records = list(load().values())
    matched = [r for r in records if "G" in r]
    assert len(records) == 13 and len(matched) == 9
    assert all(r["case"]["target_cells"] == 25600 for r in records)
    assert [
        sum(r[m]["wrong_sheet"] > 0.10 for r in matched)
        for m in ("G", "S5", "GF4CmedK")
    ] == [3, 5, 0]


def test_large_redo_excludes_the_old_patch_and_preserves_the_rim():
    p = plane()
    k, s = repair.select(
        p, *repair.classify(p, None), (100, 100), redo=160, max_side=160
    )
    assert s.sum() == 25600 and not (k & s).any()
    seed = inputs(p, k, s)
    p[s] = np.array([1, 1, 1])
    known, target = repair.select(
        p, *repair.classify(p, None), (100, 100), redo=160, max_side=160
    )
    for a, b in zip(seed, inputs(p, known, target), strict=True):
        np.testing.assert_array_equal(a, b)


def test_paired_rows_do_not_count_missing_vertices_twice():
    import csv

    from benchmark.large_replay import TABLE

    with TABLE.open(newline="") as f:
        ledger = list(csv.DictReader(f))
    assert len(ledger) == 84
    for name in load():
        case = [r for r in ledger if r["case"] == name]
        local = {r["method"]: r for r in case if r["source"] == "local"}
        assert set(local) == {"V1", "Full", "Large"}
        assert len({r["ct_sha256"] for r in local.values()}) == 1
        for r in local.values():
            assert int(r["bad"]) == int(local["V1"]["bad"]) - int(
                r["fixed_vs_v1"]
            ) + int(r["added_vs_v1"])
            assert 0 <= int(r["missing"]) <= int(r["bad"]) <= 25600
            assert float(r["coverage"]) == round(1 - int(r["missing"]) / 25600, 6)
            assert int(r["bad"]) == round(25600 * float(r["wrong"]))
    matched = [r for r in ledger if r["method"] == "Large" and r["panel"] == "matched"]
    assert len({r["location"] for r in matched}) == 7
    assert len({r["ct_sha256"] for r in matched}) == 7


def test_cross_scroll_windows_are_separate_from_the_small_holes():
    import json

    from benchmark import visible_sites
    from benchmark.large_other import MANIFEST

    other = json.loads(MANIFEST.read_text())
    old = json.loads(visible_sites.MANIFEST.read_text())
    assert other["target"] == 160
    assert len(other["cases"]) == 4
    boxes = [(r["mesh"], *r["origin"], old["extent"]) for r in old["cases"]]
    n = other["extent"]
    for row in other["cases"]:
        r, c = row["origin"]
        for chart, y, x, d in boxes:
            if chart == row["mesh"]:
                assert max(r - y - d, c - x - d, y - r - n, x - c - n) >= other["gap"]
        boxes.append((row["mesh"], r, c, n))


def test_bend_warning_distinguishes_rim_from_target_and_keeps_full_indices(capsys):
    from lamina.bends import cells, warn

    p = plane(3)
    valid = np.ones((3, 3), bool)
    target = np.zeros_like(valid)
    target[0, 0] = True
    assert not len(cells(p, valid))
    # A collapsed edge in the candidate touches the target only.
    p[0, 0] = p[0, 1]
    assert not len(cells(p, valid & ~target))
    assert cells(p, valid, target).tolist() == [[0, 0]]
    warn(p, valid, (698, 958), touching=target)
    text = capsys.readouterr().out
    assert "proposed repair" in text and "row 698, column 958" in text
    p[-1, -1] = p[-1, -2]
    warn(p, valid & ~target, (698, 958))
    assert "fixed rim" in capsys.readouterr().out


def test_bent_valid_rim_prints_a_preview_warning_without_editing(tmp_path, capsys):
    p = plane()
    p[20:180, 20:180] = -1
    p[6, 7] = p[6, 8]
    src = tmp_path / "input"
    cli._write(src, p, {"scale": [0.2, 0.2]}, None)
    repair.main(["--large", "--sheet", str(src), "--at", "60", "60", "--preview"])
    assert "Check fixed rim" in capsys.readouterr().out
    np.testing.assert_array_equal(cli._sheet(src)[0], p)


def test_phase_support_uses_existing_rays_without_moving_them():
    k = np.ones((16, 16), bool)
    k[3:13, 3:13] = False
    rays = np.full((16, 16, 57), 20.0)
    rays[:, :, 26:31] = 160
    rays[4:10, 5:10, 10:-10] = 0
    saved = rays.copy()
    check = tiles.phase_support(rays.reshape(-1, 57), k, ~k)
    assert check["flagged"] and check["black"] == check["largest"] == 30
    assert check["focus"] in ([6, 7], [7, 7])
    np.testing.assert_array_equal(rays, saved)
