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

# Demand reduction is annual NET energy conservation opportunity, not an
# observed torpor duration, physiological rate, or survival probability.
# Fresh-first and store-first always draw fresh crop before old stock.
# early: reduce demand before drawing stock; late: after stock is exhausted.
# Reduction bounded by fresh deficit; no artificial extra storage in rich years.
def step_policy(q,D,rho,cap,eta,h,policy,S=0.):
    rows=[]
    for x in q:
        old=rho*S;loss=S-old
        direct=min(D,x);need=D-direct
        if policy=="early":
            save=min(h*D,need);draw=min(need-save,old)
        else:
            draw=min(need,old);save=min(h*D,need-draw)
        unmet=max(0.,need-save-draw)
        rem=old-draw;surplus=x-direct
        add=min(eta*surplus,max(0.,cap-rem));new=rem+add;unused=surplus-add
        assert -EPS<=new<=cap+EPS
        assert abs(S+x-(direct+draw+loss+unused+new))<1e-8
        assert abs(D-(direct+draw+save+unmet))<1e-8
        rows.append((unmet,save,draw,loss,new,add,unused))
        S=new
    return S,rows
def pol(q,D,rho,cap,eta,h,policy,cyclic):
    S=0.
    if cyclic:
        for it in range(2000):
            end,_=step_policy(q,D,rho,cap,eta,h,policy,S)
            if abs(end-S)<1e-11:
                S=end;break
            S=end
        else:raise AssertionError("cycle")
    end,r=step_policy(q,D,rho,cap,eta,h,policy,S)
    if cyclic:assert abs(end-S)<1e-8
    bad=[x[0]>EPS for x in r];run=longest=0
    for b in (bad+bad if cyclic else bad):
        run=run+1 if b else 0;longest=max(longest,run)
    n=len(q)
    return {"unmet":sum(x[0] for x in r)/(n*D),"save":sum(x[1] for x in r)/(n*D),"draw":sum(x[2] for x in r)/(n*D),
            "loss":sum(x[3] for x in r)/(n*D),"freq":sum(bad)/n,"severe_freq":sum(x[0]>=.25*D-EPS for x in r)/n,
            "max_run":min(n,longest),"worst":max(x[0] for x in r)/D,"save_freq":sum(x[1]>EPS for x in r)/n,
            "stock":st.mean(x[4] for x in r)/D}
def early_cap(q,D,target):
    # Same realized saving as late policy, derived from fresh deficits alone.
    # Bisection matches only total saving (not outcomes). Retrospective matched
    # budget benchmark, not a prospective behavioral decision rule.
    need=[max(0.,D-x)/D for x in q]
    lo,hi=0.,1.
    assert 0<=target+EPS and target<=st.mean(need)+EPS
    for it in range(45):
        m=(lo+hi)/2
        if st.mean(min(m,v) for v in need)<target:lo=m
        else:hi=m
    h=(lo+hi)/2
    assert abs(st.mean(min(h,v) for v in need)-target)<1e-10
    return h
def compare(q,D,rho,c,eta,h,cyclic):
    cap=c*D
    a=pol(q,D,rho,0.,eta,0.,"late",cyclic)
    b=pol(q,D,rho,cap,eta,0.,"late",cyclic)
    t=pol(q,D,rho,0.,eta,h,"late",cyclic)
    l=pol(q,D,rho,cap,eta,h,"late",cyclic)
    e=pol(q,D,rho,cap,eta,h,"early",cyclic)
    mcap=early_cap(q,D,l["save"]);m=pol(q,D,rho,cap,eta,mcap,"early",cyclic)
    assert abs(a["unmet"]-cyc_run(q,D,rho,0.,eta,cyclic)["unmet"])<1e-10
    assert abs(b["unmet"]-cyc_run(q,D,rho,cap,eta,cyclic)["unmet"])<1e-10
    assert abs(l["draw"]-b["draw"])<1e-10
    assert abs(m["save"]-l["save"])<1e-10
    assert abs((m["unmet"]-l["unmet"])-(l["draw"]-m["draw"]))<1e-10
    assert l["unmet"]<=min(b["unmet"],t["unmet"])+EPS
    # With no effect of saving on storage inflow, late's total withdrawal
    # is maximal at the given supply, retention and capacity. Check rather
    # than label this mechanically expected result empirical synergy.
    assert m["unmet"]>=l["unmet"]-EPS
    # Late overlap: combined absolute gain minus sum of single gains.
    # Non-positive by construction; record separately, no synergy claim.
    interaction=b["unmet"]+t["unmet"]-a["unmet"]-l["unmet"]
    assert interaction<=EPS
    ret={}
    for label,x in [("none",a),("store",b),("demand",t),("late",l),("early",e),("matched",m)]:
        for k,v in x.items():ret[label+"_"+k]=v
    ret.update(matched_cap=mcap,late_interaction=interaction,
               avoided_saving=t["save"]-l["save"],
               matched_minus_late_unmet=m["unmet"]-l["unmet"],
               matched_minus_late_severe=m["severe_freq"]-l["severe_freq"],
               matched_minus_late_run=m["max_run"]-l["max_run"],
               matched_minus_late_worst=m["worst"]-l["worst"],
               matched_minus_late_freq=m["freq"]-l["freq"],
               early_extra_save=e["save"]-l["save"])
    return ret
# Validate distinct scenarios before inspecting empirical outcomes.
toy=compare([2.,0.,0.,2.],.75,.5,.5,1.,.25,True)
assert toy["late_unmet"]<toy["store_unmet"]
# Primary uses the earlier model parameters. Secondary grid chosen in advance;
# 3 demand levels, 3 retention levels, 3 capacities, 3 net saving caps.
# Extra robustness for collection efficiency, resource weights, empty start.
configs=[(.75,.5,.5,1.,.25,.5,True)]
configs += [(D,r,c,1.,h,.5,True) for D in (.5,.75,1.) for r in (.25,.5,.75) for c in (.25,.5,1.) for h in (.1,.25,.5) if (D,r,c,h)!=(.75,.5,.5,.25)]
configs += [(.75,.5,.5,.5,.25,.5,True),(.75,.5,.5,1.,.25,.25,True),(.75,.5,.5,1.,.25,.75,True),(.75,.5,.5,1.,.25,.5,False)]
base=[(r,norm(r["values_a"]),norm(r["values_b"])) for r in pairs]
# pair -> site -> Study_ID, equal group weights (not independent replicates).
def agg(rs,keys):
    sites=C.defaultdict(list);studies=C.defaultdict(list)
    for r in rs:sites[r["site_key"]].append(r)
    for k,v in sites.items():studies[v[0]["study"]].append({x:st.mean(r[x] for r in v) for x in keys})
    ss={k:{x:st.mean(r[x] for r in v) for x in keys} for k,v in studies.items()}
    return {"pair":{x:st.mean(r[x] for r in rs) for x in keys},"site":{x:st.mean(st.mean(r[x] for r in v) for v in sites.values()) for x in keys},"study":{x:st.mean(r[x] for r in ss.values()) for x in keys},"by_study":ss}
# Evaluate observed phase for all grid scenarios; all circular shifts only
# primary and four named one-at-a-time sensitivities to bound runtime.
summary=[]
for idx,(D,rho,c,eta,h,w,cyclic) in enumerate(configs):
    rr=[];shift_enabled=(idx==0 or idx>=len(configs)-4)
    for r,x,y in base:
        obs=compare(make(x,y,w),D,rho,c,eta,h,cyclic)
        z={"site_key":r["site_key"],"study":r["study"],"country":r["country"],"a":r["a"],"b":r["b"],"n":r["n"],**{"observed_"+k:v for k,v in obs.items()}}
        if shift_enabled:
            vals=[obs]+[compare(make(x,shift(y,k),w),D,rho,c,eta,h,cyclic) for k in range(1,len(x))]
            z.update({"shift_"+k:st.mean(s[k] for s in vals) for k in obs})
        rr.append(z)
    keys=[k for k in rr[0] if k.startswith(("observed_","shift_"))]
    v=agg(rr,keys)
    sm=v["study"]
    if idx==0:
        assert abs(sm["observed_none_unmet"]-.29084150210530707)<1e-12
        assert abs(sm["observed_store_unmet"]-.23197206001892265)<1e-12
        assert abs(sm["shift_store_unmet"]-.18269395289670828)<1e-12
        with (out/"primary_pairs.csv").open("w",newline="",encoding="utf8") as f:
            z=csv.DictWriter(f,fieldnames=list(rr[0]));z.writeheader();z.writerows(rr)
    summary.append({"D":D,"rho":rho,"capacity_demand_years":c,"eta":eta,"annual_net_saving_cap":h,"a_mean_share":w,"cyclic":cyclic,"shift_enabled":shift_enabled,
                    "result":v if idx==0 else {"study":sm}})
p0=summary[0]["result"]["study"]
def count(key,positive=True):return sum(r["result"]["study"]["observed_"+key]>EPS if positive else r["result"]["study"]["observed_"+key]<-EPS for r in summary)
stats={"n_configs":len(summary),"n_shift_configs":sum(r["shift_enabled"] for r in summary),
       "matched_early_higher_unmet":count("matched_minus_late_unmet"),"matched_early_lower_severe_freq":count("matched_minus_late_severe",False),
       "matched_early_shorter_run":count("matched_minus_late_run",False),"matched_early_lower_worst":count("matched_minus_late_worst",False),
       "matched_early_lower_shortage_freq":count("matched_minus_late_freq",False),
       "late_saves_less_than_demand_only":count("avoided_saving"),"late_interaction_negative":count("late_interaction",False),
       "observed_late_unmet_larger_than_shift":sum(r["result"]["study"]["observed_late_unmet"]>r["result"]["study"]["shift_late_unmet"]+EPS for r in summary if r["shift_enabled"])}
report={"scope":"Data-forced annual supply-demand accounting. Demand saving cap hypothetical and net of any physiological costs, not measured torpor or annual energy reduction. No survival/reproduction, no animal data. Fixed per-year D, no population feedback. Late is store-first, early saves before stored-food draw; matched early cap retrospective only, matched total saving not measured activity or equivalent cost. Storage and demand reductions cannot create energy. No fitted parameters or inferential p-values. Roster identical to previous 83 pairs, source-equal means of normalized crop indexes; shifts reference includes observed phase.",
        "primary":summary[0],"summary":stats,"sensitivity":summary[1:],"roster":{"n_pairs":83,"sites":26,"studies":8},"checks":["source SHA and exact roster","prior baseline aggregate reproduction","mass and demand balance per step","matched realized saving equality per sequence","late draw equals storage-only","matched total unmet identity","late interaction nonpositive by construction"]}
(out/"receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=True))
# Keep output manageable; full receipt in artifact, summary + study-level metrics in stdout.
print("RECEIPT "+json.dumps({"scope":report["scope"],"roster":report["roster"],"primary":summary[0],"summary":stats,"sensitivity":[{"D":r["D"],"rho":r["rho"],"capacity_demand_years":r["capacity_demand_years"],"eta":r["eta"],"annual_net_saving_cap":r["annual_net_saving_cap"],"a_mean_share":r["a_mean_share"],"cyclic":r["cyclic"],"shift_enabled":r["shift_enabled"],"study":{k:v for k,v in r["result"]["study"].items() if k.endswith(("unmet","save","severe_freq","max_run","worst","interaction")) or "matched_minus" in k}} for r in summary[1:]],"checks":report["checks"]},ensure_ascii=True))
