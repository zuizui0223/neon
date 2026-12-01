// Published aggregate reanalysis; node standard runtime.
function analyze(){
 const poor={N:1264,removed:1199,cache:499,eatenAfter:271,unknown:429,meanFocalCrop:362,sdFocalCrop:411},rich={N:1635,removed:1269,cache:423,eatenAfter:172,unknown:674,meanFocalCrop:445,sdFocalCrop:512};
 const assert=(x,m)=>{if(!x)throw Error(m)};
 for(const c of [poor,rich]){assert(c.removed===c.cache+c.eatenAfter+c.unknown,"Table 3");assert(c.N>=c.removed,"Table 2");}
 assert(poor.N+rich.N===2899,"N"); 
 const cache=(c,q)=>(c.cache+q*c.unknown)/c.N;
 const p=(c)=>({removed:c.removed/c.N,confirmed_cache:cache(c,0),unknown_removed:c.unknown/c.N,cache_bounds:[cache(c,0),cache(c,1)]});
 const diff=(qR,qP)=>100*(cache(rich,qR)-cache(poor,qP)),ratio=(qR,qP)=>cache(rich,qR)/cache(poor,qP);
 const G=rich.meanFocalCrop/poor.meanFocalCrop;
 const range=a=>[Math.min(...a),Math.max(...a)];
 const v=[0,1].flatMap(qr=>[0,1].map(qp=>({qr,qp,diff:diff(qr,qp),ratio:ratio(qr,qp),focal_crop_proxy_ratio:G*ratio(qr,qp)})));
 const share=[0,1].map(q=>({q,diff:diff(q,q),ratio:ratio(q,q),focal_crop_proxy_ratio:G*ratio(q,q)}));
 const a=G*cache(rich,0)-cache(poor,0),b=G*rich.unknown/rich.N-poor.unknown/poor.N;
 const crossover=-a/b;
 assert(crossover>0&&crossover<1,"crossover");
 assert(Math.abs(G*cache(rich,crossover)-cache(poor,crossover))<1e-12,"root");
 // Independent exhaustive grid (1,002,001 assignments) verifies corner extrema.
 let dmin=Infinity,dmax=-Infinity,rmin=Infinity,rmax=-Infinity,sharedmin=Infinity,sharedmax=-Infinity;
 for(let i=0;i<=1000;i++){let q=i/1000;sharedmin=Math.min(sharedmin,diff(q,q));sharedmax=Math.max(sharedmax,diff(q,q));for(let j=0;j<=1000;j++){let z=j/1000,d=diff(q,z),r=ratio(q,z);dmin=Math.min(dmin,d);dmax=Math.max(dmax,d);rmin=Math.min(rmin,r);rmax=Math.max(rmax,r)}}
 assert(Math.abs(dmin-Math.min(...v.map(x=>x.diff)))<1e-12&&Math.abs(dmax-Math.max(...v.map(x=>x.diff)))<1e-12&&Math.abs(rmin-Math.min(...v.map(x=>x.ratio)))<1e-12&&Math.abs(rmax-Math.max(...v.map(x=>x.ratio)))<1e-12,"grid");
 // Stage identities on confirmed records only.
 const R0=poor.removed/poor.N,R1=rich.removed/rich.N,Q0=poor.cache/poor.removed,Q1=rich.cache/rich.removed;
 const Rpart=100*(R1-R0)*(Q1+Q0)/2,Qpart=100*(Q1-Q0)*(R1+R0)/2;
 assert(Math.abs(Rpart+Qpart-diff(0,0))<1e-12,"decomp");
 const sec={poor:0.16,rich:0.70,medianDaysPoor:24,medianDaysRich:45};
 const secondary={...sec,retention_delta_pp:100*(sec.rich-sec.poor),retention_ratio:sec.rich/sec.poor,rounding_ratio_bounds:[(sec.rich-.005)/(sec.poor+.005),(sec.rich+.005)/(sec.poor-.005)],median_ratio:45/24,limitations:"Reported one-month depletion 84%/30%, complemented to retention. Rounded published proportions; no counts reconstructed; one poor and one rich year, secondary caches only. Do not multiply by five-year primary entry."};
 const establishment={poor:{n:419,k:1},rich:{n:197,k:6},conditional_ratio:(6/197)/(1/419),conditional_difference_pp:100*(6/197-1/419),limitation:"Conditional on monitored initially intact primary caches, variable follow-up. Not per-offered-seed probability, not newly independent result."};
 return {scope:"Exploratory published-count decomposition, not raw-data refit or confirmatory meta-analysis. Ambient seed-rich vs seed-poor years, NOT focal crop treatment.",source:{doi:"10.1890/03-4042",url:"https://research.rug.nl/files/72160029/Jansen_et_al_2004_Ecological_Monographs.pdf",pages:"Table 2 p572, Table 3 p576, secondary survival pp581-582, establishment pp582-583",source_verification:"Web PDF text inspected; screenshot requests pp572/576/577 failed (cache miss); local institutional PDF DNS failed. No visual validation. Table 2 and 3 reconciled on printed counts; no raw records acquired."},cohorts:{poor,rich},recorded:{poor:p(poor),rich:p(rich),change_cache_pp:diff(0,0),two_factor_recorded_change_pp:{removal:Rpart,conditional_recorded_cache:Qpart},entry_ratio:ratio(0,0)},missing_fate:{arbitrary_difference_pp:range(v.map(x=>x.diff)),arbitrary_entry_ratio:range(v.map(x=>x.ratio)),shared_missing_cache_fraction_difference_pp:range(share.map(x=>x.diff)),shared_entry_ratio:range(share.map(x=>x.ratio)),vertices:v,shared_endpoints:share,interpretation:"Unretrieved removed seeds may all have been cached or not, independent by phase or common fraction q. Conditional on known categories and nonremoved not cached; shared q is unverified, not missing at random or a sampling CI."},scale:{focal_crop_mean_ratio:G,confirmed_crop_proxy_ratio:G*ratio(0,0),arbitrary_crop_proxy_ratio:range(v.map(x=>x.focal_crop_proxy_ratio)),shared_crop_proxy_ratio:range(share.map(x=>x.focal_crop_proxy_ratio)),crossover_shared_q:crossover,entry_rate_decline_offset_by_duration_ratio:{confirmed:1/ratio(0,0),shared_range:range(share.map(x=>1/x.ratio)),arbitrary_range:range(v.map(x=>1/x.ratio))},interpretation:"Mean focal crop per tree times cohort cache fraction is an illustrative product of group means, not observed natural cache numbers or per-tree expectation; 20 trees, large SD, no covariance or pairing. Cannot scale by ambient crop, for which no comparable numeric measurements given. Duration threshold is an algebraic counterfactual requiring matched primary cohort, not observed stock."},secondary,establishment,pruning:{primary_unretrieved_pruned_pct:44,primary_n:54,higher_order_unretrieved_pruned_pct:95,higher_order_n:40,interpretation:"At end of rich year 2000 excavation, many retained seeds had been pruned and were nonviable. Do not infer viable stock from cache retention or assume matched survival cohorts."},checks:{counts_reconcile:true,independent_grid_n:1002001,shared_grid_bounds:[sharedmin,sharedmax]},next:"Direct paired measurement of focal crop, alternative crop, consumer abundance, cache initiation and interval-censored repeated cache states. Do not pool primary and secondary durations or fit hump with two resource levels."};
}
console.log(JSON.stringify(analyze(),null,2));
