import numpy as np
import pytest

from lamina import extend, sections, transverse


@pytest.mark.parametrize("shape", [(5, 9), (80, 80), (4, 1)])
def test_integrate_recovers_known_field(shape):
    values = np.random.default_rng(17).normal(size=shape)
    dx = np.diff(np.pad(values, ((0, 0), (1, 1))), axis=1)
    dy = np.diff(values, axis=0)
    np.testing.assert_allclose(transverse.integrate(dx, dy), values, atol=1e-11)


def test_incompatible_edges_and_flat_data():
    with pytest.raises(ValueError):
        transverse.integrate(np.zeros((80, 81)), np.zeros((80, 80)))
    rays = np.zeros((80, 96, 37))
    np.testing.assert_array_equal(transverse.correction(rays), 0)
    rays[0, 0, 0] = np.nan
    with pytest.raises(ValueError):
        transverse.correction(rays)


def test_curved_wave_is_symmetric_and_bounded():
    i, j, k = np.indices((80, 96, 37))
    deviation = 4 * np.sin((j - 7) * np.pi / 81) * np.cos(i * np.pi / 79)
    rays = 100 + 50 * np.cos(2 * np.pi * (k - deviation) / 6)
    step = transverse.correction(rays)
    assert np.max(abs(step)) <= 1.5
    assert np.corrcoef(step.ravel(), deviation[:, 8:88, 0].ravel())[0, 1] > 0.95
    np.testing.assert_allclose(
        transverse.correction(rays[:, ::-1]), step[:, ::-1], atol=1e-5
    )
    np.testing.assert_allclose(transverse.correction(rays[::-1]), step[::-1], atol=1e-5)
    np.testing.assert_allclose(
        transverse.correction(rays[:, :, ::-1]), -step, atol=1e-5
    )


@pytest.mark.parametrize("side", extend.DIRECTIONS)
def test_extra_step_respects_approved_strips(side):
    r, c = np.indices((104, 104))
    q = np.stack((c * 5, r * 5, np.full_like(c, 60)), axis=-1).astype(float)
    t = np.zeros_like(r, bool)
    t[12:92, 12:92] = True
    extra = np.zeros((80, 80))
    extra[6, 15] = 1.5
    g = np.zeros((80, 81))
    out = sections.balance(q, ~t, t, g, side, extra=extra)
    np.testing.assert_array_equal(out[~t], q[~t])
    np.testing.assert_allclose(extend.outward((q - out)[12:92, 12:92, 2], side), extra)
    extra[0, 0] = 1.6
    with pytest.raises(ValueError):
        sections.balance(q, ~t, t, g, side, extra=extra)


def test_no_pins_or_partial_bridges(capsys):
    args = [
        "--sheet",
        "missing",
        "--size",
        "80",
        "--strip",
        "40",
        "--direction",
        "right",
        "--at",
        "8",
        "48",
        "--out",
        "example",
        "--volume",
        "ct",
        "--cross-bridge",
    ]
    for more in ([], ["--bridge", "--pins", "pins.csv"], ["--bridge", "--follow-edge"]):
        with pytest.raises(SystemExit):
            extend.main(args + more)
        assert "80-cell" in capsys.readouterr().err


def test_known_failure_replayed_without_reference_in_solver():
    from benchmark import cross_bridge as study

    case = study.OLD[20]
    assert case["name"] == "pherc1447_w062__side_10"
    for (item, d, key, args, g, ref, _), data in study.trials(study.EXAMPLES, "dev"):
        if item != case or d:
            continue
        outputs = study.pair(args, g, data[key + "extra"])
        assert [study.bd.score(*ref, item, m[args[2]])[0].sum() for m in outputs] == [
            798,
            565,
        ]
        return
    pytest.fail("Missing case")
