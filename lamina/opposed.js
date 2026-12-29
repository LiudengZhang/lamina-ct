// Mirror lamina.opposed.response in CT-level voxels. All depths are
// interpolated on the complete starting proposal, before exclusions.
const rimOffsets = data.rimOffsets ? decode(data.rimOffsets,Float64Array) : null;
function opposedResponse(moves) {
  const field = response(moves);
  const ids = sites.map((_, i) => i).filter(i => moves[i] !== null);
  if (!ids.length) return field;
  const v = ids.map(i => moves[i]);
  const weight = clamp(Math.min(Math.max(...v), -Math.min(...v)) / 8, 0, 1);
  if (!weight) return field;
  const residualAtMarks = moves.map((x, i) => x === null ? null : rimOffsets[index(i)]);
  const interp = response(residualAtMarks);
  for (let i = 0; i < total; i++) if (grid[i] === 2) {
    const r = Math.floor(i / w), c = i % w;
    let distance2 = Infinity;
    for (const j of ids) {
      const dr = sites[j][0] - r, dc = sites[j][1] - c;
      distance2 = Math.min(distance2, dr * dr + dc * dc);
    }
    const scale = 1 - weight * (1 - Math.exp(-distance2 / 72));
    field[i] = field[i] * scale + weight * clamp(rimOffsets[i] - interp[i], -8, 8);
  }
  return field;
}
