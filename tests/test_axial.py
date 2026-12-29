"""XYZ transforms, ray indexing and node-to-voxel consistency."""

import base64
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from lamina.axial import stack

HERE = Path(__file__).resolve().parents[1] / "lamina"
NODE = shutil.which("node")


def test_axial_plane_order_and_anchor():
    origin = np.array([110, 200, 305])
    z, y, x = np.ogrid[0:40, 0:240, 0:312]
    v = (2 * x + 3 * y + z * 10).astype("f4")
    q = np.array([[[151.0, 260.0, 319.0], [300.0, 315.0, 325.0]]])
    prior = q.copy()
    prior[0, 1, 1] += 5
    target = np.ones((1, 2), bool)
    a = stack(v, origin, q, target, prior, 4)
    assert a["rc"] == [0, 1] and a["frame"] == 8
    x, y, z = a["start"] - origin
    voxels = v[z : z + 17, y : y + 190, x : x + 272]
    lo, hi = np.percentile(voxels, [0.5, 99.8])
    wanted = np.clip((voxels.astype(float) - lo) * 255 / (hi - lo), 0, 255)
    actual = np.frombuffer(base64.b64decode(a["pixel"]), "u1").reshape(17, 190, 272)
    np.testing.assert_allclose(wanted, actual, atol=1)
    assert (a["start"][2] + 8) * 4 + 1.5 == 1301.5
    np.testing.assert_array_equal(
        np.frombuffer(base64.b64decode(a["prior"]), "<f8").reshape(q.shape),
        prior * 4 + 1.5,
    )


@pytest.mark.skipif(not NODE, reason="requires node")
def test_all_pixels_of_curved_sections():
    html = (HERE / "review.html").read_text()
    function = html[html.index("function sectionPixel(") :].split("}", 1)[0] + "}"
    assert "sample(sectionPixel(row,r,c,i,stride,step)," in html
    script = (
        function
        + """
const assert=require("assert").strict;
for(const step of [2,3,4,5]){
 const nc=61,nr=72,w=(nc-1)*step+1,h=(nr-1)*step+1;
 const r=39,c=31;
 for(let i=0;i<w;i++)assert.equal(sectionPixel(true,r,c,i,w,step),r*step*w+i);
 for(let i=0;i<h;i++)assert.equal(sectionPixel(false,r,c,i,w,step),i*w+c*step);
 assert.equal(sectionPixel(true,r,c,c*step,w,step),sectionPixel(false,r,c,r*step,w,step));
}
"""
    )
    subprocess.run([NODE, "-"], input=script, text=True, check=True)


@pytest.mark.skipif(not NODE, reason="requires node")
def test_triangles_and_shared_vertex():
    script = (
        (HERE / "axial.js").read_text()
        + """
const q=[0,0,0,  4,0,0,  0,2,2,  4,2,2];
console.log(JSON.stringify([
 cutPlane(q,[1,2,1,1],2,2,1),cutPlane(q,[1,1,1,1],2,2,2),
 cutPlane(q,[0,1,1,1],2,2,1),cutPlane(q,[1,1,1,1],2,2,-1)
]));
"""
    )
    result = subprocess.run(
        [NODE, "-"], input=script, text=True, check=True, capture_output=True
    )
    a, b, c, d = json.loads(result.stdout)
    assert a[0] == [] and b[1] == []
    for values, y in ((a[1], 1), (b[0], 2)):
        assert sorted(values[::2]) == [0, 2 if y == 1 else 0, 2 if y == 1 else 0, 4]
        assert values[1::2] == [y] * 4
    assert c == d == [[], []]
