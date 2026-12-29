"""Compare all decoded review meshes with the source-workdir fingerprint."""

import hashlib
import json

import numpy as np

from benchmark import review_inputs


def test_87_reconstructed_inputs():
    # Computed on review_budget.cases(parent) before packaging. Check decoded
    # data, independent of the compression library or ZIP header timestamps.
    digest = hashlib.sha256()
    names = []
    for panel, name, q, p, n, known, target, spacing in review_inputs.cases():
        names.append(name)
        assert np.array_equal(q[known], p[known])
        assert np.array_equal(~known, target)
        assert not np.shares_memory(q, p)
        assert np.allclose(n, review_inputs.normals(p), atol=1e-6)
        digest.update(f"{panel}/{name}".encode())
        for a in (q, p, known, target):
            digest.update(a.astype(a.dtype.newbyteorder("<"), copy=False).tobytes())
        digest.update(np.array(spacing, dtype="<f8").tobytes())
    assert len(set(names)) == len(names) == 87
    assert (
        digest.hexdigest()
        == "999bb1f3b16f971bcd62fa3c29926b78abf6563de239c21915918a1c9c743eab"
    )


def test_earlier_geometry_credits():
    with np.load(review_inputs.BUNDLE, allow_pickle=False) as data:
        sources = json.loads(str(data["manifest"]))
        assert len(sources) == 57
        assert all(r["surface"] and r["ct"] and len(r["origin"]) == 2 for r in sources)
        assert sum("shard" in r for r in sources) == 26
        assert "CC BY-NC 4.0" in str(data["credits"])
        assert "MIT License" in str(data["atlas_license"])
