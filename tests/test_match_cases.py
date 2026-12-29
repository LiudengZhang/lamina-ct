"""Offline checks of reconstruction, masks and published control comparisons."""

import numpy as np
import pytest

from benchmark import match_cases as mc
from benchmark.match_reference import load


def test_masks_and_centres():
    centers = set()
    for row in load().values():
        case = row["case"]
        k, s = mc.masks(case)
        assert not (k & s).any()
        assert k[12:-12, 12:-12].size == k.sum() + s.sum()
        assert (k | s)[12:-12, 12:-12].all()
        assert s.sum() == case["case"]["size"] ** 2
        r, c = np.nonzero(s)
        centers.add(
            (
                case["surface"],
                case["origin"][0] + (r.min() + r.max() + 1) // 2,
                case["origin"][1] + (c.min() + c.max() + 1) // 2,
            )
        )
        assert min(r.min(), c.min()) == 12 + case["case"]["known"]
    assert len(centers) == 9


def test_interpolate_and_orient_normals():
    r, c = np.mgrid[:25, :25]
    xyz = np.stack([1 + 2 * c, 2 + 2 * r, 3 + 0 * r], axis=-1).astype(float)
    case = {"pitch_um": mc.CELL_UM, "extent": 12, "origin": [15, 17]}
    q, n = mc.window(xyz, case)
    rr, cc = np.mgrid[15:27, 17:29]
    np.testing.assert_allclose(q, np.stack([1 + cc, 2 + rr, 3 + 0 * rr], axis=-1))
    np.testing.assert_allclose(n, np.broadcast_to([0, 0, -1], n.shape), atol=1e-12)
    xyz[10, 9] = -1
    with pytest.raises(ValueError, match="stencil"):
        mc.window(xyz, case)


def test_one_threshold_cell_cannot_change_failure_status():
    row = next(iter(load().values()))["E"]
    assert mc.check_control({**row, "wrong_sheet": 0.1737}, row) == -1
    with pytest.raises(ValueError, match="threshold|failure"):
        mc.check_control({**row, "wrong_sheet": 0.1736}, row)
    with pytest.raises(ValueError, match="status"):
        mc.check_control({**row, "wrong_sheet": 0.1002}, {**row, "wrong_sheet": 0.1})
    with pytest.raises(ValueError, match="score"):
        mc.check_control({**row, "score": row["score"] + 0.0001}, row)


def test_reject_corrupt_cached_source(tmp_path):
    folder = tmp_path / "0139_w056"
    folder.mkdir()
    (folder / "x.tif").write_bytes(b"wrong")
    with pytest.raises(ValueError, match="Unexpected bytes"):
        mc.read_mesh(tmp_path, folder.name)
