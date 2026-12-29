"""Signal-based site relocation preserves the fit, coverage and edit coordinates."""

import base64
import json

import numpy as np
import pytest
import zarr
from PIL import Image

from lamina import cli, merge, panel, repair
from lamina.guidance import plan
from lamina.signal_sites import relocate, support_mask


def patch():
    """Tilted surface with asymmetric padding and an incomplete corner."""
    r, c = np.mgrid[:29, :39]
    domain = np.zeros(r.shape, bool)
    domain[4:26, 7:34] = True
    domain[4:6, 7:10] = False
    s = np.zeros_like(domain)
    s[9:21, 12:29] = True
    origin = np.array([100, 200, 300])
    q = origin + np.stack(
        [8 + 4 * (c - 7), 8 + 4 * (r - 4), 45 + c / 4 + r / 8], axis=-1
    )
    q[~domain] = -1
    return q, domain & ~s, s, origin


def test_signal_threshold_uses_rim_and_only_targets():
    q, k, s, _ = patch()
    peaks = np.full(k.shape, np.nan)
    peaks[k] = 100
    peaks[s] = 35
    peaks[12, 14] = 35.01
    eligible = support_mask(k, s, peaks)
    assert eligible.sum() == 1 and eligible[12, 14]
    peaks[k] = 0
    assert not support_mask(k, s, peaks).any()
    peaks[12, 14] = np.nan
    with pytest.raises(ValueError):
        support_mask(k, s, peaks)
    with pytest.raises(ValueError):
        relocate(plan(q, k, s), q, k, s, k | s)


def test_scarce_choices_do_not_duplicate_or_displace_supported_sites():
    q, k, s, _ = patch()
    old = plan(q, k, s)
    eligible = np.zeros_like(s)
    # One free candidate for three unsupported sites. The others must fall back.
    eligible[tuple(old.sites[[0, 3]].T)] = True
    eligible[9, 12] = True
    new = relocate(old, q, k, s, eligible)
    assert len(np.unique(new.sites, axis=0)) == 5
    assert s[tuple(new.sites.T)].all()
    assert eligible[tuple(new.sites.T)].sum() == 3
    np.testing.assert_array_equal(new.sites[[0, 3]], old.sites[[0, 3]])
    assert np.count_nonzero(np.any(new.sites != old.sites, axis=1)) == 1


def test_only_supported_site_is_reserved_and_offered_first():
    q, k, s, _ = patch()
    old = plan(q, k, s)
    eligible = np.zeros_like(s)
    eligible[tuple(old.sites[-1])] = True
    changed = relocate(old, q, k, s, eligible)
    assert set(map(tuple, changed.sites)) == set(map(tuple, old.sites))
    np.testing.assert_array_equal(changed.sites[0], old.sites[-1])
    np.testing.assert_allclose(changed.columns[..., 0], old.columns[..., -1])


@pytest.mark.parametrize("intensity, count", [(0, 0), (100, 5)])
def test_no_signal_or_already_supported_keeps_default(intensity, count):
    q, k, s, origin = patch()
    args = q, k, s, np.full((100, 108, 124), intensity, "u1"), origin, [0.25] * 2
    plain = panel.package(*args)
    assert plain == panel.package(*args, signal_sites=False)
    guided = panel.package(*args, signal_sites=True)
    assert f"{count}/5" in guided["title"]
    assert dict(guided, title=plain["title"]) == plain


def test_shifted_panel_rebuilds_kernel_and_replays_all_targets():
    q, k, s, origin = patch()
    old = plan(q, k, s)
    ct = np.full((100, 108, 124), 125, "u1")
    eligible = s.copy()
    # Darken only the first and third sites near the surface, leaving bright
    # deeper layers. Display contrast scaling would erase the raw difference.
    for r, c in old.sites[[0, 2]]:
        x, y, z = np.rint(q[r, c] - origin).astype(int)
        ct[z - 4 : z + 5, y - 1 : y + 2, x - 1 : x + 2] = 0
        eligible[r, c] = False
    scale = [0.125] * 2
    args = q, k, s, ct, origin, scale
    plain = panel.package(*args, level=1, grid_origin=(70, 99))
    data = panel.package(*args, level=1, grid_origin=(70, 99), signal_sites=True)
    assert data["offset"] == [74, 106]
    assert "5/5" in data["title"]
    for key in ("grid", "xyz", "normal", "texture", "support", "rimOffsets"):
        assert data[key] == plain[key]
    sites = np.asarray(data["sites"])
    full = sites + [4, 7]
    assert eligible[tuple(full.T)].all()
    assert len(np.unique(full, axis=0)) == 5
    assert set(map(tuple, full)) & set(map(tuple, old.sites)) == set(
        map(tuple, old.sites[[1, 3, 4]])
    )
    kernel = np.frombuffer(base64.b64decode(data["kernel"]), "<f8").reshape(
        data["h"], data["w"], 5
    )
    np.testing.assert_allclose(kernel[tuple(sites.T)], data["gram"])
    # Reciprocity of the same plate inverse tests the new columns against
    # independently computed old columns, even if Gram and kernel agree.
    np.testing.assert_allclose(
        kernel[tuple((old.sites - [4, 7]).T)], old.columns[tuple(full.T)].T, atol=1e-10
    )
    assert not kernel[~s[4:26, 7:34]].any()
    # Exercise the real merger at level zero, including both origin offsets.
    xyz = np.full((110, 150, 3), -1.0)
    area = np.s_[70:99, 99:138]
    xyz[area] = np.where((k | s)[..., None], q * 2 + 0.5, -1.0)
    before = xyz[area].copy()
    moves = [1, -1, 0.5, 2, -0.5]
    marks = [
        {"row": r, "col": c, "shift": shift}
        for (r, c), shift in zip(sites + data["offset"], moves, strict=True)
    ]
    assert merge.replay(xyz, {"scale": scale}, None, data, marks) == (5, s.sum())
    delta = xyz[area] - before
    assert not delta[~s].any()
    np.testing.assert_allclose(
        delta[tuple(full.T)],
        old.normal[tuple(full.T)] * (2 * np.asarray(moves)[:, None]),
        atol=1e-10,
    )


@pytest.mark.parametrize("mode", ["repair", "existing", "automatic"])
def test_signal_sites_cli_requires_and_reaches_review(mode, tmp_path, capsys):
    r, c = np.mgrid[:55, :51]
    q = np.stack([10 + 3 * c, 12 + 3 * r, 55 + 0 * r], axis=-1).astype("f4")
    s = np.zeros(r.shape, bool)
    s[20:34, 19:32] = True
    if mode != "existing":
        q[s] = -1
    src, vol, page = tmp_path / "sheet", tmp_path / "ct", tmp_path / "view.html"
    cli._write(src, q, {"scale": [1 / 3] * 2}, None)
    zarr.open_array(
        str(vol), mode="w-", shape=(110, 190, 190), dtype="u1", fill_value=120
    )
    args = ["--sheet", str(src), "--volume", str(vol), "--signal-sites"]
    if mode == "repair":
        main = repair.main
        args += ["--at", "24", "24"]
    else:
        main = cli.main
        for name, mask in (("known", ~s), ("solve", s)):
            path = tmp_path / f"{name}.png"
            Image.fromarray(mask.astype("u1") * 255).save(path)
            args += [f"--{name}", str(path)]
        args += (
            ["--existing"] if mode == "existing" else ["--out", str(tmp_path / "out")]
        )
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 2
    assert "--signal-sites requires --review" in capsys.readouterr().err
    main([*args, "--review", str(page)])
    data, _ = json.JSONDecoder().raw_decode(
        page.read_text(encoding="utf8").split("const data=", 1)[1]
    )
    assert "5/5" in data["title"]
