// Additional review hint only. A standard warning always takes precedence.
// Compare with lamina.consistency.advice in selected-level CT voxels.
function advice(marks) {
  if(marks.length!==5 || marks.some(v=>v===null))return null;
  let top=null, peak=0, runner=0;
  for(let i=0;i<5;i++){
    const others=marks.slice();
    others[i]=null;
    const discrepancy=Math.abs(marks[i]-response(others)[index(i)]);
    if(discrepancy>peak){
      runner=peak;peak=discrepancy;top=i;
    }else if(discrepancy>runner)runner=discrepancy;
  }
  return peak>7 && peak<=8 && peak-runner>=3 ? top : null;
}
