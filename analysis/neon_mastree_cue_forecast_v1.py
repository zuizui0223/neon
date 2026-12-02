"""Explore conditional alternative-crop opportunity in MASTREE+ V2.
Not actual consumer food availability. Restrict exact source/site and named nut/
conifer genera; no cross-study merging, no climate causal claim.
Primary: continuous seed counts, coordinate flag A, stand/patch; sensitivity
all seed/fruit/cone quantitative or ordinal and overlap >=10,20 years.
Choose one series/measurement per species in each site using length and
literal key, not outcome. Align longest consecutive common years.
Circular shift null preserves each marginal distribution and sequence up to wrap.
"""
import csv, collections as C, pathlib, math, statistics as st, hashlib, json, re, random, itertools
root=pathlib.Path("input");out=pathlib.Path("build");out.mkdir(exist_ok=True)
p=root/"MASTREEplus_2024-06-26_V2.csv"
assert hashlib.sha256(p.read_bytes()).hexdigest()=="218790c1cbc2bfad684b56a96be0228d17037c257842582f8a6a7e62f86c1ea9"
rows=list(csv.DictReader(p.open(encoding="latin1",newline="")));assert len(rows)==81452
genera=set("Fagus Quercus Castanea Castanopsis Lithocarpus Corylus Juglans Carya Pinus Picea Abies Larix Pseudotsuga".split())
# Mono_Poly not used: named species required, no genus-only or hybrid.
def named(x):
    return bool(re.fullmatch(r"[A-Z][a-z]+ [a-z]+",x)) and x.split()[0] in genera and not x.endswith(" spp")
def coord(x):
    try: a,b=float(x["Latitude"]),float(x["Longitude"])
    except ValueError:return None
    return (a,b) if math.isfinite(a) and math.isfinite(b) and -90<=a<=90 and -180<=b<=180 else None
def longest_contiguous(ys):
    best=[]; run=[]
    for y in sorted(set(ys)):
        if run and y!=run[-1]+1:run=[]
        run.append(y)
        if len(run)>len(best):best=run[:]
    return best
def rank_weights(vals,frac):
    # At most frac*n years at either tail. Fractional allocation at tied cutoff,
    # all tied years equal. No deterministic breaking of ecological ties.
    n=len(vals);k=frac*n
    low=[max(0,min(1,(k-sum(v<z for v in vals))/sum(v==z for v in vals))) for z in vals]
    high=[max(0,min(1,(k-sum(v>z for v in vals))/sum(v==z for v in vals))) for z in vals]
    assert abs(sum(low)-k)<1e-8 and abs(sum(high)-k)<1e-8
    return low,high
def cond(a,b):return sum(x*y for x,y in zip(a,b))/sum(a)
def shift(a,k):return a[k:]+a[:k]
def metric(a,b,frac):
    al,ah=rank_weights(a,frac);bl,bh=rank_weights(b,frac)
    n=len(a)
    # Symmetric across focal direction; also report directed outcomes.
    c=(cond(al,bh)+cond(bl,ah))/2
    d=(cond(al,bl)+cond(bl,al))/2
    h=(cond(ah,bh)+cond(bh,ah))/2
    nullc=[(cond(al,shift(bh,k))+cond(shift(bl,k),ah))/2 for k in range(n)]
    nulld=[(cond(al,shift(bl,k))+cond(shift(bl,k),al))/2 for k in range(n)]
    assert abs(st.mean(nullc)-frac)<1e-10 and abs(st.mean(nulld)-frac)<1e-10
    return {"compensatory":c,"joint_low":d,"joint_high":h,"excess_compensation":c-frac,"excess_joint_low":d-frac,"frac":frac,
            "compensation_focal_a":cond(al,bh),"compensation_focal_b":cond(bl,ah),"null_compensation":nullc,"null_joint_low":nulld}
def summarize(pairrows,seed=1202):
    if not pairrows:return {"n":0,"status":"INSUFFICIENT_SUPPORT"}
    # Pair-weighted, then site-weighted, then source-weighted. Avoid treating pairs as independent.
    bysite=C.defaultdict(list);bystudy=C.defaultdict(list)
    for r in pairrows:bysite[r["site_key"]].append(r)
    keys=["compensatory","joint_low","joint_high","excess_compensation","excess_joint_low"]
    sites=[]
    for k,rs in sorted(bysite.items()):
        z={x:st.mean(r[x] for r in rs) for x in keys};z["study"]=rs[0]["study"];sites.append(z);bystudy[z["study"]].append(z)
    studies=[{x:st.mean(r[x] for r in rs) for x in keys} for rs in bystudy.values()]
    result={"n_pairs":len(pairrows),"n_sites":len(sites),"n_studies":len(studies),"n_countries":len({r["country"] for r in pairrows}),
            "n_species":len({sp for r in pairrows for sp in [r["a"],r["b"]]}),
            "total_pair_years":sum(r["n"] for r in pairrows),
            "pair_mean":{x:st.mean(r[x] for r in pairrows) for x in keys},
            "site_mean":{x:st.mean(r[x] for r in sites) for x in keys},
            "study_mean":{x:st.mean(r[x] for r in studies) for x in keys},
            "studies_positive_compensation":sum(x["excess_compensation"]>1e-12 for x in studies),
            "studies_positive_joint_low":sum(x["excess_joint_low"]>1e-12 for x in studies),
            "site_excess_compensation_quantiles": [min(x["excess_compensation"] for x in sites),st.median(x["excess_compensation"] for x in sites),max(x["excess_compensation"] for x in sites)],
            "pair_overlap_year_median":st.median(r["n"] for r in pairrows),"countries":dict(C.Counter(r["country"] for r in pairrows)),
            "study_pair_counts":dict(C.Counter(r["study"] for r in pairrows))}
    if len(studies)>=3:
        rng=random.Random(seed);samples=[]
        for _ in range(4999):
            b=rng.choices(studies,k=len(studies));samples.append(st.mean(r["excess_compensation"] for r in b))
        ss=sorted(samples);result["descriptive_study_bootstrap_95"]=[ss[int(.025*len(ss))],ss[int(.975*len(ss))]]
    return result
def analyze(mode,minimum=15,frac=.25):
    series=C.defaultdict(dict);meta={};bad=set();eligible=0;nonfinite=0
    for r in rows:
        if not named(r["Species"]) or r["Coordinate_flag"]!="A" or r["Spatial_unit"] not in ("stand","patch") or coord(r) is None:continue
        if r["Study_ID"] in ("","NA") or r["Site"] in ("","NA") or r["Country"] in ("","NA"):continue
        if mode=="seed_cont" and not (r["Variable"]=="seed" and r["VarType"]=="C"):continue
        if mode=="seed_all" and r["Variable"]!="seed":continue
        if mode=="repro_all" and r["Variable"] not in ("seed","fruit","cone"):continue
        try:y=int(r["Year"]);v=float(r["Value"])
        except ValueError:nonfinite+=1;continue
        if not math.isfinite(v) or v<0:nonfinite+=1;continue
        site=(r["Study_ID"],r["Country"],r["Site"],*coord(r),r["Spatial_unit"])
        key=(site,r["Species"],r["Alpha_Number"],r["Site_number"],r["Variable_number"],r["Variable"],r["VarType"],r["Unit"],r["Collection_method"])
        eligible+=1
        if y in series[key] and series[key][y]!=v:bad.add(key)
        series[key][y]=v
    buckets=C.defaultdict(list)
    for k,v in series.items():
        if k in bad or len(v)<minimum or len(set(v.values()))<2:continue
        buckets[k[0],k[1]].append(k)
    chosen={k:sorted(ks,key=lambda x:(-len(longest_contiguous(series[x])),-len(series[x]),x[2:]))[0] for k,ks in buckets.items()}
    sites=C.defaultdict(list)
    for (site,sp),k in chosen.items():sites[site].append((sp,k))
    pairs=[]
    for site,items in sorted(sites.items()):
        for (a,ka),(b,kb) in itertools.combinations(sorted(items),2):
            ya=series[ka];yb=series[kb];ys=longest_contiguous(ya.keys()&yb.keys())
            if len(ys)<minimum:continue
            va=[ya[y] for y in ys];vb=[yb[y] for y in ys]
            if len(set(va))<2 or len(set(vb))<2:continue
            m=metric(va,vb,frac)
            # Null distributions only needed to verify expectation, do not publish redundant arrays.
            m.pop("null_compensation");m.pop("null_joint_low")
            pairs.append({"site_key":repr(site),"study":site[0],"country":site[1],"site":site[2],"a":a,"b":b,"n":len(ys),"start":ys[0],"end":ys[-1],"a_measure":ka[5:],"b_measure":kb[5:],**m,"values_a":va,"values_b":vb})
    return {"mode":mode,"min_common_years":minimum,"tail_fraction":frac,"input_eligible_rows":eligible,"invalid_rows":nonfinite,"conflicting_series_excluded":len(bad),"n_series_chosen":len(chosen),"summary":summarize(pairs),"pairs":pairs}

# V1 dynamic extension, source roster identical to archived compensation primary.
# Normalize each crop by its time mean. Equal-weight sum has mean 1, not food mass.
# One annual step: survive/recover old stock, use fresh crop then old stock,
# store a fraction of unused fresh crop up to capacity. Unstored fresh is lost
# to this hypothetical consumer, not classified as dead seeds.
# No effect on plants, no within-year phenology, no feedback on rodent population.
EPS=1e-10
a=analyze("seed_cont",15,.25);pairs=a["pairs"]
assert len(pairs)==83 and a["summary"]["n_sites"]==26 and a["summary"]["n_studies"]==8
assert abs(a["summary"]["study_mean"]["compensatory"]-0.12857355760305214)<1e-12
with (pathlib.Path("previous")/"pairs_0.csv").open(encoding="utf8",newline="") as f:prev=list(csv.DictReader(f))
def identity(r):return (r["site_key"],r["a"],r["b"],int(r["start"]),int(r["end"]),int(r["n"]))
assert len(prev)==len(pairs) and {identity(r) for r in prev}=={identity(r) for r in pairs}

# V1: strict chronology and leave entire Study_ID out. Each origin uses
# crop means observed through t, not the full time series. Fixed after
# inspecting only previous (nonforecast) results. No animal response data.
import numpy as np
from collections import defaultdict
def build_rows(pairs,minimum_history=5):
    result=[]
    for r in pairs:
        a,b=r["values_a"],r["values_b"]
        pid=repr(identity(r))
        for t in range(minimum_history-1,len(a)-1):
            ma,mb=st.mean(a[:t+1]),st.mean(b[:t+1])
            if ma<=0 or mb<=0:continue
            def q(i):return .5*(a[i]/ma+b[i]/mb)
            x=q(t);last=q(t-1);future=q(t+1)
            # All training examples have their own origin-specific scale.
            hist=[q(i) for i in range(t+1)]
            result.append({"pair":pid,"site":r["site_key"],"study":r["study"],"country":r["country"],
                           "origin":r["start"]+t,"target_year":r["start"]+t+1,
                           "current":x,"previous":last,"next":future,
                           "level":math.log1p(x),"trend":math.log1p(x)-math.log1p(last),
                           "history":hist})
    assert len({(r["pair"],r["origin"]) for r in result})==len(result)
    return result
records=build_rows(pairs)
assert len(records)>1000
# All units equally weighted in succession: source, site, pair, forecast origin.
# Within fit the training source weights cannot depend on outcome.
def weights(rs):
    by=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    for i,r in enumerate(rs):by[r["study"]][r["site"]][r["pair"]].append(i)
    w=np.zeros(len(rs))
    for sites in by.values():
        for pairs in sites.values():
            for ids in pairs.values():w[ids]=1/(len(by)*len(sites)*len(pairs)*len(ids))
    assert abs(w.sum()-1)<1e-10 and (w>0).all()
    return w
def logit(z):return 1/(1+np.exp(-np.clip(z,-40,40)))
def fit(train,test,features,threshold,lam):
    w=weights(train)
    y=np.array([r["next"]<threshold for r in train],dtype=float)
    # In a one-class training set all models share smoothed intercept.
    if y.min()==y.max():
        return np.repeat((np.dot(w,y)*len(train)+.5)/(len(train)+1),len(test)),None
    x=np.array([[r[k] for k in features] for r in train])
    z=np.array([[r[k] for k in features] for r in test])
    if len(features):
        mu=w@x;sd=np.sqrt(w@((x-mu)**2));sd=np.where(sd>1e-12,sd,1)
        x=(x-mu)/sd;z=(z-mu)/sd
    X=np.column_stack([np.ones(len(train)),x])
    Z=np.column_stack([np.ones(len(test)),z])
    # Objective: weighted mean Bernoulli deviance + lambda/2 * sum beta^2.
    penalty=np.r_[0,np.repeat(lam,len(features))]
    beta=np.zeros(X.shape[1])
    p=float(w@y);beta[0]=math.log(p/(1-p))
    def loss(b):
        q=X@b
        return float(w@(np.logaddexp(0,q)-y*q)+.5*np.dot(penalty*b,b))
    for it in range(100):
        p=logit(X@beta)
        grad=X.T@(w*(p-y))+penalty*beta
        if np.max(np.abs(grad))<1e-10:break
        H=X.T@((w*p*(1-p))[:,None]*X)+np.diag(penalty)
        delta=np.linalg.solve(H,grad)
        old=loss(beta);alpha=1.
        while loss(beta-alpha*delta)>old+1e-13:
            alpha*=.5
            if alpha<1e-8:raise AssertionError("line search")
        beta-=alpha*delta
    else:raise AssertionError("fit failed")
    p=logit(X@beta);assert np.max(np.abs(X.T@(w*(p-y))+penalty*beta))<1e-7
    return logit(Z@beta),beta.tolist()
# Primary design: strict chronological transfers, no held-study rows in train.
# A prior year outcome is available if target_year <= test origin.
# Same test rows used for all models, >=50 train rows and >=3 other studies.
groups=defaultdict(list)
for r in records:groups[(r["study"],r["origin"])].append(r)
folds=[]
for (study,year),test in sorted(groups.items()):
    train=[r for r in records if r["study"]!=study and r["target_year"]<=year]
    nstudies=len({r["study"] for r in train})
    if len(train)<50 or nstudies<3:continue
    assert max(r["target_year"] for r in train)<=year
    assert not any(r["study"]==study for r in train)
    folds.append((study,year,train,test))
assert len(folds)>0
def scores(rr,keys):
    w=weights(rr)
    # report pair, site and source weights plus each source separately
    def metric(q,w):
        s={}
        for m in keys:
            p=np.clip(np.array([r[m] for r in q]),1e-8,1-1e-8)
            y=np.array([r["y"] for r in q])
            s[m]={"brier":float(w@((p-y)**2)),"logloss":float(-w@(y*np.log(p)+(1-y)*np.log1p(-p)))}
        return s
    def weight_within(rr,level):
        g=defaultdict(list)
        for i,r in enumerate(rr):g[r[level]].append(i)
        w=np.zeros(len(rr))
        for ids in g.values():w[ids]=1/(len(g)*len(ids))
        return w
    study=metric(rr,w);bys={}
    for s in sorted({r["study"] for r in rr}):
        a=[r for r in rr if r["study"]==s];bys[s]={"n":len(a),"years":len({r["origin"] for r in a}),"scores":metric(a,weights(a))}
    return {"study_equal":study,"site_equal":metric(rr,weight_within(rr,"site")),"pair_equal":metric(rr,weight_within(rr,"pair")),"row_equal":metric(rr,np.ones(len(rr))/len(rr)),"by_study":bys}
def skill(s,key="brier"):
    return 1-s["level_trend"][key]/s["level"][key] if s["level"][key]>0 else None
configs=[(.75,.1)]+[(d,l) for d in (.5,.75,1.) for l in (.03,.1,.3) if (d,l)!=(.75,.1)]
results=[]
for threshold,lam in configs:
    pp=[];coeff=[]
    for study,year,train,test in folds:
        a,b=fit(train,test,["level"],threshold,lam)
        c,d=fit(train,test,["level","trend"],threshold,lam)
        w=weights(train);y=np.array([r["next"]<threshold for r in train]);clim=(float(w@y)*len(train)+.5)/(len(train)+1)
        coeff.append({"study":study,"origin":year,"n_train":len(train),"level_coef":b,"level_trend_coef":d})
        for r,p0,p1 in zip(test,a,c):
            # Local historical frequency, computed with origin scale and only
            # past crops; Jeffreys smoothing, no future labels.
            local=(sum(x<threshold for x in r["history"])+.5)/(len(r["history"])+1)
            pp.append({k:r[k] for k in ["pair","site","study","country","origin","target_year","current","previous","next","level","trend"]}|{"y":int(r["next"]<threshold),"local_clim":local,"pooled_clim":clim,"level_only_raw":float(p0),"level":float(p0),"level_trend":float(p1)})
    ss=scores(pp,["local_clim","pooled_clim","level","level_trend"])
    summary={"threshold":threshold,"lambda":lam,"n_rows":len(pp),"n_studies":len(ss["by_study"]),"n_sites":len({r["site"] for r in pp}),"n_pairs":len({r["pair"] for r in pp}),
             "n_origins":len({r["origin"] for r in pp}),"first_origin":min(r["origin"] for r in pp),"last_origin":max(r["origin"] for r in pp),"positive_events":sum(r["y"] for r in pp),
             "scores":ss,"skill_brier":skill(ss["study_equal"]),"skill_logloss":skill(ss["study_equal"],"logloss"),
             "study_wins_brier":sum(skill(x["scores"])>1e-12 for x in ss["by_study"].values()),"study_wins_logloss":sum(skill(x["scores"],"logloss")>1e-12 for x in ss["by_study"].values()),
             "coefficient_trend_median":st.median(x["level_trend_coef"][2] for x in coeff if x["level_trend_coef"] is not None)}
    results.append(summary)
    if len(results)==1:
        for name,rr in [("primary_predictions",pp),("primary_coefficients",coeff)]:
            with (out/(name+".csv")).open("w",newline="",encoding="utf8") as f:
                w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
# Secondary within-pair expanding fit, with same origin scaling; local models
# trained on at least five prior labeled transitions. No full-series mean.
# This tests local learning, not a second independent dataset.
by=defaultdict(list)
for r in records:by[r["pair"]].append(r)
within=[]
for pair,rr in by.items():
    rr=sorted(rr,key=lambda r:r["origin"])
    for j in range(5,len(rr)):
        test=[rr[j]];train=rr[:j]
        assert train[-1]["target_year"]<=test[0]["origin"]
        r=test[0]
        a,_=fit(train,test,["level"],.75,.1)
        b,_=fit(train,test,["level","trend"],.75,.1)
        local=(sum(x<.75 for x in r["history"])+.5)/(len(r["history"])+1)
        within.append({k:r[k] for k in ["pair","site","study","country","origin","target_year"]}|{"y":int(r["next"]<.75),"local_clim":local,"level":float(a[0]),"level_trend":float(b[0])})
wscore=scores(within,["local_clim","level","level_trend"]) if within else None
main=results[0]
# Decision gate fixed prior to seeing any scores. Need actual improvement,
# not simply negative coefficient or in-sample fit; source group sensitivity.
gate={"minimum_test_studies":5,"minimum_source_equal_brier_gain":.02,"minimum_fraction_studies_improved":2/3,
      "require_logloss_and_site_pair_brier_improvement":True,
      "primary_pass":main["n_studies"]>=5 and main["skill_brier"]>=.02 and main["study_wins_brier"]/main["n_studies"]>=2/3 and main["skill_logloss"]>0 and skill(main["scores"]["site_equal"])>0 and skill(main["scores"]["pair_equal"])>0}
report={"scope":"Exploratory one-year-ahead forecast of low relative reproductive crop, not measured resource access, physiology, learned anticipation or future animal survival. Same 83 pairs (22 plant species, 26 sites, 8 Study_IDs), US-dominant. Pair roster selected retrospectively based on complete series; prediction scaling and fits use only past data. Source group is not guaranteed independent project. Unequal sample times and shared species/site; no independent replicate p-values. Local history is crop proxy; no fixed annual actual animal demand. No adaptive behavior simulation unless forecast gate passes.",
        "source_sha256":"218790c1cbc2bfad684b56a96be0228d17037c257842582f8a6a7e62f86c1ea9",
        "n_candidate_origins":len(records),"n_source_year_folds":len(folds),"primary":main,"sensitivity":results[1:],
        "within_pair":{"n_rows":len(within),"scores":wscore,"skill_brier":skill(wscore["study_equal"]) if wscore else None,"skill_logloss":skill(wscore["study_equal"],"logloss") if wscore else None},
        "gate":gate}
(out/"receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=True));print("RECEIPT "+json.dumps(report,ensure_ascii=True))
