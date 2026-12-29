"""Exercise the shipped geometry and both scale levels without network access."""

import numpy as np
import pytest

from benchmark.replay_eight import MANIFEST, replay
from lamina.cli import _sheet


def test_eight(tmp_path):
    dest = tmp_path / "eight"
    scores = replay(out=dest)
    assert scores.shape == (8, 7)
    assert np.isfinite(scores).all()
    assert len(list(dest.glob("*/*.tifxyz"))) == 72
    for case in MANIFEST["cases"]:
        folder = dest / case["name"]
        q, meta, _ = _sheet(folder / "input.tifxyz")
        ref, _, _ = _sheet(folder / "reference.tifxyz")
        proposal, _, _ = _sheet(folder / "Blend.tifxyz")
        fixed = q[..., 2] > 0
        assert (~fixed).sum() == 1158
        assert np.array_equal(q[fixed], ref[fixed])
        assert np.array_equal(q[fixed], proposal[fixed])
        assert (proposal[..., 2] > 0).all()
        assert meta["scale"][0] == pytest.approx(
            0.25 if case["ct"].endswith("/0") else 0.05
        )
    with pytest.raises(FileExistsError):
        replay(out=dest)
