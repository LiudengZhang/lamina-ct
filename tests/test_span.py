import numpy as np
import pytest

from benchmark import context_replay as cr
from lamina import cli, fast, span


def sample(i):
    case = cr.CASES[i]
    with np.load(cr.BUNDLES / (case["name"] + ".npz")) as data:
        _, _, k, s, seed = cr.unpack(case, data)
    return seed, k, s


def test_domains_and_blind_inputs():
    for i in range(12):
        seed, k, s = sample(i)
        assert s.sum() == 25600 and (seed[~k] == -1).all()
        seed[s] = 2
        with pytest.raises(ValueError, match="Only approved"):
            cr.solve("Span", seed, k, s, None)


def test_guarded_span():
    seed, k, s = sample(1)
    mask = k.astype("u1") * 255
    with pytest.raises(ValueError, match="closed hole"):
        fast.trace(seed, k, s, None)
    with pytest.raises(ValueError, match="20-cell"):
        span.select(seed, None, (19, 32))
    mask[s] = 255
    with pytest.raises(ValueError, match="blank"):
        span.select(seed, mask, (32, 32))
    with pytest.raises(ValueError, match="Ambiguous"):
        span.select(seed, np.zeros_like(mask), (32, 32))
    seed[70, 23] += 100
    with pytest.raises(span.BrokenRim):
        span.select(seed, None, (32, 32))
    seed[:, :32] = -1
    with pytest.raises(ValueError, match="opposing"):
        span.select(seed, None, (32, 32))


def test_preview(tmp_path, capsys):
    seed, k, _s = sample(0)
    sheet = tmp_path / "input"
    cli._write(sheet, seed.astype("f4"), {"scale": [0.2, 0.2]}, (k * 255).astype("u1"))
    span.main(["--sheet", str(sheet), "--at", "32", "32", "--preview"])
    assert str(k.sum()) in capsys.readouterr().out
    np.testing.assert_array_equal(cli._sheet(sheet)[0], seed)


@pytest.mark.parametrize("stiff,penalty", [(False, 6), (True, 12)])
def test_temporary_points_never_leave_the_fit(monkeypatch, stiff, penalty):
    seed, k, s = sample(0)

    def phase(x, fixed, free, *args, reg):
        assert reg == penalty
        assert np.array_equal(k, fixed)
        assert (free & ~s).any() and free[s].all()
        q = x.copy()
        q[free] = 2.0
        return q

    def refine(q, fixed, free, ct, origin, checks, report):
        np.testing.assert_array_equal(s, report)
        assert free.sum() > s.sum()
        return q, q + 4

    monkeypatch.setattr(fast, "_phase", phase)
    monkeypatch.setattr(span.tiles, "_refine", refine)
    q = span.trace(seed, k, s, None, stiff=stiff)
    np.testing.assert_array_equal(q[~s], seed[~s])
    assert (q[s] == 4).all()


@pytest.mark.parametrize("stiff", [False, True])
def test_copy_and_provenance(tmp_path, monkeypatch, stiff):
    import zarr

    case = cr.CASES[5]
    folder = tmp_path / "demo"
    with np.load(cr.BUNDLES / (case["name"] + ".npz")) as data:
        cr.export(folder, case, data)
    src = folder / "Input.tifxyz"
    dest = folder / "result"
    vol = folder / "array"
    zarr.open_array(
        str(vol), mode="w-", shape=(30000,) * 3, chunks=(128,) * 3, dtype="u1"
    )
    expected = cli._sheet(folder / "Span.tifxyz")[0]
    before = cli._sheet(src)[0]

    def fit(seed, k, s, volume, origin, checks, **options):
        assert bool(options.get("stiff")) == stiff
        assert (seed[~k] == -1).all()
        checks.update(flagged=False)
        seed[s] = expected[cr.layout(case)[1]]
        return seed

    monkeypatch.setattr(span, "trace", fit)
    span.main(
        [
            "--sheet",
            str(src),
            "--volume",
            str(vol),
            "--out",
            str(dest),
            *(["--stiff"] if stiff else []),
            "--at",
            "32",
            "32",
        ]
    )
    q, meta, m = cli._sheet(dest)
    np.testing.assert_array_equal(before, cli._sheet(src)[0])
    np.testing.assert_array_equal(expected, q)
    np.testing.assert_array_equal(m, (q[..., 2] > 0) * 255)
    assert meta["lamina_last_span"]["known"] == case["known_cells"]
    assert meta["lamina_last_span"]["top_left_rc"] == [32, 32]
    assert meta["lamina_last_span"]["phase_bend"] == (12 if stiff else 6)


def test_preview_ct(tmp_path, capsys):
    import zarr

    _, k, _ = sample(1)
    seed = np.full((*k.shape, 3), -1, dtype="f4")
    r, c = np.where(k)
    seed[k] = np.column_stack((c + 10, r + 20, np.full(len(r), 32))) * 4 + 1.5
    sheet = tmp_path / "input"
    cli._write(sheet, seed, {"scale": [0.2, 0.2]}, (k * 255).astype("u1"))
    path = tmp_path / "array"
    vol = zarr.open_array(str(path), mode="w-", shape=(4, 225, 225), dtype="u1")
    vol[2, :, :] = 80
    vol[2, r[0], c[0]] = 0
    args = [
        "--sheet",
        str(sheet),
        "--at",
        "32",
        "32",
        "--preview",
        "--volume",
        str(path),
        "--level",
        "2",
    ]
    span.main(args + ["--origin", "10", "20", "30"])
    out = capsys.readouterr().out
    assert f"1/{len(r)} " in out and "missing chunks" in out
    with pytest.raises(SystemExit):
        span.main(args)
    assert "outside CT" in capsys.readouterr().err
    np.testing.assert_array_equal(cli._sheet(sheet)[0], seed)


def test_bad_anchor_sample():
    with pytest.raises(ValueError, match="Non-finite"):
        span.zero_anchors(np.full((4, 4, 4), np.nan), np.zeros(3), np.ones((2, 3)))
