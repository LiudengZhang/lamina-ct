// Peak local disagreement with the rim-only fit, before depth edits.
// Match scipy.ndimage.gaussian_filter(abs(offsets), 2, mode='constant').
// No threshold is an acceptance or rejection rule.
function focusIndex(grid, offsets, width) {
  if (!offsets || !grid || !Number.isInteger(width) || width <= 0 ||
      !grid.length || offsets.length !== grid.length || grid.length % width) return null;
  const height = grid.length / width;
  const kernel = Array.from({length: 17}, (_, i) => Math.exp(-((i-8)**2)/8));
  const sum = kernel.reduce((x,y)=>x+y);
  const tmp = new Float64Array(grid.length);
  for (let i=0; i<grid.length; i++) {
    if (grid[i] !== 2) continue;
    if (!Number.isFinite(offsets[i])) return null;
    const y = Math.floor(i/width);
    for (let d=Math.max(-8,-y); d<=Math.min(8,height-1-y); d++) {
      tmp[i+d*width] += Math.abs(offsets[i])*kernel[d+8]/sum;
    }
  }
  let peak = 0, index = -1;
  for (let i=0; i<grid.length; i++) {
    if (grid[i] !== 2) continue;
    const x = i % width;
    let v = 0;
    for (let d=Math.max(-8,-x); d<=Math.min(8,width-1-x); d++) {
      v += tmp[i+d]*kernel[d+8]/sum;
    }
    if (v>peak){peak=v;index=i}
  }
  return index < 0 ? null : index;
}
