// Connect editable corners of a complete exported quad, never through a
// fixed rim vertex. Mirror lamina.isolated.components in row-major order.
function cutParts(visible,width) {
  const labels=new Int32Array(visible.length),queue=new Int32Array(visible.length);
  let tail=0, parts=0;
  function visit(i) {
    if(visible[i]===2&&!labels[i]){labels[i]=parts;queue[tail++]=i}
  }
  function quad(i) {
    if(i<0||i%width===width-1||i+width+1>=visible.length)return;
    if(visible[i]&&visible[i+1]&&visible[i+width]&&visible[i+width+1]){
      visit(i);visit(i+1);visit(i+width);visit(i+width+1);
    }
  }
  for(let i=0,head=0;i<visible.length;i++){
    if(visible[i]!==2||labels[i])continue;
    parts++;visit(i);
    while(head<tail){
      const j=queue[head++];
      quad(j);quad(j-1);quad(j-width);quad(j-width-1);
    }
  }
  return {labels,parts};
}

// Group at most five sites, even when a brush stroke leaves many pieces.
// The same grouping drives the fit, consistency warnings and previews.
function partMarks(marks,split) {
  if(!split)return [{part:0,marks}];
  const groups=new Map();
  marks.forEach((v,i)=>{
    if(v===null)return;
    const part=split.labels[index(i)];
    if(!part)throw Error('A marked site was excluded');
    if(!groups.has(part))groups.set(part,Array(marks.length).fill(null));
    groups.get(part)[i]=v;
  });
  return Array.from(groups,([part,marks])=>({part,marks}));
}
function partField(groups,split,local) {
  const solve=local?opposedResponse:response;
  if(!split)return solve(groups[0].marks);
  const out=new Float64Array(total);
  for(const {part,marks} of groups){
    const piece=solve(marks);
    for(let i=0;i<total;i++)if(split.labels[i]===part)out[i]=piece[i];
  }
  return out;
}
function partWarning(groups) {
  // Three marks are required for a warning, so at most one piece qualifies.
  for(const {marks} of groups){
    const strong=suspect(marks);
    if(strong!==null)return {strong,check:strong};
    const hint=advice(marks);
    if(hint!==null)return {strong:null,check:hint};
  }
  return {strong:null,check:null};
}
