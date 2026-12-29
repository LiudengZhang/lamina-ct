"""Diagnostic only. Cross the hidden reference against all proposal normals."""

import numpy as np
from scipy.spatial import cKDTree

from benchmark.compact_replay import visible
from benchmark.review_budget import evaluate, intersect
from lamina.guidance import plan


def dense(p, q, n, dist=40):
    """Nearest line crossing with either triangle of each reference quad."""
    a, b, d, c = [
        p[i : i + p.shape[0] - 1, j : j + p.shape[1] - 1].reshape(-1, 3).astype(float)
        for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))
    ]
    x = np.r_[a, a]
    y = np.r_[b, d]
    z = np.r_[d, c]
    e = y - x
    g = z - x
    center = (x + y + z) / 3
    rad = max(np.linalg.norm(v - center, axis=1).max() for v in (x, y, z))
    results = cKDTree(center).query_ball_point(q, dist + rad + 0.01)
    counts = [len(m) for m in results]
    I = np.repeat(np.arange(len(q)), counts)
    J = np.concatenate(results).astype(int)
    h = np.full(len(q), np.nan)
    nhit = np.zeros(len(q), int)

    def dot(u, v):
        return np.einsum("ij,ij->i", u, v)

    for start in range(0, len(I), 200000):
        i = I[start : start + 200000]
        j = J[start : start + 200000]
        cross = np.cross(n[i], g[j])
        det = dot(e[j], cross)
        valid = abs(det) > 1e-7
        det[~valid] = 1
        d = q[i] - x[j]
        v = dot(cross, d) / det
        cross2 = np.cross(d, e[j])
        u = dot(n[i], cross2) / det
        w = dot(g[j], cross2) / det
        ok = (
            valid & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (abs(w) <= dist)
        )
        for idx, t in zip(i[ok], w[ok]):
            if not np.isfinite(h[idx]) or abs(t) < abs(h[idx]):
                h[idx] = t
            if abs(t) <= 16:
                nhit[idx] += 1
    return h, nhit


def main():
    for _, name, q, p, n, k, s, spacing, ok in visible():
        if "1667" not in name or not name.endswith(("00", "03")):
            continue
        model = plan(q, k, s)
        h, _ = dense(p, q[s], model.normal[s])
        print(
            name,
            "outside each depth range",
            [(lim, int((~(abs(h) <= lim)).sum())) for lim in (16, 24, 40)],
        )
        heights = np.full(s.shape, np.nan)
        heights[s] = h
        heights[~ok] = np.nan
        depths = heights[tuple(model.sites.T)]
        for site, v in zip(model.sites, depths, strict=True):
            pt = tuple(site)
            if ok[pt]:
                ref = intersect(p, k | s, q[pt], model.normal[pt])
                np.testing.assert_allclose(
                    v if abs(v) <= 16 else np.nan, ref, atol=1e-6
                )
        grid = s.copy()
        grid[tuple(model.sites.T)] = False
        base = evaluate(p, n, q, k, s, grid, spacing)[0]
        for lim in (16, 24):
            ids = np.flatnonzero(abs(depths) <= lim)
            z = np.round(depths[ids] * 2) / 2
            # Deliberately hypothetical. No editor or merge limit changes.
            coefs = np.linalg.solve(model.gram[np.ix_(ids, ids)], z)
            field = model.columns[..., ids] @ coefs
            trial = (q + model.normal * field[..., None]).astype("f4")
            bad, score, missing = evaluate(p, n, trial, k, s, grid, spacing)
            print(
                "limit",
                lim,
                "answers",
                z,
                "severe",
                int(bad.sum()),
                "added",
                int((bad & ~base).sum()),
                "missing",
                missing,
                "score",
                score,
            )


if __name__ == "__main__":
    main()
