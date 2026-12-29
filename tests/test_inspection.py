"""Coordinate bounds and opt-in review timing without a DOM."""

import shutil
import subprocess
from pathlib import Path

import pytest

NODE = shutil.which("node")
SOURCE = Path(__file__).resolve().parents[1] / "lamina" / "inspection.js"


@pytest.mark.skipif(not NODE, reason="Requires Node.js")
def test_probe_and_stopwatch():
    checks = """
const assert=require('node:assert/strict');
const xy={start:[100,200,300],size:[20,30,17]};
assert.deepEqual(voxelAt(xy,4,[401.5,805.5,1201.5]),[0,1,0]);
assert.deepEqual(voxelAt(xy,4,[405.5,809.5,1267.49]),[1,2,16]);
assert.equal(voxelAt(xy,4,[405.5,809.5,1267.5]),null);
assert.equal(voxelAt(xy,1,[100,201,299.49]),null);
assert.equal(voxelAt(xy,1,[120,201,300]),null);
assert.equal(voxelAt(xy,1,[101,230,300]),null);
assert.equal(voxelAt(xy,1,[101,NaN,300]),null);
let t=0;
const timer=reviewClock(()=>t);
timer.add('probes');
assert.equal(timer.snapshot(),null);
timer.start();
t+=220;
timer.add('site',3);timer.add('site',3);
timer.add('plane',5);timer.add('plane',6);
timer.add('depth_changes');
timer.pause();
t+=9000;
timer.pause();timer.add('plane',7);timer.add('undo');
assert.equal(timer.snapshot().elapsed_ms,220);
timer.start();t+=120;timer.start();
timer.add('probes');timer.pause();
const result=timer.snapshot();
assert.deepEqual(result,{scope:'editor only',elapsed_ms:340,running:false,
  distinct_xy_frames:2,distinct_sites_changed:1,depth_changes:1,
  brush_strokes:0,region_actions:0,undo:0,strategy_changes:0,comparisons:0,probes:1,patch_download_requests:0,
  simulated_actions:0});
"""
    subprocess.run(
        [NODE, "-"], text=True, input=SOURCE.read_text() + checks, check=True
    )
