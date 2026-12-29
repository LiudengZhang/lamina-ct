"""Geometric consensus invariants and two-mesh CLI checks."""

import numpy as np
import pytest
from lamina import cli, combine
from lamina.blend import blend
from PIL import Image


@pytest.fixture
def local():
    r, c = np.mgrid[:48, :49]
    s = (r >= 14) & (r < 34) & (c >= 14) & (c < 34)
    k = (r >= 1) & (c >= 1) & ~s
    base = np.stack([c * 4 + 300, r * 4 + 200, r * 0 + 150], axis=-1).astype("f4")
    a = base.copy()
    a[s, 2] += 0.5 * np.sin(r[s] * 0.3)
    b = base.copy()
    b[s, 2] += 6 * (-1.0) ** (r[s] + c[s])
    return a, b, k, s, base


def test_rough_proposal_and_unapproved_input(local):
    a, b, k, s, base = local
    a0, b0 = a.copy(), b.copy()
    q = blend(a, b, k, s)
    assert np.array_equal(a, a0) and np.array_equal(b, b0)
    assert np.array_equal(q[~s], a[~s])
    assert np.max(abs(q[s] - base[s])) < 0.6
    b[~(k | s)] = np.nan
    a[~(k | s)] = -1
    np.testing.assert_array_equal(q[s], blend(a, b, k, s)[s])


@pytest.mark.parametrize("kind", ["shifted", "open", "nonfinite"])
def test_reject_wrong_inputs(local, kind):
    a, b, k, s, _ = local
    if kind == "shifted":
        b[k, 0] += 1
    elif kind == "open":
        k[:20, 16] = False
    else:
        b[s, 2] = np.nan
    with pytest.raises(ValueError):
        blend(a, b, k, s)


def test_registered_cli(local, tmp_path):
    a, b, k, s, _ = local
    flags = []
    mask = np.uint8(k | s) * 255
    for key, q in (("adaptive", a), ("papyrus", b)):
        p = tmp_path / (key + ".tifxyz")
        cli._write(p, q, {"scale": [0.25, 0.25]}, mask)
        flags.extend(["--" + key, str(p)])
    for key, q in (("known", k), ("solve", s)):
        p = tmp_path / (key + ".png")
        Image.fromarray(np.uint8(q) * 255).save(p)
        flags.extend(["--" + key, str(p)])
    out = tmp_path / "out.tifxyz"
    flags.extend(["--out", str(out)])
    combine.main(flags)
    q, meta, m = cli._sheet(out)
    assert np.array_equal(q[~s], a[~s]) and np.array_equal(mask, m)
    assert np.max(abs(q[s, 2] - 150)) < 0.6
    assert meta["scale"] == [0.25, 0.25]
    with pytest.raises(SystemExit):
        combine.main(flags)
