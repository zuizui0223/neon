// Aylward et al. 2022, Ecology and Evolution, DOI 10.1002/ece3.9121.
// Table 2A/B published point estimates transcribed. Not raw diet, resource availability or confidence intervals.
// Table includes taxa selected/avoided significantly in at least one context or pooled, i.e. outcome-ascertained.
// 2B labels summer sampling units, but CRES/EDEN were sampled late spring; not strict spatial-only contrast.
// Null = W=1. Other-context pooled mean and genus mean on log1p(W) scale, no fitted hyperparameters.
// Leave whole season/site out; 2B absent genera are null, not 0. >=2 training contexts per genus.
// Cross-axis: non-summer GYS phases -> non-GYS sites, same support gate. No inference of independent individuals.
const A={Atriplex:[1.45,2.43,2.36,3.36],Distichlis:[.58,.06,.73,.64],Grindelia:[.88,6.57,1.56,.13],Juncus:[0,0,.07,.07],Phragmites:[3.4,.17,.68,0],Rumex:[8.95,0,6.85,7.7],Salicornia:[1.37,1.32,1.29,.82]};
const B={Atriplex:[1.45,2.96,4.45,3.53,1.26],Distichlis:[.58,.82,.72,null,null],Frankenia:[null,1.83,4.45,null,1.13],Phragmites:[3.4,null,null,null,null],Rumex:[8.95,0,null,12.35,null],Salicornia:[1.37,2.56,1.73,.79,1.33]};
const labelsA=["summer","fall","winter","spring"],labelsB=["GYS","HS12","HS9","CRES","EDEN"];
const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
const assert=(p,m)=>{if(!p)throw Error(m)};
function records(t,labels){return Object.entries(t).flatMap(([taxon,vals])=>vals.flatMap((w,i)=>w===null?[]:[{taxon,context:labels[i],w}]))}
const a=records(A,labelsA),b=records(B,labelsB);
assert(a.length===28&&b.length===20,"counts");
for(const r of b.filter(r=>r.context==="GYS"))assert(A[r.taxon][0]===r.w,"GYS duplicate");
const transform={log1p:Math.log1p,sqrt:Math.sqrt,raw:x=>x};
function summarize(rows){const out={n:rows.length,contexts:[...new Set(rows.map(r=>r.context))],taxa:[...new Set(rows.map(r=>r.taxon))],models:{}};
 for(const model of ["neutral","pooled","identity"]){const e=rows.map(r=>r[model]-r.y);out.models[model]={MAE:mean(e.map(Math.abs)),MSE:mean(e.map(x=>x*x))};}
 const cm=out.models;out.identity_MAE_gain_over_neutral=1-cm.identity.MAE/cm.neutral.MAE;
 out.identity_MAE_gain_over_pooled=1-cm.identity.MAE/cm.pooled.MAE;
 out.context_scores=out.contexts.map(context=>{const rr=rows.filter(r=>r.context===context),mae=model=>mean(rr.map(r=>Math.abs(r[model]-r.y)));return {context,n:rr.length,neutral_MAE:mae("neutral"),pooled_MAE:mae("pooled"),identity_MAE:mae("identity")};});
 out.identity_wins_vs_pooled_contexts=out.context_scores.filter(r=>r.identity_MAE<r.pooled_MAE).length;
 out.identity_wins_vs_neutral_contexts=out.context_scores.filter(r=>r.identity_MAE<r.neutral_MAE).length;
 out.direction_agreement=rows.filter(r=>Math.sign(r.w-1)===Math.sign(r.identity-r.neutral)).length;
 return out;
}
function run(trainSource,testSource,mode,fn){const eligible=[];
 for(const r of testSource){const train=mode==="leave_context_out"?trainSource.filter(t=>t.context!==r.context):trainSource;
  const same=train.filter(t=>t.taxon===r.taxon);
  if(same.length<2)continue;
  eligible.push({...r,y:fn(r.w),neutral:fn(1),pooled:mean(train.map(x=>fn(x.w))),identity:mean(same.map(x=>fn(x.w)))});
 }
 return {...summarize(eligible),rows:eligible};
}
const result={scope:"Exploratory published aggregate only; selection-conditioned taxa and repeated contexts, not independent confirmation or direct seasonal-resource persistence test.",source:"https://doi.org/10.1002/ece3.9121",primary:"log1p, report raw and sqrt sensitivity; equal cell weighting; no significance test",source_A:A,source_B:B,results:[]};
for(const [scale,fn] of Object.entries(transform)){
 result.results.push({scale,temporal:run(a,a,"leave_context_out",fn),spatial_mixed_time:run(b,b,"leave_context_out",fn),non_summer_to_other_sites:run(a.filter(r=>r.context!=="summer"),b.filter(r=>r.context!=="GYS"),"cross_axis",fn)});
}
result.point_direction_persistence={temporal:Object.entries(A).map(([taxon,w])=>({taxon,n:w.length,above:w.filter(x=>x>1).length,below:w.filter(x=>x<1).length})),spatial:Object.entries(B).map(([taxon,w])=>({taxon,n:w.filter(x=>x!==null).length,above:w.filter(x=>x!==null&&x>1).length,below:w.filter(x=>x!==null&&x<1).length}))};
console.log(JSON.stringify(result,null,2));
