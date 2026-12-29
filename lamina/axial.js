// Triangle intersections at a fixed scanner Z. Match vc_tifxyz2obj (01 to 10).
// Half-open edges avoid double intersections when a vertex lies on the plane.
function cutPlane(q, mask, w, h, z) {
  const paths = [[], []];
  function triangle(a,b,c) {
    if (!mask[a] || !mask[b] || !mask[c]) return;
    const line = paths[mask[a]===1 && mask[b]===1 && mask[c]===1 ? 0 : 1];
    const edge = (i,j) => {
      const s=q[i+2], t=q[j+2];
      if ((s<z)===(t<z)) return;
      const f=(z-s)/(t-s);
      line.push(q[i]+f*(q[j]-q[i]), q[i+1]+f*(q[j+1]-q[i+1]));
    };
    edge(a*3,b*3); edge(b*3,c*3); edge(c*3,a*3);
  }
  for(let r=0;r<h-1;r++) for(let c=0;c<w-1;c++){
    const i=r*w+c;
    if(!mask[i]||!mask[i+1]||!mask[i+w]||!mask[i+w+1]) continue;
    triangle(i,i+1,i+w); triangle(i+1,i+w,i+w+1);
  }
  return paths;
}

function paintPlane(canvas,stack,pixels,frame,channels,mask,w,h,zoom,showRim=true) {
  const [width,height]=stack.size,[x,y,start]=stack.start;
  const off=(zoom-1)/2, z=(start+frame)*zoom+off;
  const ctx=canvas.getContext('2d'), source=document.createElement('canvas');
  const n=width*height;
  source.width=width;source.height=height;
  const src=source.getContext('2d'), image=src.createImageData(width,height);
  for(let i=0;i<n;i++){
    const v=pixels[frame*n+i];
    image.data.set([v,v,v,255],i*4);
  }
  src.putImageData(image,0,0);
  canvas.width=width*4; canvas.height=height*4;
  ctx.drawImage(source,0,0,canvas.width,canvas.height);
  function stroke(values,color,width) {
    ctx.beginPath();
    for(let i=0;i<values.length;i+=4){
      ctx.moveTo(((values[i]-off)/zoom-x+.5)*4,((values[i+1]-off)/zoom-y+.5)*4);
      ctx.lineTo(((values[i+2]-off)/zoom-x+.5)*4,((values[i+3]-off)/zoom-y+.5)*4);
    }
    ctx.lineCap='round';
    ctx.lineWidth=width+2;ctx.strokeStyle='#00141dd9';ctx.stroke();
    ctx.lineWidth=width;ctx.strokeStyle=color;ctx.stroke();
  }
  for(const [q,color,active=mask] of channels) {
    const [rim,editable]=cutPlane(q,active,w,h,z);
    if(showRim)stroke(rim,'#ffdf86',2.5);
    if(color)stroke(editable,color,3);
  }
}
