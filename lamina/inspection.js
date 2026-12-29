// Read-only probe. The XY stack uses selected-level voxel centers. Do not
// substitute the edge of the crop when the requested point is outside it.
function voxelAt(stack, zoom, point) {
  if (!stack || !point || point.length !== 3) return null;
  const local = Array.from(point, (v,j)=>(v-(zoom-1)/2)/zoom-stack.start[j]);
  if (!local.every((v,j)=>Number.isFinite(v)&&v>=-.5&&v<stack.size[j]-.5)) return null;
  return [local[0], local[1], Math.max(0,Math.round(local[2]))];
}

function locator(ctx,x,y) {
  ctx.save();
  ctx.beginPath();
  ctx.arc(x,y,11,0,Math.PI*2);
  ctx.lineWidth=5;ctx.strokeStyle='#0b1c27';ctx.stroke();
  ctx.lineWidth=2.5;ctx.strokeStyle='#79efff';ctx.stroke();
  ctx.restore();
}

// Caller supplies monotonic milliseconds. Count events only while running.
// No user identifiers, wall-clock timestamps or measurement outside this page.
function reviewClock(now) {
  let start=null, spent=0, begun=false;
  const counts={depth_changes:0,brush_strokes:0,region_actions:0,undo:0,strategy_changes:0,comparisons:0,
                probes:0,patch_download_requests:0,simulated_actions:0};
  const planes=new Set(), sites=new Set();
  function add(key,value) {
    if(start===null)return;
    if(key==='plane')planes.add(value);
    else if(key==='site')sites.add(value);
    else if(Object.hasOwn(counts,key))counts[key]++;
  }
  return {
    running:()=>start!==null,
    start(){if(start===null){begun=true;start=now()}},
    pause(){if(start!==null){spent+=now()-start;start=null}},
    add,
    snapshot(){
      if(!begun)return null;
      const elapsed=spent+(start===null?0:now()-start);
      return {scope:'editor only',elapsed_ms:Math.round(elapsed),running:start!==null,
              distinct_xy_frames:planes.size,distinct_sites_changed:sites.size,...counts};
    }
  };
}
