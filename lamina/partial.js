// Exclusions refer only to the original four-connected gap. The fitted
// surface is immutable. Removing a vertex never moves the rest of the fit.
function connectedGrid(grid, excluded, width) {
  const visible = new Uint8Array(grid.length);
  const queue = new Int32Array(grid.length);
  let head=0, tail=0;
  const eligible=i=>grid[i] && !excluded[i];
  // Flood through *complete quads*, exactly the faces present on export.
  // A thin chain of dangling vertices must not support a disconnected island.
  function visit(i) {
    if (!visible[i]) {
      visible[i]=grid[i];
      queue[tail++]=i;
    }
  }
  function quad(i) {
    if(i<0||i%width===width-1||i+width+1>=grid.length)return;
    if(eligible(i)&&eligible(i+1)&&eligible(i+width)&&eligible(i+width+1)){
      visit(i);visit(i+1);visit(i+width);visit(i+width+1);
    }
  }
  for(let i=0;i<grid.length;i++)if(grid[i]===1)visit(i);
  while(head<tail){
    const k=queue[head++];
    quad(k);quad(k-1);quad(k-width);quad(k-width-1);
  }
  return visible;
}

function omitFromMesh(coords, indices) {
  if (!indices.length) return coords;
  const result = coords.slice();
  for(const i of indices) result.fill(-1,3*i,3*i+3);
  return result;
}

function recordOmissions(review, indices) {
  // Legacy importers must stop, never silently fill a partial export.
  return indices.length ? {...review,panel_id:"partial-v1/"+review.panel_id,
                          open_indices:indices} : review;
}

function brushCells(excluded, grid, width, row, col, radius, omit) {
  const h=grid.length/width;
  for(let r=Math.max(0,row-radius);r<=Math.min(h-1,row+radius);r++) {
    for(let c=Math.max(0,col-radius);c<=Math.min(width-1,col+radius);c++) {
      if ((r-row)**2+(c-col)**2<=radius**2 && grid[r*width+c]===2)
        excluded[r*width+c]=omit ? 1 : 0;
    }
  }
}

// Convert viewport clicks to vertex centres, respecting the CSS contain fit.
function gridPoint(x,y,rect,stride,rows,step) {
  const fit=Math.min(rect.width/stride,rect.height/rows);
  const px=(x-rect.left-(rect.width-fit*stride)/2)/fit;
  const py=(y-rect.top-(rect.height-fit*rows)/2)/fit;
  if(px<0||py<0||px>=stride||py>=rows) return null;
  return [(py-.5)/step,(px-.5)/step];
}
