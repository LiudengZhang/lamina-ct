"""Ensure brush topology and warning groups agree with an isolated replay."""

import shutil
import subprocess
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "lamina" / "isolated.js"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="Node.js required")


def test_preview_warnings_never_compare_disconnected_pieces():
    source = (
        SRC.read_text()
        + """
const assert=require("node:assert/strict"), index=i=>i;
const split={parts:2,labels:[1,1,2,2,2]};
const suspect=m=>m.filter(v=>v!==null).length>=3?m.indexOf(8):null;
const advice=m=>m.includes(null)?null:0;
const marks=[8,0,1,1,8];
const groups=partMarks(marks,split);
assert.deepEqual(groups.map(g=>g.marks),[[8,0,null,null,null],[null,null,1,1,8]]);
assert.deepEqual(partWarning(groups),{strong:4,check:4});
assert.deepEqual(partWarning(partMarks(marks,null)),{strong:0,check:0});
assert.deepEqual(partWarning(partMarks([8,0,1,1,null],split)),{strong:null,check:null});
assert.deepEqual(marks,[8,0,1,1,8]);
"""
    )
    subprocess.run(["node", "-e", source], check=True)
