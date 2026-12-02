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
def run(q,D,rho,cap,eta,S=0.0,trace=False):
    rows=[]
    for i,x in enumerate(q):
        old=rho*S; loss=S-old
        direct=min(D,x); draw=min(D-direct,old); unmet=max(0.0,D-direct-draw)
        residual=old-draw; surplus=max(0.,x-direct)
        add=min(eta*surplus,max(0.,cap-residual)); new=residual+add
        unused=surplus-add
        assert -EPS<=new<=cap+EPS and abs(S+x-(direct+draw+loss+unused+new))<1e-8
        rows.append((unmet,draw,add,loss,new))
        S=new
    return S,rows
def cyc_run(q,D,rho,cap,eta,cyclic=True):
    S=0.
    if cyclic:
        # Fixed-point orbit from empty store, unique for rho<1.
        # rho=1 used only for the theoretical perfect-storage validation.
        for k in range(2000):
            end,_=run(q,D,rho,cap,eta,S)
            if abs(end-S)<1e-11:
                S=end;break
            S=end
        else:raise AssertionError("periodic state failed")
    end,r=run(q,D,rho,cap,eta,S)
    if cyclic:assert abs(end-S)<1e-8
    bad=[x[0]>EPS for x in r]
    longest=cur=0
    for b in (bad+bad if cyclic else bad):
        cur=cur+1 if b else 0;longest=max(longest,cur)
    longest=min(longest,len(q))
    return {"unmet":sum(x[0] for x in r)/(D*len(q)),"shortage_years":sum(bad)/len(q),"max_run":longest,
            "draw":sum(x[1] for x in r)/(D*len(q)),"added":sum(x[2] for x in r)/(D*len(q)),
            "lost_stock":sum(x[3] for x in r)/(D*len(q)),"mean_stock":st.mean(x[4] for x in r)/D}
def perfect_cap(q,D):
    # In demand-years. Max accumulated deficit over all cyclic windows.
    assert st.mean(q)>=D-EPS
    z=[D-x for x in q]
    cap=max(0.,max(sum((z+z)[i:i+k]) for i in range(len(q)) for k in range(1,len(q)+1)))
    assert cyc_run(q,D,1.,cap,1.)["unmet"]<1e-8
    if cap>1e-6:assert cyc_run(q,D,1.,cap-1e-6,1.)["unmet"]>0
    return cap/D
def norm(x):
    m=st.mean(x);assert m>0
    return [v/m for v in x]
def make(a,b,w):return [w*x+(1-w)*y for x,y in zip(a,b)]
# Sanity: perfect complementary pulses vs synchronized pulses, equal mean.
assert cyc_run([1.,1.],.75,.5,.375,1.)["unmet"]==0
assert abs(perfect_cap([2.,0.],.75)-1)<1e-10
assert cyc_run([2.,0.],.75,.5,.375,1.)["unmet"]<cyc_run([2.,0.],.75,.5,0.,1.)["unmet"]
# All choices are scenario parameters fixed without outcomes; annual retention
# and capacity uncalibrated. eta=1 optimistic; alternative eta=.5.
configs=[(.75,.5,.5,1.,.5,True)]
configs += [(D,rho,c,1.,.5,True) for D in (.5,.75,1.) for rho in (.25,.5,.75) for c in (.25,.5,1.,2.) if (D,rho,c)!=(.75,.5,.5)]
configs += [(.75,.5,.5,.5,.5,True),(.75,.5,.5,1.,.25,True),(.75,.5,.5,1.,.75,True),(.75,.5,.5,1.,.5,False)]
# equal-study: pair -> source site -> source
def agg(rs,keys):
    sites=C.defaultdict(list);studies=C.defaultdict(list)
    for r in rs:sites[r["site_key"]].append(r)
    for k,v in sites.items():studies[v[0]["study"]].append({x:st.mean(r[x] for r in v) for x in keys})
    bystudy={k:{x:st.mean(r[x] for r in v) for x in keys} for k,v in studies.items()}
    return {"pair":{x:st.mean(r[x] for r in rs) for x in keys},
            "site":{x:st.mean(st.mean(r[x] for r in v) for v in sites.values()) for x in keys},
            "study":{x:st.mean(r[x] for r in bystudy.values()) for x in keys},"by_study":bystudy}
base=[(r,norm(r["values_a"]),norm(r["values_b"])) for r in pairs]
summary=[]
for D,rho,c,eta,w,cyclic in configs:
    rr=[]
    for r,x,y in base:
        scenarios=[]
        for k in range(len(x)):
            q=make(x,shift(y,k),w);assert abs(st.mean(q)-1)<1e-10
            no=cyc_run(q,D,rho,0.,eta,cyclic)
            yes=cyc_run(q,D,rho,c*D,eta,cyclic)
            assert yes["unmet"]<=no["unmet"]+EPS and yes["shortage_years"]<=no["shortage_years"]+EPS
            assert abs(no["unmet"]-yes["unmet"]-yes["draw"])<1e-10
            scenarios.append({"no_unmet":no["unmet"],"store_unmet":yes["unmet"],"gain":no["unmet"]-yes["unmet"],
                              "no_freq":no["shortage_years"],"store_freq":yes["shortage_years"],
                              "freq_gain":no["shortage_years"]-yes["shortage_years"],
                              "no_run":no["max_run"],"store_run":yes["max_run"],"stock":yes["mean_stock"]})
        z={"site_key":r["site_key"],"study":r["study"],"country":r["country"],"a":r["a"],"b":r["b"],"n":r["n"],"start":r["start"],"end":r["end"]}
        for key in scenarios[0]:
            z["observed_"+key]=scenarios[0][key];z["shift_"+key]=st.mean(s[key] for s in scenarios)
            z["diff_"+key]=z["observed_"+key]-z["shift_"+key]
        # Equal-mean single-species portfolio reference; not adding extra total resources.
        for label,cap in [("no",0.),("store",c*D)]:
            z["single_"+label+"_unmet"]=(cyc_run(x,D,rho,cap,eta,cyclic)["unmet"]+cyc_run(y,D,rho,cap,eta,cyclic)["unmet"])/2
        rr.append(z)
    keys=[k for k in rr[0] if k.startswith(("observed_","shift_","diff_","single_"))]
    res=agg(rr,keys)
    sm=res["study"]
    # Fraction of baseline shortage buffered, ratio of source-equal mean quantities,
    # not mean of ratios. Absolute gain and relative gain kept separate.
    res["study_buffer_fraction"]={t:sm[t+"_gain"]/sm[t+"_no_unmet"] if sm[t+"_no_unmet"]>EPS else None for t in ("observed","shift")}
    res["study_counts_observed_worse_without_storage"]=sum(v["diff_no_unmet"]>EPS for v in res["by_study"].values())
    res["study_counts_larger_absolute_storage_gain"]=sum(v["diff_gain"]>EPS for v in res["by_study"].values())
    res["study_counts_observed_worse_with_storage"]=sum(v["diff_store_unmet"]>EPS for v in res["by_study"].values())
    summary.append({"D":D,"rho":rho,"capacity_demand_years":c,"eta":eta,"a_mean_share":w,"cyclic":cyclic,"result":res})
    if len(summary)==1:
        with (out/"primary_pairs.csv").open("w",newline="",encoding="utf8") as f:
            z=csv.DictWriter(f,fieldnames=list(rr[0]));z.writeheader();z.writerows(rr)
# Ideal no-loss capacity requirement. Not fitted cache lifetimes.
ideal=[]
for D in (.5,.75,1.):
    rs=[]
    for r,x,y in base:
        caps=[perfect_cap(make(x,shift(y,k),.5),D) for k in range(len(x))]
        rs.append({"site_key":r["site_key"],"study":r["study"],"obs_cap":caps[0],"shift_cap":st.mean(caps),"diff_cap":caps[0]-st.mean(caps)})
    ideal.append({"D":D,"result":agg(rs,["obs_cap","shift_cap","diff_cap"])})
# Separate observed tail opportunity from simulated shortage results.
report={"scope":"Empirically forced annual resource-index model, not empirical rodent storage, seasonal physiology, actual energy or plant survival. Fixed demand, equal normalized mean crop shares (sensitivity .25/.75), annual retention/capacity assumptions, circular shift reference includes observed phase; chronological empty-start sensitivity. No fitted parameters, randomization p-values or measured animal outcomes. Loss/unused not seed deaths. One annual period cannot resolve within-year cache residence.",
        "source_sha256":"218790c1cbc2bfad684b56a96be0228d17037c257842582f8a6a7e62f86c1ea9","roster":{"pairs":83,"sites":26,"source_groups":8,"countries":3,"matched_pair_keys_to_archived":83},
        "primary":summary[0],"sensitivity":[{"D":r["D"],"rho":r["rho"],"capacity_demand_years":r["capacity_demand_years"],"eta":r["eta"],"a_mean_share":r["a_mean_share"],"cyclic":r["cyclic"],"study":r["result"]["study"],"study_buffer_fraction":r["result"]["study_buffer_fraction"],"study_counts_observed_worse_with_storage":r["result"]["study_counts_observed_worse_with_storage"]} for r in summary],
        "ideal_perfect_storage":ideal,"checks":["exact previous pair roster and aggregate match","mass balance each year","periodic closure","withdrawal equals reduction in unmet demand","zero-loss capacity verified by simulation at and below threshold"]}
(out/"receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=True))
# Compact stdout; full sensitivity receipt in artifact. Print all study summaries.
print(json.dumps(report,ensure_ascii=True))
