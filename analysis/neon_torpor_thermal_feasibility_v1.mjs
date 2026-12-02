// node standard runtime; published summaries, not raw telemetry.
function analyze(){
 const assert=(c,msg)=>{if(!c)throw Error(msg)};
 // Published Table 1. Unit: animal x temperature treatment, NOT independent individuals.
 const raw=[[5,6,0,35.7,4.6],[10,7,2,33.8,3.7],[13,13,6,33.2,3.7],[16,6,4,32.7,2.9],[19,7,7,31.8,3.6],[23,8,8,31.4,2.5],[26,6,1,34.2,3.7],[30,6,0,35.1,2.2]];
 const r=raw.map(([T,n,k,minTb,loss])=>({T,n,k,heterothermy:k/n,minTb,loss}));
 const sum=(a)=>a.reduce((s,x)=>s+x,0),mean=a=>sum(a)/a.length;
 assert(sum(r.map(x=>x.n))===59,"n");
 const pooled=(a)=>({n:sum(a.map(x=>x.n)),k:sum(a.map(x=>x.k)),fraction:sum(a.map(x=>x.k))/sum(a.map(x=>x.n)),body_loss_weighted:sum(a.map(x=>x.loss*x.n))/sum(a.map(x=>x.n))});
 const low=pooled(r.filter(x=>x.T<19)),middle=pooled(r.filter(x=>x.T>=19&&x.T<=23)),high=pooled(r.filter(x=>x.T>23));
 // Weighted least-squares shape diagnostics for trial-level proportions. PAVA.
 function iso(xs,inc){
   let blocks=[];
   for(let i=0;i<xs.length;i++){
     let x=xs[i];blocks.push({start:i,end:i,n:x.n,k:inc?x.k:x.n-x.k});
     while(blocks.length>1){
       let b=blocks.at(-1),a=blocks.at(-2);
       if(a.k/a.n<=b.k/b.n+1e-15)break;
       blocks.splice(-2,2,{start:a.start,end:b.end,n:a.n+b.n,k:a.k+b.k})
     }
   }
   let f=Array(xs.length);for(const b of blocks)for(let i=b.start;i<=b.end;i++)f[i]=inc?b.k/b.n:1-b.k/b.n;
   return {f,loss:sum(xs.map((x,i)=>x.n*(x.heterothermy-f[i])**2))/sum(xs.map(x=>x.n))}
 }
 const inc=iso(r,true),dec=iso(r,false);
 assert(r.every((x,i)=>i===0||i>5||x.heterothermy>=r[i-1].heterothermy),"left shape");
 assert(r.every((x,i)=>i<=5||x.heterothermy<=r[i-1].heterothermy),"right shape");
 // All 19 individuals sampled at some (not all) temperatures. Cannot infer matched change.
 // At 13C and 23C, overlap is bounded by inclusion-exclusion; no animal IDs.
 const overlap=[Math.max(0,13+8-19),Math.min(13,8)];
 // Descriptive scale sensitivity: reported heterothermic RMR & percentage
 // difference from normothermic RMR, ratio-derived, not raw RMR means.
 const rates=[{T:13,observedHeteroRMR:4.29,relativeReduction:.242,p:6/13},{T:23,observedHeteroRMR:2.59,relativeReduction:.176,p:1}].map(x=>{
  const N=x.observedHeteroRMR/(1-x.relativeReduction),delta=N-x.observedHeteroRMR;
  return {...x,impliedNormRMR:N,impliedDifference:delta,relativeOpportunity:x.p*x.relativeReduction,absoluteOpportunity:x.p*delta}
 });
 const relRatio=rates[0].relativeOpportunity/rates[1].relativeOpportunity,absRatio=rates[0].absoluteOpportunity/rates[1].absoluteOpportunity;
 assert(relRatio<1&&absRatio>1,"expected scale contrast");
 // Break-even duration for cold vs warm conditions, equal maintenance duration,
 // source rates and entry energy; unknown arousal contrast a handled separately.
 const bat={sourceDOI:"10.1016/j.cbpa.2006.06.039",source:"Wojciechowski et al 2007 Table 1 and Table 2, Results pp835-836",
   treatments:[{gradient:"low",food:"fed",selectedTa:15.3,assayTa:16,boutMin:411.7,transitionMin:258.9,maintMin:152.7,maintRate_mW_g:1.0},
   {gradient:"low",food:"fasted",selectedTa:17.3,assayTa:18,boutMin:812.0,transitionMin:174.6,maintMin:637.4,maintRate_mW_g:1.2},
   {gradient:"high",food:"fed",selectedTa:20.2,assayTa:21,boutMin:211.6,transitionMin:218.8,maintMin:0,maintRate_mW_g:2.1},
   {gradient:"high",food:"fasted",selectedTa:26.2,assayTa:27,boutMin:479.8,transitionMin:170.9,maintMin:308.9,maintRate_mW_g:3.3}],
   limits:"Thermal gradients were studied in different years and animals (1999 high, 2000 low); gradient-by-food contrast cannot identify temperature alone. Respirometry performed on separate four males in 2002, not feeding groups. Source Table 1 includes observations, not independent individuals. Use the source maintenance duration, 152.7 differs by 0.1 min from rounded 411.7-258.9; warm fed negative clipped to zero by authors. Product of group summaries; not measured total energy or individual energy. Unknown transition cost covariance; no pooled inference."};
 for(const x of bat.treatments){assert(Math.abs(x.maintMin-Math.max(0,x.boutMin-x.transitionMin))<.11,"source table 1 rounding");x.maintenance_J_per_g=x.maintMin*60*x.maintRate_mW_g/1000;x.maintenance_fraction=x.maintMin/x.boutMin}
 bat.contrasts=["low","high"].map(g=>{const [a,b]=bat.treatments.filter(x=>x.gradient===g);return {gradient:g,fasted_minus_fed_selectedTa:b.selectedTa-a.selectedTa,bout_ratio:b.boutMin/a.boutMin,maintenance_rate_ratio:b.maintRate_mW_g/a.maintRate_mW_g,maintenance_energy_difference_J_g:b.maintenance_J_per_g-a.maintenance_J_per_g}});
 const rateAdvantage=(3.3-1)*3.6,entryGap=119.18-70.04;
 bat.break_even={coldTa:16,warmTa:27,maintenance_rate_advantage_J_g_h:rateAdvantage,entry_cost_difference_J_g:entryGap,unknown_arousal_difference_J_g:[0,25,50,100],scenarios:[0,25,50,100].map(a=>({assumed_arousal_gap_J_g:a,hours:(entryGap+a)/rateAdvantage})),formula:"E_cold-E_warm=(entry_cold-entry_warm)+(arousal_cold-arousal_warm)-(3.3-1)*3.6*t_hours",scope:"Hypothetical equal steady-state maintenance duration at 16 vs 27C using published means. Arousal gap not measured here; 0/25/50/100 J/g chosen illustration, no estimated interval. No optimal temperature or full bout cost estimate."};
 // Independent units check with 3600 sec/h and direct power integration.
 for(const x of bat.break_even.scenarios){const d=entryGap+x.assumed_arousal_gap_J_g-(3.3-1)*x.hours*3600/1000;assert(Math.abs(d)<1e-10,"break even");}
 const matheson={sourceDOI:"10.1242/jeb.040188",scope:"9 male Myotis lucifugus, 52/54 repeated trials; factorial 7/17C and meal size. Published pooled means, no raw matched cells. Non-significant interactions not evidence of equality.",preTorporEnergy_kJ:{cold7:3.03,warm17:1.69},maintenance_J_h:{cold7:9.42,warm17:20.29},preTorporEnergyRatio:3.03/1.69,maintenanceRateRatio:9.42/20.29,reportedEffects:{feeding_on_time_to_entry_p:.001,temperature_on_time_to_entry_p:.07,temperature_on_cooling_duration_p:.002,temperature_on_TMR_p:"<.001",temperature_on_total_22h_EE_p:.64,food_on_total_EE_p:.001,only_interaction:"pre-torpor mean MR p=.015"},note:"Do not infer matched daily energy equivalence from p=.64 or attribute all compensation to maintenance rate. Pre-entry and TMR have opposite temperature directions; no phase-duration or covariance data for exact total decomposition."};
 return {scope:"Three-study published-summary quantitative bridge; no meta-analysis. Heterothermy (not verified torpor) and entry/maintenance costs kept distinct. All new calculations descriptive or explicitly hypothetical. Prior art already established nonlinear thermal limits and transition-versus-maintenance costs; novelty remains untested cross-species/field link.",chi:{sourceDOI:"10.1016/j.cbpa.2016.05.019",source:"Chi et al 2016 Table 1, Methods section 2.6.1, Results 4.1 and 4.2.2",uniqueIndividuals:19,trials:59,table:r,temperatureBands:{low,middle,high},cold_minus_middle_pp:100*(low.fraction-middle.fraction),warm_minus_middle_pp:100*(high.fraction-middle.fraction),isotonic:{increasing:inc,decreasing:dec,observedUnimodal:true,scope:"Weighted squared-error projection on observed temperature-cell proportions, not an inferential model or validated predictive comparison."},overlap_13_23_possible_n:overlap,foodRestrictionAt23C:{n:15,lowestTbFull:35.3,lowestTbFasting:31.9,bodyLossFull:0,bodyLossFasting:2.9,scope:"Separate randomized ration experiment, not food x temperature factorial."},scaleSensitivity:{rates,relative13vs23:relRatio,absolute13vs23:absRatio,requiredDurationRatio13vs23ForEqualRelativeIndex:1/relRatio,requiredDurationRatio13vs23ForEqualAbsoluteIndex:1/absRatio,scope:"Product of heterothermy trial fraction and conditional reported metabolic reduction (relative or reconstructed absolute); hypothetical equal time in heterothermy among users. Actual duration, matching, per-trial normothermic baseline, energy and covariance missing. RMR reductions are group reported summaries and ratio-derived normothermic rates are not independently measured here."},limits:"19 repeatedly exposed individuals, subset of temperatures for each. 59 trial observations; not 59 unique animals or independent binomial samples. Only four individuals met source daily torpor criteria at 19/23C; all mid-temperature trials heterothermic, not all torpid. No individual IDs, no paired effect estimate. Text reports inconsistent wording of reduction threshold and TMR near BMR; do not reconstruct strict torpor rate. Table transcription checked in text; PDF screenshot failed."},bat,matheson,gate:{fullFactorialWithCompatibleEffectVariance:0,reason:"Chi separate experiments; Wojciechowski thermal gradient confounded with year and energy measured on separate animals; Matheson paired factorial no covariance or exact contrast cells; no additional poolable interaction with previous Song snapshot endpoint."}};
}
console.log(JSON.stringify(analyze(),null,2));
