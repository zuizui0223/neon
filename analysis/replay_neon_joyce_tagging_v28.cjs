// Reproduce aggregate V28 bounds; no raw seed histories required.
const fs=require('node:fs');
function calc(rows){
 const sum=x=>x.reduce((a,b)=>a+b,0),n=sum(rows.map(r=>r.cases));
 function at(t){
  const counts=[0,1,2].map(i=>sum(rows.map(r=>r[t+"_case"][i])));
  if(sum(counts)!==n)throw Error("invalid case counts");
  const cb=[counts[0]/n,(counts[0]+counts[2])/n];
  const rb=[0,1].map(i=>sum(rows.map(r=>{const z=r[t+"_ref"];return r.cases*(z[0]+i*z[2])/sum(z)}))/n);
  return {case_counts:{damage:counts[0],intact:counts[1],unknown:counts[2]},case_damage_bounds:cb,reference_damage_bounds:rb,difference_bounds:[cb[0]-rb[1],cb[1]-rb[0]],confirmed_damage_difference:cb[0]-rb[0],mean_references_per_case:sum(rows.map(r=>r.cases*sum(r[t+"_ref"])))/n};
 }
 return {matched_cases:n,sites:[...new Set(rows.map(r=>r.site))].map(site=>({site,cases:sum(rows.filter(r=>r.site===site).map(r=>r.cases))})),next:at("next"),terminal:at("end")};
}
const d=JSON.parse(fs.readFileSync('results/neon_joyce_tagging_v28_20261129.json','utf8'));console.log(JSON.stringify(Object.fromEntries(['primary','inclusive','notes_NA'].map(m=>[m,calc(d.derived_groups.filter(r=>r.mode===m))])),null,2));
