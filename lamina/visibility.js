// The preview uses contrast-scaled CT. A black interval may be caused by
// clipping, a real void or a masked scan. Never use this to accept a depth.
function darkInterval(texture,pixel,depth){
  if(!Number.isFinite(depth)||Math.abs(depth)>16)return false;
  const base=pixel*37+18;
  for(let z=Math.floor(depth-2);z<=Math.ceil(depth+2);z++){
    if(texture[base+z]!==0)return false;
  }
  return true;
}

function nextLitSite(start,marks,retained,dark){
  for(let n=1;n<marks.length;n++){
    const j=(start+n)%marks.length;
    if(marks[j]===null&&retained(j)&&!dark(j))return j;
  }
  return null;
}
