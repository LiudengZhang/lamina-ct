"""The compact review must remain a full-rank, replayable interpolation."""

from itertools import combinations
from zipfile import ZipFile

import numpy as np
import pytest

from benchmark.refresh_editors import read_data
from benchmark.visible_demo import HTML, KIT
from lamina.compact import convert, localized
from lamina.guidance import plan


def test_all_subsets_interpolate_and_keep_rim():
    y, x = np.indices((31, 30))
    s = (y > 4) & (x > 4) & (y < 26) & (x < 25)
    q = np.stack([x * 5.0, y * 5.0, x * 0.0 + 11], -1)
    m = plan(q, ~s, s)
    orig = m.columns.copy()
    col, gram = localized(m.columns, m.sites)
    np.testing.assert_array_equal(m.columns, orig)
    assert not col[~s].any()
    for size in range(1, 6):
        for group in combinations(range(5), size):
            ids = list(group)
            z = np.array([-3, 6, 0, -5, 1.5])[:size]
            a = np.linalg.solve(gram[np.ix_(ids, ids)], z)
            f = col[..., ids] @ a
            np.testing.assert_allclose(f[tuple(m.sites[ids].T)], z, atol=1e-10)
    assert np.linalg.norm(col) < np.linalg.norm(orig)
    for sites in [m.sites * 0, m.sites - 100, m.sites + 100]:
        with pytest.raises(ValueError):
            localized(m.columns, sites)


def test_review_copy_changes_binding_and_preserves_evidence(tmp_path):
    with ZipFile(KIT) as z:
        source = z.read(HTML)
    page = tmp_path / "source.html"
    out = tmp_path / "short.html"
    page.write_bytes(source)
    convert(page, out)
    a, b = read_data(source), read_data(out.read_bytes())
    assert a["id"] != b["id"] and "demo" not in b
    assert b["compactSigma"] == 8
    for key in (
        "grid",
        "normal",
        "xyz",
        "texture",
        "sites",
        "xy",
        "offset",
        "support",
        "scale",
    ):
        assert b[key] == a[key]
    assert a["kernel"] != b["kernel"]
    with pytest.raises(FileExistsError):
        convert(page, page)
    assert page.read_bytes() == source
    with pytest.raises(ValueError, match="already compact"):
        convert(out, tmp_path / "twice.html")
    page.write_bytes(source.replace(a["id"].encode(), b["id"].encode()))
    with pytest.raises(ValueError, match="changed"):
        convert(page, tmp_path / "mismatch.html")
