"""Follow the phase of adjacent CT layers from approved vertices."""

import numpy as np
from scipy import sparse as sp, ndimage as nd
from scipy.sparse.linalg import spsolve, factorized


def differences(mask):
    """Sparse first derivatives and Hessian components on valid grid stencils."""
    coord = -np.ones(mask.shape, int)
    coord[mask] = np.arange(mask.sum())

    def matrix(a, x):
        A = np.array([v.ravel() for v in a]).T
        A = A[(A >= 0).all(1)]
        return sp.csr_matrix(
            (np.tile(x, len(A)), A.ravel(), np.arange(len(A) + 1) * len(x)),
            shape=(len(A), mask.sum()),
        )

    grad = []
    bend = []
    for a in (coord, coord.T):
        grad.append(matrix((a[:-1], a[1:]), [-1, 1]))
        bend.append(matrix((a[:-2], a[1:-1], a[2:]), [1, -2, 1]))
    a = coord
    bend.append(
        matrix(
            (a[:-1, :-1], a[:-1, 1:], a[1:, :-1], a[1:, 1:]),
            np.array([-1, 1, 1, -1]) * np.sqrt(2),
        )
    )
    return sp.vstack(grad, format="csr"), sp.vstack(bend, format="csr")


def init(P, K, S):
    """Minimum bending energy continuation of approved XYZ positions."""
    M = K | S
    D, H = differences(M)
    A = (H.T @ H + 1e-7 * (D.T @ D)).tocsr()
    ix = S[M]
    Q = P.copy().astype(float)
    Q[S] = spsolve(A[ix][:, ix], -A[ix][:, ~ix] @ P[K])
    return Q


def axes(Q, M):
    """Consistently orient normals with the two smoothed chart tangents."""
    grads = []
    for A, j in [(Q, 0), (Q, 1)]:
        v = np.diff(A, axis=j)
        b = (M[1:] & M[:-1]) if j == 0 else (M[:, 1:] & M[:, :-1])
        g = v * b[..., None]
        dst = np.zeros_like(Q)
        if j == 0:
            dst[:-1] += g
            dst[1:] += g
        else:
            dst[:, :-1] += g
            dst[:, 1:] += g
        grads.append(nd.gaussian_filter(dst, (1.6, 1.6, 0))[M])
    n = np.cross(*grads)
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-8)


def sample(ct, offset, p, n, steps):
    coords = p[:, None, :] - offset + n[:, None, :] * steps[None, :, None]
    # A Dask/Zarr array must never be implicitly loaded whole. Use the bounding
    # box of this pass, with one extra voxel for interpolation.
    xyz = coords.transpose(2, 0, 1)[::-1]
    if isinstance(ct, np.ndarray):
        return nd.map_coordinates(ct, xyz, order=1, output="f4")
    lo = np.maximum(0, np.floor(xyz.min((1, 2))).astype(int))
    hi = np.minimum(ct.shape, np.ceil(xyz.max((1, 2))).astype(int) + 1)
    if (hi <= lo).any() or np.prod(hi - lo, dtype=float) > 700e6:
        raise ValueError(
            "Outside CT or excessive volume for one patch. Split the region."
        )
    slab = ct[tuple(slice(a, b) for a, b in zip(lo, hi))]
    return nd.map_coordinates(slab, xyz - lo[:, None, None], order=1, output="f4")


def phase_shift(r, i, j, radius, period):
    """Windowed Fourier differences along mesh edges, in normal voxels."""
    t = np.arange(r.shape[1]) - r.shape[1] // 2
    w = np.exp(-0.5 * (t / radius) ** 2)
    # Locally demean before extracting phase.
    freq = 2 * np.pi / np.array(period)
    c = np.exp(1j * t[:, None] * freq)
    f = r @ (w[:, None] * (c - (w @ c) / w.sum())) / w.sum()
    xy = f[j] * f[i].conj()
    dh = np.angle(xy) / freq
    weights = abs(xy)
    g = (weights * dh).sum(1) / (weights.sum(1) + 1e-9)
    conf = weights.sum(1)
    return g, np.clip(conf / (np.median(conf) + 0.01), 0.15, 3)


def _fit(
    P, K, S, ct, offset, reg, period, pitch, anchor=0.6, scale=6, relax=1, start=None
):
    """Integrate local displacements while keeping seed positions fixed."""
    repeat = (17, 11, 8, 6, 5, 4)
    Q = init(P, K, S) if start is None else start.copy()
    M = K | S
    D, H = differences(M)
    ix = S[M]
    fullD = D
    D = D[np.diff(D[:, ix].indptr) > 0]
    i, j = D.indices.reshape(-1, 2).T
    H = H[np.diff(H[:, ix].indptr) > 0]
    G = D[:, ix]
    B = H[:, ix]
    # Weight phase residuals by edge signal strength and penalize bending.
    # The last passes also anchor the recto using the intensity template.
    for sig in tuple(repeat) + ((5, 4, 4) if anchor else ()):
        n = axes(Q, M)
        p = Q[M]
        r = sample(
            ct,
            offset,
            p,
            n,
            np.arange(-max(11, int(2.5 * sig)), max(11, int(2.5 * sig)) + 1),
        )
        g, w = phase_shift(r, i, j, sig, period)
        curv = np.sum((H @ p) * (abs(H) @ n), axis=-1) / 4
        A = G.T @ G.multiply(w[:, None]) + reg * (B.T @ B)
        rhs = G.T @ (w * g) - reg * B.T @ curv
        if anchor and sig <= 5:
            delta = lock(r, ~ix, scale)[ix]
            A = A + anchor * sp.eye(A.shape[0])
            rhs += anchor * delta
        dz = spsolve(A, rhs)
        Q[S] += n[ix] * dz[:, None]
        if relax and sig >= 5:
            arap(Q, M, S, fullD, ix, pitch, relax)
    return Q


def lock(r, seed, scale):
    """At fine scales, estimate a local displacement against approved profiles."""
    t = np.arange(-6, 7)
    sl = np.arange(-5, 6)
    c = r.shape[1] // 2
    y = r[:, c + sl[:, None] + t[None]]
    w = np.exp(-0.5 * (t / 3.5) ** 2)
    w = w / w.sum()
    y = y - (y @ w)[..., None]
    y = y / np.sqrt((y**2 @ w) + 100)[..., None]
    ref = y[seed, len(sl) // 2].mean(axis=0)
    score = y @ (ref * w)
    v = np.exp(scale * score - 0.5 * (sl / 2.4) ** 2)
    return (v @ sl) / v.sum(1)


def arap(Q, M, S, D, ix, scale, rounds=3):
    # Recover an isometric coordinate chart on the evolving sheet.
    G = D[:, ix]
    i, j = D.indices.reshape(-1, 2).T
    ij = np.column_stack(np.where(M))
    a = (ij[j, 0] == ij[i, 0]).astype(int)
    solve = factorized((G.T @ G + 0.002 * sp.eye(G.shape[1])).tocsc())
    p = Q[M]
    for _ in range(rounds):
        v = D @ p
        w = np.zeros((len(p), 2, 3))
        np.add.at(w, (i, a), v)
        np.add.at(w, (j, a), v)
        u, _, vh = np.linalg.svd(w, full_matrices=False)
        frame = u @ vh
        edges = (frame[i, a] + frame[j, a]) * (scale * 0.5)
        step = solve(G.T @ (edges - v))
        n = np.cross(frame[ix, 0], frame[ix, 1])
        step -= n * (step * n).sum(axis=1, keepdims=True)
        p[ix] += np.clip(step, -3, 3)
    Q[S] = p[ix]


def _walk(P, K, S, ct, o, width=12, **options):
    """Extend in overlapping bands, then jointly refine the new vertices."""
    d = nd.distance_transform_edt(~K)
    q = P.copy()
    for i in np.arange(width, d[S].max() + width, width):
        idx = S & (d <= i) & (d > i - 2 * width)
        known = K | (S & (d <= i - 2 * width))
        known &= nd.distance_transform_edt(~idx) < 11
        if idx.any():
            new = _fit(q, known, idx, ct, o, **options)
            q[idx] = new[idx]
    return _fit(q, K, S, ct, o, start=q, **options)


def trace(
    P, K, S, ct, offset=(0, 0, 0), *, use_phase=True, anchor=0.6, relax=1, march=True
):
    """Trace a small patch from known cells K over target cells S.

    P contains volume-frame XYZ on a regular two-dimensional chart. CT is a
    ZYX array whose origin is offset in XYZ voxels. Only P[K] enters the
    fit. The calibration is for approximately 9-10 µm CT and five-voxel
    mesh spacing. Non-target cells are returned unchanged.
    """
    from scipy.spatial import ConvexHull

    K, S = np.asarray(K, bool), np.asarray(S, bool)
    P = np.asarray(P, dtype=float)
    if P.shape != K.shape + (3,) or S.shape != K.shape or (K & S).any() or not S.any():
        raise ValueError("Expected an XYZ mesh and disjoint known and target masks")
    if not np.isfinite(P[K]).all() or K.sum() < 4:
        raise ValueError("Supply a finite approved strip")
    pts = np.argwhere(K)
    if np.linalg.matrix_rank(pts - pts[0]) < 2:
        raise ValueError("Approved cells must span two grid directions")
    if S.sum() > 40000 or K.sum() > 100000:
        raise ValueError(
            "Trace smaller patches and restrict the known mask to a local collar"
        )
    cc, n = nd.label(S | K)
    if np.unique(cc[K]).size != n:
        raise ValueError("Disconnected target without an anchor")
    seed = np.where(K[..., None], P, -1.0)
    if not use_phase:
        result = init(seed, K, S)
    else:
        hull = ConvexHull(pts)
        eq = hull.equations
        reach = (np.argwhere(S) @ eq[:, :2].T + eq[:, 2]).max()
        # Wider spectral support for enclosed gaps. A large unsupported
        # overhang gets a moving front instead of a single extrapolation.
        gap = reach < 0
        edges = differences(K)[0]
        pitch = (
            float(np.median(np.linalg.norm(edges @ P[K], axis=1)))
            if edges.shape[0]
            else 5.0
        )
        if not (2.5 <= pitch <= 8):
            raise ValueError(
                "Expected a fine local mesh (approximately 5 voxels per cell)"
            )
        opts = dict(
            reg=6 if gap else 4,
            period=(13, 17, 23) if gap else (9, 12, 16),
            pitch=pitch,
            anchor=anchor,
            relax=relax,
        )
        fn = _walk if march and reach > 48 else _fit
        result = fn(seed, K, S, ct, np.asarray(offset), **opts)
    if not np.all(np.isfinite(result[S])):
        raise ValueError("Unstable solve. Provide a wider strip of approved cells.")
    result[~S] = P[~S]
    return result
