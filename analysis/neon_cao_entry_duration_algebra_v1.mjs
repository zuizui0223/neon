function analyze() {
 const Z=2.241402727604947; // two 97.5% marginal Wald intervals, per-year Bonferroni >=95% approximate joint coverage
 const source=[{year:2010,riskMeanPctPerDay:2,entry:-.04,entrySE:.11,duration:-.08,durationSE:.02,larder:.87,larderSE:.15},{year:2011,riskMeanPctPerDay:.2,entry:-10.74,entrySE:1.18,duration:-1.48,durationSE:.13,larder:null,larderSE:null},{year:2013,riskMeanPctPerDay:1,entry:-2.79,entrySE:.29,duration:-.37,durationSE:.08,larder:-3.49,larderSE:.83}];
 const range=(a)=>[Math.min(...a),Math.max(...a)];
 const interval=(b,s)=>[b-Z*s,b+Z*s];
 function slopeBounds(a,b,base) {
   return range(a.flatMap(e=>b.flatMap(t=>[0,1].map(c=>c*e+Math.log(base)*t))));
 }
 const results=source.map(r=>{
 const entry=interval(r.entry,r.entrySE), duration=interval(r.duration,r.durationSE);
 const sensitivity=[Math.E,10].map(base=>({logBase:base,pointSlopeBounds:slopeBounds([r.entry],[r.duration],base),approxJointSlopeBounds:slopeBounds(entry,duration,base)}));
 return {...r,entryInterval:entry,durationInterval:duration,
 pointNegativeAllProbabilities:sensitivity.every(x=>x.pointSlopeBounds[1]<0),
 approxJointNegativeAllProbabilities:sensitivity.every(x=>x.approxJointSlopeBounds[1]<0),
 sensitivity};
 });
 // Independent derivative check by finite difference of log(logistic(a+b*x)) + log(base)*c*x.
 let err=0;
 for(const r of source)for(const p of [.01,.1,.5,.9,.99])for(const base of [Math.E,10]){
 const a=Math.log(p/(1-p)),h=1e-6;
 const f=x=>-Math.log1p(Math.exp(-(a+r.entry*x)))+Math.log(base)*r.duration*x;
 const d=(f(h)-f(-h))/(2*h), expected=(1-p)*r.entry+Math.log(base)*r.duration;
 err=Math.max(err,Math.abs(d-expected));
 }
 if(err>1e-6)throw Error("derivative check");
 return {scope:"Exploratory algebra of published conditional model coefficients, NOT a refit or estimate of arithmetic mean cache-days. Do not pool slopes across years; original risk coding and duration log base not independently resolved. No covariance assumed.",sourceDOI:"10.1093/beheco/ary040",sourceTable:"Table 2; coefficients and standard errors transcribed from accessible institutional PDF text, screenshot failed",sourceDataDOI:"10.5061/dryad.4vh37hn",sourceGate:{run:46673581373,version:"12445",metadataSHA256:"1e1a934d341861f9af9f7b2625356b4464f8e678d8ff08fad629a44cd981cbd2",inventorySHA256:"2a97f600c2f3198196904ef71f5a14e19c2202ad4b526c7fc715a16acabdced8",files:[["fate_pilferage.xlsx",17594],["pilferage among years.xlsx",16485],["storagetime_year.xlsx",34486]],status:"all 3 HTTP 401, no raw data acquired; no retry"},formula:"I*=P(S)*b^E[log_b(T)|S]; d ln I*/dx=(1-P(S))*beta_entry + ln(b)*beta_duration, conditional on fixed station effects. Geometric-duration proxy, not expected stock or mean duration.",uncertainty:"Per-year approximate Bonferroni joint rectangle from printed marginal Wald SEs, two coefficients, not across-year familywise intervals; assumes asymptotic normality, source SE validity, log bases e or 10. Not a full joint CI. No individual seed bootstrap. Printed coefficients rounded.",results,excludedYear:{year:2012,offeredPerAnnualProtocol:1400,observedRemovedBy28d:0,observedEatenBy28d:3,eatenPct:100*3/1400,observedScatterEntryPct:0,conditionalDuration:null,observedCacheIndex:0,note:"Only documented experimental seed transfers by day 28; no inference about natural seed caches, transient unobserved handling, true population probabilities or zero duration. Article attributes year exclusion to mast seeding; resource amounts not measured in this calculation."},annualOrdering:{reportedScatterProbability:"2013 > 2010 and 2011",reportedDuration:"2011 > 2013 > 2010",partialIdentification:"2010 has both lower scatter probability and shorter reported duration than 2013; their product of reported summaries is lower. 2011 versus 2013 not determined from orders alone; product of aggregates not necessarily average cache-days."},derivativeCheckMaxAbsoluteError:err};
}
console.log(JSON.stringify(analyze(),null,2));
