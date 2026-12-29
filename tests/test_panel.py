"""Execute the embedded, DOM-free editor against known CT, geometry and edits."""

import base64
import io
import json
import shutil
import subprocess
from zipfile import ZipFile

import numpy as np
import pytest
import tifffile
import zarr
from PIL import Image

from lamina import cli, panel
from lamina.guidance import plan

NODE = shutil.which("node")
ORIGIN = np.array([101, 203, 307])
SCALE = [0.0625, 0.06]
WINDOW = np.s_[10:22, 12:29]


@pytest.fixture
def patch():
    # Asymmetric crop and oblique plane distinguish XYZ from ZYX and rows from cols.
    r, c = np.mgrid[:26, :32]
    known = np.zeros(r.shape, bool)
    known[WINDOW] = True
    known[10:12, 12:14] = False
    solve = np.zeros_like(known)
    solve[13:20, 16:26] = True
    known[solve] = False
    mesh = ORIGIN + np.stack((4 * c - 34, 4 * r - 27, 36 + c * 0.5 + r), axis=-1)
    mesh[~(known | solve)] = -1
    z, y, x = np.ogrid[:110, :78, :96]
    ct = (1 + 3 * z + 2 * y + x).astype("u2")
    return mesh, known, solve, ct


def run_editor(path, moves):
    html = path.read_text(encoding="utf8")
    assert html.count("<script>") == html.count("</script>") == 1
    script, marker, _ = html.split("<script>", 1)[1].partition("// UI")
    assert (
        marker and "/* PATCH_ZIP */" not in script and "/* CASE_DATA */" not in script
    )
    js = (
        script
        + """
const marks = MARKS;
const field = response(marks);
const out = corrected(field);
require("assert").strictEqual(corrected(new Float64Array(total).fill(1e6)),null);
const zip = patchZip(out,h,w,data.scale,provenance(marks));
process.stdout.write(JSON.stringify({field:[...field],zip:Buffer.from(zip).toString('base64')}));
""".replace("MARKS", json.dumps(moves))
    )
    proc = subprocess.run(
        [NODE, "-"], text=True, input=js, stdout=subprocess.PIPE, check=True
    )
    result = json.loads(proc.stdout)
    with ZipFile(io.BytesIO(base64.b64decode(result["zip"]))) as z:
        xyz = np.stack(
            [
                tifffile.imread(io.BytesIO(z.read(f"proposal.tifxyz/{a}.tif")))
                for a in "xyz"
            ],
            -1,
        )
        meta = json.loads(z.read("proposal.tifxyz/meta.json"))
        assert meta["scale"] == SCALE
        review = json.loads(z.read("review.json"))
    return np.array(result["field"]).reshape(xyz.shape[:2]), xyz, review


@pytest.mark.skipif(NODE is None, reason="requires Node.js")
@pytest.mark.parametrize(
    "moves",
    [
        [None] * 5,
        [None, 3.5, None, 0, -2.5],
        [-1, 0, 4.5, -3, 2],
    ],
)
def test_editor_matches_python(patch, moves, tmp_path):
    mesh, known, solve, ct = patch
    title = "纸莎草 </script><script>"
    data = panel.package(
        mesh,
        known,
        solve,
        ct,
        ORIGIN,
        SCALE,
        level=2,
        grid_origin=(107, 207),
        title=title,
    )
    path = tmp_path / "review.html"
    panel.save(path, data)
    with pytest.raises(FileExistsError):
        panel.save(path, data)
    field, xyz, review = run_editor(path, moves)
    active = [i for i, move in enumerate(moves) if move is not None]
    shifts = [moves[i] for i in active]
    ref = plan(mesh, known, solve)
    np.testing.assert_allclose(field, ref.response(active, shifts)[WINDOW], atol=1e-11)
    corrected = ref.apply(mesh, active, shifts)
    result = np.where((known | solve)[..., None], corrected * 4 + 1.5, -1)
    np.testing.assert_array_equal(xyz, result[WINDOW].astype("f4"))
    assert review["origin_rc"] == [117, 219]
    assert review["source"] == title and review["level"] == 2
    assert review["sites"] == [
        {"row": r + 107, "col": c + 207, "shift": move}
        for (r, c), move in zip(ref.sites, moves)
    ]


def test_ct_stack_orientation(patch):
    mesh, known, solve, ct = patch
    data = panel.package(mesh, known, solve, ct, ORIGIN, SCALE)
    step = data["step"]
    texture = np.frombuffer(base64.b64decode(data["texture"]), "u1").reshape(
        (data["h"] - 1) * step + 1, (data["w"] - 1) * step + 1, 37
    )
    assert not texture[0, 0].any()
    # Positive normal is row x col, with negative z. CT increases most strongly in z.
    for r, c in data["sites"]:
        profile = texture[r * step, c * step].astype(float)
        assert np.all(np.diff(profile) <= 0) and profile[0] > profile[-1]
        assert (
            texture[(r + 1) * step, c * step, 18]
            > texture[r * step, (c + 1) * step, 18]
        )


@pytest.mark.skipif(NODE is None, reason="requires Node.js")
def test_cli_review_crops_and_keeps_pin(patch, tmp_path):
    mesh, known, solve, ct = patch
    sheet = tmp_path / "input.tifxyz"
    sheet.mkdir()
    inp = mesh * 4 + 1.5
    pin = inp[14, 17].copy()
    inp[~known] = 1e6  # Deliberately unusable hidden geometry.
    for i, a in enumerate("xyz"):
        tifffile.imwrite(sheet / f"{a}.tif", inp[..., i].astype("f4"))
    (sheet / "meta.json").write_text(json.dumps({"scale": SCALE}))
    for name, mask in [("known", known), ("solve", solve)]:
        Image.fromarray(mask.astype("u1")).save(tmp_path / f"{name}.png")
    zarr.save(str(tmp_path / "ct.zarr"), ct)
    pins = tmp_path / "pins.csv"
    pins.write_text("row,col,x,y,z\n14,17," + ",".join(map(str, pin)) + "\n")
    out = tmp_path / "out.tifxyz"
    path = tmp_path / "review.html"
    cli.main(
        [
            "--sheet",
            str(sheet),
            "--known",
            str(tmp_path / "known.png"),
            "--solve",
            str(tmp_path / "solve.png"),
            "--volume",
            str(tmp_path / "ct.zarr"),
            "--origin",
            *map(str, ORIGIN),
            "--level",
            "2",
            "--pins",
            str(pins),
            "--out",
            str(out),
            "--review",
            str(path),
        ]
    )
    traced, _, _ = cli._sheet(out)
    _, initial, review = run_editor(path, [None] * 5)
    assert review["origin_rc"] == [10, 12]
    np.testing.assert_array_equal(
        initial, np.where((known | solve)[..., None], traced, -1)[WINDOW]
    )
    _, edited, _ = run_editor(path, [3, None, None, None, None])
    np.testing.assert_array_equal(edited[4, 5], pin)
    np.testing.assert_array_equal(edited[known[WINDOW]], initial[known[WINDOW]])
    assert np.any(edited != initial)
