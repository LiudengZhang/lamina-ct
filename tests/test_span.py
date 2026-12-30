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


@pytest.mark.parametrize("stiff,aware", [(False, False), (True, False), (False, True)])
def test_copy_and_provenance(tmp_path, monkeypatch, stiff, aware):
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
        assert bool(options.get("zero_aware")) == aware
        checks.update(flagged=False, masked=aware, zero_anchors=999)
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
            *(["--zero-aware"] if aware else []),
            "--at",
            "32",
            "32",
        ]
    )
    q, meta, m = cli._sheet(dest)
    np.testing.assert_array_equal(before, cli._sheet(src)[0])
    np.testing.assert_array_equal(expected, q)
    np.testing.assert_array_equal(m, (q[..., 2] > 0) * 255)
    if aware:
        assert meta["lamina_last_span"]["zero_anchors"] == 999
        assert meta["lamina_last_span"]["method"] == "span-half-zero-aware-v1"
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


def test_zero_edge_excluded_from_phase_and_lock():
    rng = np.random.default_rng(28)
    rays = rng.uniform(20, 150, (5, 25))
    rays[1:3, 12] = 0
    i, j = np.arange(4), np.arange(1, 5)
    free = np.arange(5) >= 2
    before = fast._masked_shift(rays, i, j, 5, fast.PERIODS)
    original = fast._masked_lock(rays, free)
    assert original[0] == 0
    np.testing.assert_array_equal(before[0][:3], 0)
    np.testing.assert_array_equal(before[1][:3], 1)
    rays[1:3, :12] = 1e6
    np.testing.assert_array_equal(
        fast._masked_shift(rays, i, j, 5, fast.PERIODS), before
    )
    np.testing.assert_array_equal(fast._masked_lock(rays, free), original)
    rays[:2, 12] = 0
    np.testing.assert_array_equal(fast._masked_lock(rays, free), 0)
    rays[:] = 0
    dz, w = fast._masked_shift(rays, i, j, 5, fast.PERIODS)
    np.testing.assert_array_equal(dz, 0)
    np.testing.assert_array_equal(w, 1)


@pytest.mark.parametrize("zeros,active", [(639, False), (640, True)])
def test_zero_count_gates_only_phase(zeros, active, monkeypatch):
    seed, k, s = sample(1)
    assert k.sum() == 6400

    def count(vol, origin, approved):
        np.testing.assert_array_equal(approved, seed[k])
        return zeros

    def phase(q, known, unknown, *args, reg, masked=False):
        assert masked is active and reg == 6 and (q[~known] == -1).all()
        q = q.copy()
        q[unknown] = 20
        return q

    monkeypatch.setattr(span, "zero_anchors", count)
    monkeypatch.setattr(fast, "_phase", phase)
    monkeypatch.setattr(span.tiles, "_refine", lambda q, *args: (q, q + 2))
    checks = {}
    output = span.trace(seed, k, s, None, zero_aware=True, checks=checks)
    assert checks == {"zero_anchors": zeros, "masked": active}
    np.testing.assert_array_equal(output[~s], seed[~s])
    np.testing.assert_array_equal(output[s], 21)
    with pytest.raises(ValueError, match="single"):
        span.trace(seed, k, s, None, zero_aware=True, stiff=True)


def test_clip_preserves_input():
    from benchmark.span_sparse import Clipped

    a = np.ones((5, 4, 3))
    v = Clipped(a, 2)
    np.testing.assert_array_equal(v[1:4, :, :][:, 0, 0], [0, 1, 1])
    np.testing.assert_array_equal(v[3:5, :, :], 1)
    np.testing.assert_array_equal(a, 1)


@pytest.mark.parametrize("quantile", [None, 0.5, 0.8])
def test_sparse_replay_uses_anchors_only(quantile, monkeypatch):
    from benchmark import span_sparse as replay

    case = cr.CASES[1]
    seed, k, s = sample(1)

    class Stub:
        read_cpu = 0
        shape = (30000,) * 3

    monkeypatch.setattr(replay, "EdgeVolume", lambda *args, **kwargs: Stub())
    monkeypatch.setattr(
        span, "zero_anchors", lambda *args: 0 if quantile is None else 1000
    )
    calls = []

    def fake(seed_only, known, target, ct, checks, zero_aware):
        calls.append(zero_aware)
        np.testing.assert_array_equal(seed_only, seed)
        np.testing.assert_array_equal(known, k)
        np.testing.assert_array_equal(target, s)
        if quantile is None:
            assert isinstance(ct, Stub)
        else:
            assert ct.cut == int(np.quantile(seed[k][:, 2], quantile))
        checks.update(masked=True, zero_anchors=1000)
        return seed_only.copy()

    monkeypatch.setattr(span, "trace", fake)
    replay.predict(case, seed[k], None, quantile)
    assert calls == ([False] if quantile is None else [False, True])
