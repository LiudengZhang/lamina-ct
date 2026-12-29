"""Control the preview warning at half-voxel shifts and on partial repairs."""

import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
def test_dark_interval_and_skip():
    source = (Path(__file__).parents[1] / "lamina/visibility.js").read_text()
    subprocess.run(
        [
            "node",
            "-e",
            source
            + """
const assert = require('node:assert/strict');
const rays = new Uint8Array(3*37);
rays[36]=rays[74]=1;
assert.ok(darkInterval(rays,1,16));
assert.ok(darkInterval(rays,1,-16));
assert.equal(darkInterval(rays,1,16.01),false);
assert.equal(darkInterval(rays,1,NaN),false);
rays[37+18+3]=1;
assert.ok(darkInterval(rays,1,0));
assert.equal(darkInterval(rays,1,0.5),false);
rays[37+18-3]=1;
assert.equal(darkInterval(rays,1,-0.5),false);
const marks = [null,0,null,null,null];
assert.equal(nextLitSite(4,marks,i=>i!==0,i=>i===2),3);
assert.equal(nextLitSite(4,marks,i=>i!==0,i=>i!==1),null);
assert.equal(nextLitSite(3,marks,()=>true,()=>true),null);
assert.deepEqual(marks,[null,0,null,null,null]);
""",
        ],
        check=True,
    )


def test_independent_edits_match_the_two_shipped_kits():
    import csv

    from benchmark.match_visibility import CASES, REFERENCE, replay

    with REFERENCE.open() as f:
        expected = list(csv.DictReader(f))
    rows = [row for key in CASES for row in replay(key)]
    assert len(rows) == 10
    assert [{k: str(v) for k, v in r.items()} for r in rows] == expected
    for r in rows:
        assert r["before"] - r["fixed"] + r["added"] == r["after"]
        assert r["scored"] == 6395
