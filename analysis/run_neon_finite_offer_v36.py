"""V36: finite offered seed sets, conditional plant-use allocation.
Separate from V31 access-difference seasonal-transfer test and V5 maple fate.
No new source search or Schneider/Dryad download. Realized total removal
is conditioned on, not predicted. No natural-diet or causal claim.
"""
from collections import Counter,defaultdict
from functools import lru_cache
import itertools,json,math,pathlib
import numpy as np
from scipy.special import gammaln,logsumexp
from scipy.optimize import minimize
from analysis.neon_vavra_actor_seasonal_split_v5 import read,calendar_map,num
from analysis.run_neon_fuka_author_transfer_v31 import check_author,make,SHA,ART,SPEC
from analysis.audit_neon_seasonal_seed_role_source_v1 import verified_file
def require(x,m):
    if not x:raise ValueError(m)
def vavra():
    c,a,t=[read(k) for k in ("camera","actor","tray")]
    mm,_=calendar_map(c);sp=("ACSA","LON","TSCA");groups=defaultdict(dict);actor=defaultdict(int);ak=set()
    require(len(t)==168 and {r["Seed"] for r in t}==set(sp),"tray plant labels")
    for r in t:
        k=(r["Site"].strip(),mm[r["Collection.date"].strip()]);s=r["Seed"];v=num(r["Seeds.removed"])
        require(v is not None and v<=18 and s not in groups[k],"invalid or duplicate tray count")
        groups[k][s]=v
    for r in a:
        k=(r["Site"].strip(),mm[r["Collection.date"].strip()],r["Seed"]);key=k+(r["Species"],);v=num(r["tot.seeds"])
        require(key not in ak and v is not None,"actor support")
        ak.add(key);actor[k]+=v
    require(len(groups)==56 and len({k[0] for k in groups})==14 and all(set(v)==set(sp) for v in groups.values()) and all(len({p for p,t in groups if t==m})==14 for m in (10,12,1,4)),"plot/session roster")
    require(set(actor)=={k+(s,) for k in groups for s in sp},"actor/tray key support")
    mismatch=[{"key":[p,m,s],"tray_minus_identified":v[s]-actor[p,m,s]} for (p,m),v in groups.items() for s in sp if v[s]!=actor[p,m,s]]
    require(not any(x["tray_minus_identified"]<0 for x in mismatch),"identified actor count exceeds tray")
    data=[{"site":p,"session":str(m),"stratum":"all","y":[v[s] for s in sp]} for (p,m),v in sorted(groups.items())]
    return data,sp,18,{"tray_rows":168,"plot_sessions":56,"actor_records":len(ak),"actor_tray_difference":mismatch,"tray_total":sum(sum(r["y"]) for r in data),"paper_published_total":259,"observed_tray_endpoint":"recorded seed removals includes eaten in situ; actor check diagnostic only"}
def fuka():
    code=check_author();b=verified_file(ART,1,41748726,17566,"e3c7be6ac2336a370e46eb766b3a91be",SHA)
    o={};a,clean=make(b,o);g=defaultdict(dict)
    for r in a:
        key=(r["site"],r["season"],r["treatment"]);v=r["all_access_unrecovered"]*10
        require(abs(v-round(v))<1e-8 and 0<=round(v)<=10 and r["species"] not in g[key],"Fuka count reconstruction")
        g[key][r["species"]]=int(round(v))
    require(len(g)==62 and all(set(v)==set(SPEC) for v in g.values()),"Fuka source roster")
    d=[{"site":p,"session":m,"stratum":t,"y":[v[s] for s in SPEC]} for (p,m,t),v in sorted(g.items())]
    return d,SPEC,10,{"source_sha256":SHA,"author_sha256":code,**o["source_support"],"endpoint":"author-defined all-access unrecovered count, not rodent-only count; retain V31 exact matched contexts"}
@lru_cache(None)
def states(k,n,m):
    a=np.array([x+(m-sum(x),) for x in itertools.product(range(n+1),repeat=k-1) if 0<=m-sum(x)<=n],dtype=float)
    require(len(a)>0,"empty support")
    logc=np.sum(gammaln(n+1)-gammaln(a+1)-gammaln(n-a+1),axis=1)
    return a,logc
def finite(beta,k,n,m):
    a,logc=states(k,n,m);logw=logc+a@beta;z=logsumexp(logw);p=np.exp(logw-z)
    return a,logc,z,p,p@a
def fit(tr,k,n):
    y=np.array([r["y"] for r in tr],float);counts=Counter(map(int,y.sum(axis=1)));sumy=y.sum(axis=0)
    # Identified against final species. Fixed N(0,2^2) penalty on free
    # log-odds, and predeclared numeric bounds; no tuning.
    def objective(x):
        beta=np.r_[x,0.];v=-sumy@beta;g=-sumy.copy()
        for m,c in counts.items():
            a,lc,z,p,ex=finite(beta,k,n,m);v+=c*z;g+=c*ex
        return float(v+np.sum(x*x)/8),g[:-1]+x/4
    r=minimize(objective,np.zeros(k-1),method="L-BFGS-B",jac=True,bounds=[(-8,8)]*(k-1),options={"ftol":1e-11,"gtol":1e-7,"maxiter":500})
    require(r.success and np.all(np.isfinite(r.x)),"finite optimizer did not converge")
    return np.r_[r.x,0.]
def informative(r,k,n):
    return 0<sum(r["y"])<k*n
def metrics(rows):
    plots=sorted({r["site"] for r in rows});models=("equal","multinomial","finite")
    if not rows:return None
    def avg(key,m):return float(np.mean([np.mean([r[key][m] for r in rows if r["site"]==p]) for p in plots]))
    return {"n":len(rows),"plots":len(plots),"mean_conditional_negative_log_score":{m:avg("nll",m) for m in models},"mean_composition_TV":{m:avg("tv",m) for m in models}}
def evaluate(data,species,n):
    k=len(species);info=[r for r in data if informative(r,k,n)];out={"total_contexts":len(data),"informative_contexts":len(info),"zero_total_contexts":sum(sum(r["y"])==0 for r in data),"full_total_contexts":sum(sum(r["y"])==k*n for r in data)}
    out["descriptive_sessions"]=[]
    for t in sorted({r["session"] for r in data}):
        v=[r for r in data if r["session"]==t];x=np.sum([r["y"] for r in v],axis=0);m=int(x.sum())
        out["descriptive_sessions"].append({"session":t,"contexts":len(v),"total_handled_or_unrecovered":m,"per_offered_fraction":m/(len(v)*k*n),"counts":list(map(int,x)),"composition":list(map(float,x/m)) if m else None})
    if len({r["site"] for r in info})<6 or len({r["session"] for r in info})<3:
        return {**out,"status":"STOP_INFORMATIVE_SUPPORT"}
    # Exclude both the target plot (all years/sessions) AND the target
    # deployment session (all plots); Fuka stratified by shrub treatment.
    # This tests conditional allocation given the observed held-out total,
    # not prediction of that total or a known future season.
    scores=[];stops=[]
    for r in info:
        tr=[x for x in info if x["site"]!=r["site"] and x["session"]!=r["session"] and x["stratum"]==r["stratum"]]
        if len({x["site"] for x in tr})<4 or len({x["session"] for x in tr})<2:
            stops.append({"site":r["site"],"session":r["session"],"stratum":r["stratum"],"train_n":len(tr),"train_plots":len({x["site"] for x in tr}),"train_sessions":len({x["session"] for x in tr})});continue
        y=np.array(r["y"],float);m=int(y.sum());beta=fit(tr,k,n)
        totals=np.sum([x["y"] for x in tr],axis=0)
        # Fixed 0.5 per species for multinomial baseline. All three
        # distributions have explicit normalized probabilities. The
        # multinomial can allocate positive probability to impossible counts.
        q=(totals+.5)/(sum(totals)+.5*k)
        lcomb=float(np.sum(gammaln(n+1)-gammaln(y+1)-gammaln(n-y+1)))
        a,lc,z,p,ex=finite(beta,k,n,m)
        lp_finite=lcomb+y@beta-z
        lp_equal=lcomb-(gammaln(k*n+1)-gammaln(m+1)-gammaln(k*n-m+1))
        lp_multi=gammaln(m+1)-np.sum(gammaln(y+1))+y@np.log(q)
        require(all(np.isfinite([lp_finite,lp_equal,lp_multi])) and max(lp_finite,lp_equal,lp_multi)<1e-8,"invalid probability")
        means={"equal":np.full(k,m/k),"multinomial":m*q,"finite":ex}
        scores.append({**r,"total":m,"train_n":len(tr),"train_plots":len({x["site"] for x in tr}),"train_sessions":len({x["session"] for x in tr}),"beta":list(map(float,beta)),"nll":{"equal":float(-lp_equal),"multinomial":float(-lp_multi),"finite":float(-lp_finite)},"tv":{f:float(np.abs(y-a).sum()/(2*m)) for f,a in means.items()},"predicted_composition":{f:list(map(float,a/m)) for f,a in means.items()},"multinomial_expected_count_exceeds_supply":bool(np.any(m*q>n+1e-10)),"observed_used_species":int(np.sum(y>0)),"finite_expected_used_species":float(p@np.sum(states(k,n,m)[0]>0,axis=1))})
    out["unsupported_folds"]=stops
    if stops or len(scores)!=len(info):
        return {**out,"status":"STOP_BLOCKED_TRAIN_SUPPORT","scored_folds_discarded":len(scores)}
    ss=sorted({r["site"] for r in scores});metrics_all=metrics(scores)
    per=[{"site":p,**metrics([r for r in scores if r["site"]==p])} for p in ss]
    wins={b:sum(r["mean_conditional_negative_log_score"]["finite"]<r["mean_conditional_negative_log_score"][b] for r in per) for b in ("equal","multinomial")}
    gate={b:metrics_all["mean_conditional_negative_log_score"]["finite"]<metrics_all["mean_conditional_negative_log_score"][b] and wins[b]>=math.ceil(.75*len(ss)) for b in wins}
    return {**out,"status":"CONDITIONAL_ALLOCATION_EVALUATED","scores":metrics_all,"per_plot":per,"wins":wins,"required_wins":math.ceil(.75*len(ss)),"gate_vs_each_baseline":gate,"both_gate":all(gate.values()),"infeasible_multinomial_mean_contexts":sum(r["multinomial_expected_count_exceeds_supply"] for r in scores),"by_session":{t:metrics([r for r in scores if r["session"]==t]) for t in sorted({r["session"] for r in scores})},"predictions":scores}
def main():
    out={"status":"TWO_SOURCE_CONDITIONAL_ALLOCATION","boundary":"Retrospective conditional allocation given realized held-out seed loss, not future intensity, causal preference, natural diet or seed fate after movement. Two convenience forests, one annual cycle each. Fisher conditional odds are a statistical capacity-aware null, not a sequential behavioral model. Finite model log-score gain can reflect mathematical support alone. Previously analyzed sources; distinct estimand, not fresh external replication. No claim that failure to improve implies constant preferences."}
    for name,fn in (("Vavra",vavra),("Fuka",fuka)):
        try:
            d,sp,n,support=fn();out[name]={"species":sp,"offered_per_species":n,"source":support,"result":evaluate(d,sp,n)}
        except Exception as e:out[name]={"status":"STOP_SOURCE_OR_SUPPORT","reason":type(e).__name__+": "+str(e)[:300]}
    p=pathlib.Path("build/neon_finite_offer_v36.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    compact=json.loads(json.dumps(out))
    for x in ("Vavra","Fuka"):
        if "result" in compact[x]:compact[x]["result"].pop("predictions",None)
    print(json.dumps(compact,indent=2,sort_keys=True))
if __name__=="__main__":main()
