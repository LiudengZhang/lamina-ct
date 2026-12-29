"""Derived surfaces must not inherit stale measurements or source identities."""

import numpy as np

from lamina.cli import _sheet, _write


def test_native_metadata(tmp_path):
    xyz = np.stack(np.mgrid[:5, :6][::-1], axis=-1).astype("f4")
    xyz = np.dstack([xyz, np.full(xyz.shape[:2], 2, "f4")])
    xyz[1, 1] = [3, 3, 0]
    xyz[1, 2] = [-1, 700, 2]
    xyz[2, 3] = [800, 3, 3]
    xyz[3, 2] = [4, 3, 5]
    mask = np.full(xyz.shape[:2], 255, "u1")
    mask[2, 3] = 0
    mask[3, 2] = 1
    meta = {
        "scale": [0.1, 0.2],
        "uuid": "input",
        "area": 8,
        "area_cm2": 0.1,
        "area_vx2": 1,
        "source": "keep",
    }
    dest = tmp_path / "output.tifxyz"
    _write(dest, xyz, meta, mask)
    out, saved, saved_mask = _sheet(dest)
    np.testing.assert_array_equal(out, xyz)
    np.testing.assert_array_equal(saved_mask, mask)
    assert saved["bbox"] == [[0, 0, 2], [5, 4, 5]]
    assert not {"uuid", "area", "area_vx2", "area_cm2"}.intersection(saved)
    assert saved["source"] == "keep"
    assert meta["area"] == 8
