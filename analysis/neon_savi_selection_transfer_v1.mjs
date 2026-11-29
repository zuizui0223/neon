import fs from 'node:fs';
function analyze(receipt) {
 const src=receipt.find(r=>r.doi==="10.1038/s41598-019-50676-1");
 if(!src||src.xml.sha256!=="2b402dea87cb77a2efc1099ac8c6dba238950f9c8e2649f08a2420208f245ffe")throw Error("wrong source");
 const T2=src.tables.find(t=>t.label==="Table 2").rows,T3=src.tables.find(t=>t.label==="Table 3").rows;
 const months=["Nov.","Jan.","Mar.","May","Jul.","Sep."],ns=[20,15,10,15,13,11];
 const assert=(v,msg)=>{if(!v)throw Error(msg)};
 const avg=x=>x.reduce((a,b)=>a+b,0)/x.length;
 assert(JSON.stringify(T2[0].slice(1))===JSON.stringify(months)&&JSON.stringify(T3[1])===JSON.stringify(months),"month order");
 const A=T2.slice(1,-1),Q=T3.slice(2);
 assert(T2.at(-1)[0]==="Total"&&A.length===33&&Q.length===33&&A.every((r,i)=>r[0]===Q[i][0]),"taxonomy/key order");
 const taxa=A.filter(r=>r.slice(1).every(x=>Number(x)>0)).map(r=>r[0]);
 const records=[];
 for(let i=0;i<A.length;i++)for(let m=0;m<6;m++){const cov=Number(A[i][m+1]),q=Q[i][m+1];if(q==="—")continue;const p=Number(q),n=ns[m],k=Math.round(p*n/100);assert(Number.isFinite(cov)&&Number.isFinite(p)&&Math.abs(100*k/n-p)<=.00500001,"count rounding");if(taxa.includes(A[i][0]))records.push({taxon:A[i][0],month:m,cover:cov,n,k,p:k/n});}
 assert(records.length===6*taxa.length,"matched cells");
 const sig=x=>x>=0?1/(1+Math.exp(-x)):Math.exp(x)/(1+Math.exp(x));
 const dot=(x,y)=>x.reduce((a,v,i)=>a+v*y[i],0);
 function solve(M,v){const C=M.map((r,i)=>r.slice().concat(v[i])),n=v.length;for(let k=0;k<n;k++){let j=k;for(let i=k+1;i<n;i++)if(Math.abs(C[i][k])>Math.abs(C[j][k]))j=i;[C[k],C[j]]=[C[j],C[k]];assert(Math.abs(C[k][k])>1e-10,"singular");let p=C[k][k];for(let l=k;l<=n;l++)C[k][l]/=p;for(let i=0;i<n;i++)if(i!==k){let q=C[i][k];for(let l=k;l<=n;l++)C[i][l]-=q*C[k][l];}}return C.map(r=>r[n]);}
 function fit(train,mode,lambda){
 const logs=train.map(r=>Math.log(r.cover)),center=avg(logs),scale=Math.sqrt(avg(logs.map(x=>(x-center)**2)));
 const x=r=>[1,...(mode.includes("cover")?[(Math.log(r.cover)-center)/scale]:[]),...(mode.includes("taxon")?taxa.map(t=>Number(t===r.taxon)):[])];
 const X=train.map(x),y=train.map(r=>r.p),p=X[0].length,n=y.length;
 let beta=Array(p).fill(0);
 const objective=B=>avg(X.map((z,i)=>{let a=dot(z,B);return Math.max(a,0)+Math.log1p(Math.exp(-Math.abs(a)))-y[i]*a;}))+lambda/2*B.slice(1).reduce((a,b)=>a+b*b,0);
 let grad;
 for(let iter=0;iter<100;iter++){grad=Array(p).fill(0);const H=Array.from({length:p},()=>Array(p).fill(0));for(let i=0;i<n;i++){let prob=sig(dot(X[i],beta)),w=prob*(1-prob);for(let j=0;j<p;j++){grad[j]+=(prob-y[i])*X[i][j]/n;for(let k=0;k<p;k++)H[j][k]+=w*X[i][j]*X[i][k]/n;}}for(let j=1;j<p;j++){grad[j]+=lambda*beta[j];H[j][j]+=lambda;}if(Math.max(...grad.map(Math.abs))<1e-9)break;let step=solve(H,grad),rate=1,old=objective(beta);while(rate>1e-8){let B=beta.map((v,i)=>v-rate*step[i]);if(objective(B)<=old+1e-12){beta=B;break;}rate/=2;}assert(rate>1e-8,"line search");}
 assert(Math.max(...grad.map(Math.abs))<1e-7,"optimizer convergence");
 return r=>sig(dot(x(r),beta));
 }
 const configs=[];
 for(const lambda of [.005,.02,.1]){
 const folds=[];
 for(let m=0;m<6;m++){const train=records.filter(r=>r.month!==m),test=records.filter(r=>r.month===m);const pred={pooled:fit(train,"pooled",lambda),cover:fit(train,"cover",lambda),taxon:fit(train,"taxon",lambda),cover_taxon:fit(train,"cover_taxon",lambda)};
 const scores=Object.fromEntries(Object.entries(pred).map(([key,f])=>[key,avg(test.map(r=>(f(r)-r.p)**2))]));folds.push({month:months[m],scores,gain_identity_over_cover:scores.cover-scores.cover_taxon});}
 const mse=Object.fromEntries(["pooled","cover","taxon","cover_taxon"].map(key=>[key,avg(folds.map(f=>f.scores[key]))]));
 configs.push({lambda,mse,cover_plus_taxon_gain:mse.cover-mse.cover_taxon,months_improved:folds.filter(f=>f.gain_identity_over_cover>0).length,folds});}
 return {scope:"Exploratory held-month prediction of published fraction of sampled voles whose qPCR relative DNA share exceeded estimated vegetation cover. Not actual dietary composition, seed consumption, fixed selection coefficient or independent individual plasticity. Positive cover in all six months; exclude zero-cover threshold artifacts. Equal cell/held month weighting. Ridge logistic on log cover and identity, no p-values; only one orchard/year. No validation beyond source. Source n per Table 4 and Results; Table 1 caption and Table 5 January n inconsistent, not used.",all_taxa:33,positive_all_months:taxa,n_cells:records.length,n_vole_samples:ns.reduce((a,b)=>a+b,0),configs,primary_lambda:.02,source_xml_sha256:src.xml.sha256};
}
const receipt=JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
console.log(JSON.stringify(analyze(receipt),null,2));
