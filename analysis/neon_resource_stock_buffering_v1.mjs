// Published aggregate evidence only; no independent significance test, no pooling.
// Wagle & Feldhamer (1997), Table 2 p.177, original printed percentages:
// https://opensiuc.lib.siu.edu/zool_pubs/49/
// Full table transcribed from author-posted ResearchGate copy, not raw fecal or transect rows.
// Takahata et al. (2023) Tables 1,3,4 and text, DOI 10.1093/jmammal/gyad089.
// Post et al. (1998) abstract, publisher abstract, verified URL below.
// Cache stock is a separate study; never link to Illinois individual's diet.
const assert=(x,m)=>{if(!x)throw Error(m)};
const w=[
 {phase:"winter",resourceMast:74,resourceHerb:26,dietMast:67,dietHerb:30,unknown:3},
 {phase:"spring",resourceMast:0,resourceHerb:100,dietMast:61,dietHerb:27,unknown:12},
 {phase:"summer",resourceMast:14,resourceHerb:86,dietMast:64,dietHerb:11,unknown:25},
 {phase:"fall",resourceMast:74,resourceHerb:26,dietMast:65,dietHerb:24,unknown:11}
];
for(const x of w){assert(x.resourceMast+x.resourceHerb===100,"resource sum");assert(x.dietMast+x.dietHerb+x.unknown===100,"diet sum");x.dietMastBounds=[x.dietMast,x.dietMast+x.unknown];x.dietMinusResourceBounds=x.dietMastBounds.map(y=>y-x.resourceMast);}
const range=a=>Math.max(...a)-Math.min(...a);
const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
const resourceRange=range(w.map(x=>x.resourceMast)),observedRange=range(w.map(x=>x.dietMast));
const minRange=Math.max(0,Math.max(...w.map(x=>x.dietMastBounds[0]))-Math.min(...w.map(x=>x.dietMastBounds[1])));
const maxRange=Math.max(...w.flatMap((x,i)=>w.filter((y,j)=>j!==i).map(y=>x.dietMastBounds[1]-y.dietMastBounds[0])));
const maxRoundRange=maxRange+1; // each printed percentage can differ by up to 0.5pp; upper endpoint can be 100-dietHerb
const minRoundResourceRange=resourceRange-1;
const held=w.map((r,i)=>{const pred=mean(w.filter((_,j)=>i!==j).map(x=>x.dietMast));return {phase:r.phase,actual:r.dietMast,pred_constant_other_phases:pred,pred_resource_share:r.resourceMast,constant_abs_error:Math.abs(pred-r.dietMast),resource_abs_error:Math.abs(r.resourceMast-r.dietMast)}});
const wagle={source:"https://opensiuc.lib.siu.edu/zool_pubs/49/",data:w,availability_amplitude_pp:resourceRange,observed_diet_amplitude_pp:observedRange,arbitrary_unknown_diet_amplitude_bounds_pp:[minRange,maxRange],observed_amplitude_attenuation:1-observedRange/resourceRange,minimum_attenuation_arbitrary_unknown:1-maxRange/resourceRange,minimum_attenuation_with_rounding:1-maxRoundRange/minRoundResourceRange,held_phase_comparison:{mean_constant_abs_error:mean(held.map(x=>x.constant_abs_error)),mean_resource_abs_error:mean(held.map(x=>x.resource_abs_error)),folds:held},limitations:"Habitat availability and fecal proportions have different measurement bases; resource share zero means undetected, not proven absence. The equal-share availability prediction is a deliberately simple reference, not fitted optimal foraging. No cache flux measured. Bounds reflect unknown diet material and approximate rounding, not sampling intervals."};
// Hokkaido stable-isotope model means (TDF1), all categories on a common support;
// urban-only novel foods are 0 in rural model by source design, not imputed observations.
const rural={spring:[41,35,8,16,0],fall:[62,22,8,8,0]};
const urban={spring:[57,29,3,7,4],fall:[60,26,3,6,5]};
for(const x of [rural,urban])for(const y of [x.spring,x.fall])assert(y.reduce((a,b)=>a+b,0)===100,"SIAR means sum");
const tv=(a,b)=>a.reduce((s,x,i)=>s+Math.abs(x-b[i]),0)/2;
const sr=rural.fall[0]-rural.spring[0],su=urban.fall[0]-urban.spring[0];
const ruralTV=tv(rural.spring,rural.fall),urbanTV=tv(urban.spring,urban.fall);
const hokkaido={source:"https://doi.org/10.1093/jmammal/gyad089",categories:["seed","plant","fungi","animal matter","naturally unavailable"],rural,urban,seed_spring_fall_changes_pp:{rural:sr,urban:su,urban_minus_rural:su-sr},seed_amplitude_attenuation:1-Math.abs(su)/Math.abs(sr),composition_TV_pp:{rural:ruralTV,urban:urbanTV},composition_TV_attenuation:1-urbanTV/ruralTV,observed_supplemental_major_seed_events:59,observed_major_seed_events:100,urban_all_food_events:159,urban_supplemental_events:87,source_discrepancy:"Table 4 rural Plant spring 35 and fall 22 imply 13 pp (matches text), printed Seasonal difference column says 7. Use component means without changing source. Urban fungal interval printed fall 0-1 with mean 3; do not calculate uncertainty from those intervals.",limitations:"Posterior means only, not posterior draws. Two areas and two seasons observational comparison; supplemental feeding not randomized, no separate attribution to feeding vs habitat. Direct events not independent individuals; counts pooled across seasons. No statistical interval for derived contrasts."};
const caches={source:"https://academic.oup.com/jmammal/article-abstract/79/3/898/859264",winter_mean_kcal:6808.6,spring_mean_kcal:2556.8,winter_se:637.08,spring_se:319.12,n_dens:12,stock_decline_fraction:1-2556.8/6808.6,limitations:"Original abstract reports a significant seasonal difference; do not derive paired uncertainty without covariance, nor interpret stock depletion as measured consumption. Not the same population as Wagle."};
const result={scope:"Exploratory separate evidence panels for food stock buffering, not a meta-analysis or organ-specific phenology fit. No DNA-based tissue assignment.",wagle,hokkaido,caches};
console.log(JSON.stringify(result,null,2));
