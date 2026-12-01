// Published-coefficient scenario only; run with node.
function analyze(){
 const a=.606,b=-1.045,c=-3.282,d=-2.625,L=Math.log(10);
 const logistic=z=>z>=0?1/(1+Math.exp(-z)):Math.exp(z)/(1+Math.exp(z));
 function value(x,delta=0,pars=[a,b,c,d],conditional=true){
  const [i,j,k,l]=pars,r=logistic(i+j*Math.log10(x)),q=logistic(k+l*Math.log10(x)),p=conditional?r*q:q;
  return {x,r,q,p,count:x*p,seedTime:x*p*x**delta,elasticity:1+delta+((conditional?j*(1-r):0)+l*(1-q))/L};
 }
 function peak(delta=0,pars=[a,b,c,d],conditional=true){
  if(!(pars[1]<0&&pars[3]<0))throw Error("negative slope assumption");
  const low=1+delta,high=low+((conditional?pars[1]:0)+pars[3])/L;
  if(low<=0)return {shape:"decreasing",low,high};
  if(high>=0)return {shape:"increasing",low,high};
  let lo=-12,hi=12;
  for(let k=0;k<100;k++){let mid=(lo+hi)/2;if(value(10**mid,delta,pars,conditional).elasticity>0)lo=mid;else hi=mid}
  return {shape:"interior_peak",low,high,peak:value(10**((lo+hi)/2),delta,pars,conditional)};
 }
 let err=0;
 for(const delta of [-.5,0,.5,1])for(let j=0;j<=60;j++)for(const conditional of [true,false]){
  const x=10**(-3+j/15),h=1e-5,p=[a,b,c,d];
  const fd=(Math.log(value(x*Math.exp(h),delta,p,conditional).seedTime)-Math.log(value(x*Math.exp(-h),delta,p,conditional).seedTime))/(2*h);
  err=Math.max(err,Math.abs(fd-value(x,delta,p,conditional).elasticity));
 }
 if(err>1e-7)throw Error("derivative");
 const z=2.2414027276049464,ri=[b-z*1.046,b+z*1.046],qi=[d-z*.816,d+z*.816],alt=[a,-.2,c,-1];
 if(!(alt[1]>=ri[0]&&alt[1]<=ri[1]&&alt[3]>=qi[0]&&alt[3]<=qi[1]))throw Error("rectangle");
 const main=peak();
 if(Math.abs(main.peak.x-.1859883281818483)>1e-9)throw Error("independent Python mismatch");
 const contrasts=[[.05,.1],[.1,.2],[.2,1]].map(([x,y])=>({from:x,to:y,perSeedRatio:value(y).p/value(x).p,countRatio:value(y).count/value(x).count}));
 return {scope:"Re-expression of published Model B point estimates, no raw data or ecological curve fit; source uses removal then conditional caching, alternative q-only denominator shown. Conditional random intercept zero; PCSA is crop per plant divided by metabolic rodent index. Hold denominator fixed. C is normalized count, not ecosystem total. T scaling is hypothetical; observed PCSA range not independently recovered.",source:"Xiao, Zhang & Krebs 2013 https://doi.org/10.1111/1365-2745.12113 Table 1 Model B",pdf:"https://www.zoology.ubc.ca/~krebs/papers/276.pdf",prior_art:"Zhang et al. 2008 https://doi.org/10.1007/s00442-008-1114-y; mast seeding promotes evolution of scatter-hoarding (2021) https://pmc.ncbi.nlm.nih.gov/articles/PMC8520775/",coefs:{removal:{intercept:a,interceptSE:.654,slope:b,slopeSE:1.046},conditionalCache:{intercept:c,interceptSE:.519,slope:d,slopeSE:.816}},main,alternativeDenominator:peak(0,[a,b,c,d],false),contrasts,duration:{assumption:"T proportional to x^delta; not observed. Original PCSA association with recovery time p=.379, not evidence that delta is zero.",deltaOpenIntervalForHump:[-1,-1-(b+d)/L],qOnlyDeltaOpenIntervalForHump:[-1,-1-d/L],scenarios:[-1,-.5,0,.25,.5,.75,1].map(delta=>({delta,...peak(delta)}))},uncertainty:{approximateJointTwoSlopeWaldRectangle:{z,removal:ri,caching:qi},example:{pars:alt,...peak(0,alt)},meaning:"Hump not guaranteed throughout the approximate joint rectangle. No parameter covariance, no peak CI or probability. Not a rejection of monotonicity."},checks:{maxFiniteDifferenceError:err,independentLocalPythonPeak:.1859883281818483},blockers:"Cao 2018 source remains unavailable (three HTTP 401s from prior gate 46673581373); no new Cao attachment mounted. Web PDF screenshots of Xiao pp4–6 failed; table text used and matched printed z statistics. No extrapolated peak claimed as observed. No formal meta-analysis. No merge/submission."};
}
console.log(JSON.stringify(analyze(),null,2));
