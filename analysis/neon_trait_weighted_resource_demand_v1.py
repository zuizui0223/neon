"""Exploratory trait-weighted potential demand, NOT actual consumption.
Inputs: verified Dri et al 2025 archive, Sachser et al 2021 derived annual
table, COMBINE v4 reported (non-imputed) trait table.
Fixed alpha .75; .67 and 1 sensitivity. No fitted coefficients or p-values.
"""
import pathlib,csv,json,hashlib,zipfile,io,statistics as st,collections,math
out=pathlib.Path("build");out.mkdir(exist_ok=True)
def locate(root,pat): 
    hits=list(pathlib.Path(root).glob(pat));assert len(hits)==1,(root,pat,hits);return hits[0]
def verified(p,h): 
    b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==h;return b
def csvread(p):
    with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def ranks(v):
    return [(sum(x<z for x in v)+(sum(x==z for x in v)-1)/2)/(len(v)-1) for z in v]
def metric(s,d):
    a,b=ranks(s),ranks(d)
    return {"rho":st.correlation(a,b) if len(set(a))>1 and len(set(b))>1 else None,
            "mean_abs_gap":st.mean(abs(x-y) for x,y in zip(a,b)),
            "high_resource_low_demand":sum(x>=.75 and y<=.25 for x,y in zip(a,b)),
            "low_resource_high_demand":sum(x<=.25 and y>=.75 for x,y in zip(a,b))}
def changes(a,b):
    x,y=ranks(a),ranks(b)
    return {"rho":st.correlation(x,y),"mean_abs_rank_change":st.mean(abs(u-v) for u,v in zip(x,y)),
            "max_abs_rank_change":max(abs(u-v) for u,v in zip(x,y)),
            "n_rank_change":sum(abs(u-v)>1e-12 for u,v in zip(x,y))}
def extreme_bounds(s,lo,hi):
    """Exact per-year rank extrema under independent arbitrary genus mixtures.
    Counts of certain/possible extreme mismatches are marginal bounds, not
    necessarily jointly attainable. Ties receive midranks.
    """
    assert len(s)==len(lo)==len(hi)>1 and all(a<=b for a,b in zip(lo,hi))
    n=len(s);r=ranks(s)
    def pair(x,y):return 1 if x>y else .5 if x==y else 0
    lower=[sum(pair(lo[i],hi[j]) for j in range(n) if i!=j)/(n-1) for i in range(n)]
    upper=[sum(pair(hi[i],lo[j]) for j in range(n) if i!=j)/(n-1) for i in range(n)]
    return {"certain_high_resource_low_demand":sum(x>=.75 and u<=.25 for x,u in zip(r,upper)),
            "possible_high_resource_low_demand":sum(x>=.75 and l<=.25 for x,l in zip(r,lower)),
            "certain_low_resource_high_demand":sum(x<=.25 and l>=.75 for x,l in zip(r,lower)),
            "possible_low_resource_high_demand":sum(x<=.25 and u>=.75 for x,u in zip(r,upper)),
            "mean_rank_interval_width":st.mean(u-l for l,u in zip(lower,upper))}
alphas=[.67,.75,1.]
# Holt: use published annual aggregate of mouse number and mean body mass,
# do not claim the mean-power equals the sum of individual mass powers.
with zipfile.ZipFile(io.BytesIO(verified(locate("holt","50529696_*"),"ca47ac53e0f5b91fedaad3d7a6c3ba0be3efc918cbe280729c06818e35c768e5"))) as z:
    def zcsv(name):return list(csv.DictReader(io.StringIO(z.read("Data and code/Data/"+name).decode("utf-8-sig"))))
    mass=zcsv("mice83_21_tr_bm_aug.csv")
    seed=zcsv("seeds83_20_year_sp_wide2.csv")
M={int(r["year"]):(int(r["nind"]),float(r["bmass_mean"])) for r in mass}
S={int(r["year"]):int(r["RO"])/(14.5 if int(r["year"])<1988 else 25.588 if int(r["year"])<=1990 else 11.088) for r in seed}
assert len(M)==len(mass)==39 and len(S)==len(seed)==37
assert all(n>0 and w>0 and math.isfinite(w) for n,w in M.values())
assert all(r["month"]=="AUG" for r in mass)
years=sorted(y for y in S if y in M and y+1 in M)
assert len(years)==37 and 2014 not in years
holt=[]
for subset in [years,[y for y in years if y>=1991]]:
    s=[S[y] for y in subset]
    for off in [0,1]:
        n=[M[y+off][0] for y in subset];m=[M[y+off][1] for y in subset]
        r={"n":len(subset),"offset":off,"unweighted":metric(s,n),"weighted":[]}
        for a in alphas:
            d=[x*y**a for x,y in zip(n,m)]
            r["weighted"].append({"alpha":a,"resource":metric(s,d),"count_to_demand_rank":changes(n,d)})
        holt.append(r)
# Body mass vs count as separate components of change in log proxy.
all_years=sorted(M)
growth=[]
for y in all_years[1:]:
    if y-1 not in M:continue
    n0,m0=M[y-1];n1,m1=M[y]
    growth.append({"year":y,"log_count_change":math.log(n1/n0),"log_mass_change":math.log(m1/m0)})
for r in growth:
    r["log_demand_change"]=r["log_count_change"]+.75*r["log_mass_change"]
growth_summary={"n":len(growth),"same_direction_count_and_mass":sum(r["log_count_change"]*r["log_mass_change"]>0 for r in growth),
    "opposite_direction":sum(r["log_count_change"]*r["log_mass_change"]<0 for r in growth),
    "zero_component":sum(r["log_count_change"]*r["log_mass_change"]==0 for r in growth),
    "demand_vs_count_sign_reversal":sum(r["log_count_change"]*r["log_demand_change"]<0 for r in growth),
    "mean_abs_log_count_change":st.mean(abs(r["log_count_change"]) for r in growth),
    "mean_abs_log_mass_contribution":st.mean(.75*abs(r["log_mass_change"]) for r in growth),
    "mean_mass_g_range":[min(w for n,w in M.values()),max(w for n,w in M.values())]}
# Austria: three possible Apodemus species per source paper; never impute composition.
trait=locate("traits","27703263_*")
verified(trait,"14ace2dff03b71c20dc923a9eb293aaadc29934e21c6f11fa30d1b70e5abab92")
data=csvread(trait)
def norm(x):return " ".join(x.replace("_"," ").split()).casefold()
names=["Myodes glareolus","Apodemus flavicollis","Apodemus sylvaticus","Apodemus alpicola","Peromyscus leucopus"]
def num(v):
    if v is None or v.strip() in ("","NA","NaN"):return None
    x=float(v);assert math.isfinite(x);return x
traits={}
for name in names:
    keys={norm(name)}
    if name=="Myodes glareolus":keys.add(norm("Clethrionomys glareolus"))
    matched=[r for r in data if keys.intersection({norm(r["iucn2020_binomial"]),norm(r["phylacine_binomial"])})]
    if len(matched)!=1:
        traits[name]={"status":"UNRESOLVED","matches":len(matched)};continue
    r=matched[0];m=num(r["adult_mass_g"]);f=num(r["det_seed"])
    assert m is None or m>0
    assert f is None or 0<=f<=100
    traits[name]={"status":"MATCHED","iucn_name":r["iucn2020_binomial"],"phylacine_name":r["phylacine_binomial"],"mass_g":m,"seed_diet_pct":f}
austria=csvread(locate("austria","rothwald_annual.csv"))
assert len(austria)==24
species=names[1:4];vole=names[0];result=[]
for site in ["PFs","PFb"]:
    rs=sorted([r for r in austria if r["site"]==site],key=lambda r:int(r["crop_year"]))
    assert [int(r["crop_year"]) for r in rs]==list(range(2007,2019))
    for resource in ["beech","beech_plus_conifers"]:
        s=[float(r["beech_seed"])+(float(r["conifer_seed"]) if resource!="beech" else 0) for r in rs]
        for off in ["same","next"]:
            v=[float(r["myodes_"+off]) for r in rs];a=[float(r["apodemus_"+off]) for r in rs];n=[x+y for x,y in zip(v,a)]
            r={"site":site,"resource":resource,"offset":off,"n":len(n),"unweighted":metric(s,n),"weighted":[]}
            for mode in ["mass","mass_and_seed_diet"]:
                for alpha in alphas:
                    def weight(k):
                        t=traits[k]
                        if t.get("mass_g") is None:return None
                        f=1. if mode=="mass" else t.get("seed_diet_pct")
                        if f is None:return None
                        return t["mass_g"]**alpha*(1 if mode=="mass" else f/100)
                    wv=weight(vole);wa={k:weight(k) for k in species};scenarios=[]
                    for k,w in wa.items():
                        if wv is None or w is None:continue
                        d=[x*wv+y*w for x,y in zip(v,a)]
                        if len(set(d))<2:continue
                        scenarios.append({"all_apodemus_as":k,"resource":metric(s,d),"count_to_demand_rank":changes(n,d)})
                    row={"mode":mode,"alpha":alpha,"weights":{"vole":wv,"apodemus":wa},"fixed_species_scenarios":scenarios}
                    if wv is not None and all(w is not None for w in wa.values()):
                        lo=[x*wv+y*min(wa.values()) for x,y in zip(v,a)];hi=[x*wv+y*max(wa.values()) for x,y in zip(v,a)]
                        row["variable_mixture_bounds"]=extreme_bounds(s,lo,hi);row["status"]="ALL_CANDIDATES_AVAILABLE"
                    else:row["status"]="MISSING_TRAIT_NO_FULL_MIXTURE_BOUND"
                    r["weighted"].append(row)
            result.append(r)
# Cross-check published prior rank outcomes under exact same common support.
assert abs(holt[0]["unweighted"]["rho"]-.1895560432468619)<1e-12
assert abs(holt[1]["unweighted"]["rho"]-.8028452874925904)<1e-12
assert abs(result[0]["unweighted"]["rho"]-(-.3006993006993007))<1e-12
report={"scope":"Exploratory potential demand proxy; no direct intake, fate, predictive validation or causal inference. Two target taxa only in Austria, not entire community. Holt fixed species diet multiplier cancels ranks; genus uncertainty and taxon-specific detection remain. Same Holt literal year labels and Austria source crop-year convention as prior runs.","traits":traits,"holt":holt,"holt_growth":growth_summary,"austria":result}
(out/"receipt.json").write_text(json.dumps(report,indent=2))
with (out/"holt_log_changes.csv").open("w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(growth[0]));w.writeheader();w.writerows(growth)
print(json.dumps(report,indent=2))
