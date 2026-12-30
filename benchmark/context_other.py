"""Draw one 200-cell window per transfer chart before scoring either layout."""

import hashlib
import json

import numpy as np
from scipy.ndimage import binary_erosion

from . import bridge_mark as bm
from . import large_other as l
from . import visible_sites as v
from .build_holdouts import get_mesh
from .context_cases import FILE


def other(
    mesh,
    *,
    next_pair=False,
    sparse_pair=False,
    mark_pair=False,
    wide_pair=False,
    confirm_pair=False,
    guard_pair=False,
    spread_pair=False,
):
    if (
        sum(
            (
                next_pair,
                sparse_pair,
                mark_pair,
                wide_pair,
                confirm_pair,
                guard_pair,
                spread_pair,
            )
        )
        > 1
    ):
        raise ValueError("Choose one draw")
    seed = 2026123011 if next_pair else 2026123007
    seed = 2026123012 if sparse_pair else seed
    extended = wide_pair or confirm_pair or guard_pair or spread_pair
    prior = [x[0] for x in other(mesh, mark_pair=True)] if extended else []
    if spread_pair:
        prior.extend(x[0] for x in other(mesh, guard_pair=True))
    if guard_pair or spread_pair:
        prior.extend(x[0] for x in other(mesh, confirm_pair=True))
    if confirm_pair or guard_pair or spread_pair:
        prior.extend(x[0] for x in other(mesh, wide_pair=True))
    seed = 2026123013 if mark_pair else seed
    seed = 2026123014 if wide_pair else seed
    seed = 2026123015 if confirm_pair else seed
    seed = 2026123016 if guard_pair else seed
    rng = np.random.default_rng(2026123017 if spread_pair else seed)
    for src in v.SOURCES:
        xyz = get_mesh(mesh, src)
        valid = binary_erosion((np.isfinite(xyz) & (xyz > 0)).all(-1), iterations=2)
        boxes = v.previous(src, xyz)
        for path in [v.MANIFEST, l.MANIFEST]:
            data = json.loads(path.read_text())
            boxes.extend(
                (*x["origin"], data["extent"], data["extent"])
                for x in data["cases"]
                if x["mesh"] == src["mesh"]
            )
        boxes.extend(
            (*x["origin"], 80, 128) for x in bm.OLD + bm.NEW if x["mesh"] == src["mesh"]
        )
        if next_pair or sparse_pair or mark_pair or extended:
            old = json.loads(FILE.with_name("context_other.json").read_text())
            if sparse_pair or mark_pair or extended:
                old.extend(
                    json.loads(FILE.with_name("span_stiff.json").read_text())["cases"]
                )
            if mark_pair or extended:
                old.extend(
                    json.loads(FILE.with_name("span_sparse.json").read_text())["cases"]
                )
            old.extend(prior)
            boxes.extend(
                (*row["origin"], 200, 200) for row in old if row["mesh"] == src["mesh"]
            )
            # Reserve previously unseen targets. Only the surrounding band can overlap.
            left = valid.copy()
            for r, c, h, w in boxes:
                left[r : r + h, c : c + w] = False
            good = _squares(left, 160)[20:-20, 20:-20] & _squares(valid, 200)
        else:
            for r, c, h, w in boxes:
                valid[max(0, r - 15) : r + h + 15, max(0, c - 15) : c + w + 15] = False
            good = _squares(valid, 200)
        if (confirm_pair or guard_pair or spread_pair) and not good.any():
            continue
        n = 200
        r, c = map(int, np.unravel_index(rng.choice(np.flatnonzero(good)), good.shape))
        factor = 2 ** int(src["ct"].split("/")[-1])
        p = ((xyz[r : r + n, c : c + n] - (factor - 1) / 2) / factor).astype("<f4")
        dy, dx = np.gradient(p.astype(float), axis=(0, 1))
        normal = np.cross(dx, dy)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        s = np.zeros((n, n), bool)
        s[20:-20, 20:-20] = True
        with np.load(FILE.with_suffix(".npz")) as masks:
            for name in list(json.loads(FILE.read_text()))[:2]:
                k = masks[name][12:-12, 12:-12]
                layout = name.split("_context_")[1].split("_")[0]
                prefix = (
                    "__stiff_" if next_pair else "__sparse_" if sparse_pair else "__"
                )
                if mark_pair or extended:
                    if layout != "between":
                        continue
                    prefix = (
                        "__spread_"
                        if spread_pair
                        else "__guard_"
                        if guard_pair
                        else "__confirm_"
                        if confirm_pair
                        else "__wide_"
                        if wide_pair
                        else "__mark_"
                    )
                case = {
                    "name": src["surface"] + prefix + layout,
                    "origin": [r, c],
                    "mesh": src["mesh"],
                    "ct": src["ct"],
                    "spacing_vox": 122.2 / src["pitch"],
                    "mask": name,
                    "case": {"layout": layout},
                    "xyz_sha256": hashlib.sha256(p.tobytes()).hexdigest(),
                }
                yield (
                    case,
                    p,
                    normal.astype("f4"),
                    k,
                    s,
                    np.where(k[..., None], p, -1.0).astype(float),
                )


def _squares(valid, n):
    ii = np.pad(valid.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return ii[n:, n:] - ii[:-n, n:] - ii[n:, :-n] + ii[:-n, :-n] == n * n
