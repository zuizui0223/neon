import fs from 'node:fs';
function analyze(raw){
 const assert=(x,m)=>{if(!x)throw Error(m)};
 const data=raw.map(x=>({site:x.site,year:+x.crop_year,B:+x.beech_seed,C:+x.conifer_seed,now:+x.myodes_same+(+x.apodemus_same),next:+x.myodes_next+(+x.apodemus_next)}));
 assert(data.length===24&&new Set(data.map(x=>x.site+"-"+x.year)).size===24,"keys");
 const years=[...new Set(data.map(x=>x.year))].sort((a,b)=>a-b);assert(years.length===12&&years[0]===2007&&years[11]===2018,"year support");
 assert(data.every(r=>Object.values(r).slice(1).every(x=>Number.isFinite(x)&&x>=0)),"data");
 const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
 const weights=(v,frac,high)=>v.map(z=>Math.max(0,Math.min(1,(v.length*frac-v.filter(x=>high?x>z:x<z).length)/v.filter(x=>x===z).length)));
 const condition=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0)/a.reduce((s,x)=>s+x,0);
 const opportunities=["PFs","PFb"].map(site=>{const rs=data.filter(x=>x.site===site).sort((a,b)=>a.year-b.year),bl=weights(rs.map(x=>x.B),.25,false),bh=weights(rs.map(x=>x.B),.25,true),cl=weights(rs.map(x=>x.C),.25,false),ch=weights(rs.map(x=>x.C),.25,true);return{site,beech_low_conifer_high:condition(bl,ch),conifer_low_beech_high:condition(cl,bh),beech_low_conifer_low:condition(bl,cl),beech_low_years:rs.filter((x,i)=>bl[i]>0).map(x=>x.year),conifer_high_years:rs.filter((x,i)=>ch[i]>0).map(x=>x.year)}});
 // Forecast index after crop is known: leave both sites in same year out; standardization only training.
 // Fixed ridge objective mean squared error + lambda sum(beta^2). Site indicator not penalized.
 function solve(A,b){const n=b.length,M=A.map((r,i)=>[...r,b[i]]);for(let k=0;k<n;k++){let j=k;for(let i=k+1;i<n;i++)if(Math.abs(M[i][k])>Math.abs(M[j][k]))j=i;[M[k],M[j]]=[M[j],M[k]];const p=M[k][k];assert(Math.abs(p)>1e-12,"singular");for(let l=k;l<=n;l++)M[k][l]/=p;for(let i=0;i<n;i++)if(i!==k){let q=M[i][k];for(let l=k;l<=n;l++)M[i][l]-=q*M[k][l]}}return M.map(r=>r[n])}
 const models={focal:["B"],focal_background:["B","C"],focal_current:["B","now"],focal_background_current:["B","C","now"]};
 function fit(train,fields,lambda){
 const stats=fields.map(k=>{const v=train.map(r=>Math.log1p(r[k]));let m=avg(v),sd=Math.sqrt(avg(v.map(x=>(x-m)**2)));assert(sd>0,"scale");return {k,m,sd}});
 const x=r=>[1,+ (r.site==="PFb"),...stats.map(s=>(Math.log1p(r[s.k])-s.m)/s.sd)];
 const p=2+fields.length,H=Array.from({length:p},()=>Array(p).fill(0)),b=Array(p).fill(0);
 for(const r of train){const z=x(r),y=Math.log1p(r.next);for(let j=0;j<p;j++){b[j]+=z[j]*y/train.length;for(let k=0;k<p;k++)H[j][k]+=z[j]*z[k]/train.length}}
 for(let j=2;j<p;j++)H[j][j]+=lambda;
 const beta=solve(H,b);
 return r=>x(r).reduce((s,v,i)=>s+v*beta[i],0);
 }
 const results=[.01,.1,1].map(lambda=>{
 const folds=years.map(year=>{const train=data.filter(x=>x.year!==year),test=data.filter(x=>x.year===year);
 const predictions=Object.fromEntries(Object.entries(models).map(([m,fields])=>{const f=fit(train,fields,lambda);return[m,test.map(r=>({site:r.site,actual:Math.log1p(r.next),pred:f(r)}))]}));
 return{year,predictions,mse:Object.fromEntries(Object.entries(predictions).map(([m,v])=>[m,avg(v.map(x=>(x.pred-x.actual)**2))]))}});
 const mse=Object.fromEntries(Object.keys(models).map(m=>[m,avg(folds.map(f=>f.mse[m]))]));
 return{lambda,mse,background_gain_focal:1-mse.focal_background/mse.focal,background_gain_with_current:1-mse.focal_background_current/mse.focal_current,years_improved_with_current:folds.filter(f=>f.mse.focal_background_current<f.mse.focal_current).length,folds};
 });
 return {scope:"Exploratory single-landscape 2 sites, 12 years, correlated plots. Beech and conifer seed rain are resource proxies, no seed energy, consumption, cache duration or causation. Year held out jointly, future crop not used; actual annual crop known retrospectively. Capture per grid-night, not density. Combined captures across two taxa. Rank-tail categories use fractional cutoff weights. Ridge regularization sensitivity fixed before effects; no p-values.",n_sites:2,n_years:12,n_rows:24,opportunities,primary_lambda:.1,results};
}
const r=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));console.log(JSON.stringify(analyze(r.rothwald),null,2));
