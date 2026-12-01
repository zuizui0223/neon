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
            pairs.append({"site_key":repr(site),"study":site[0],"country":site[1],"site":site[2],"a":a,"b":b,"n":len(ys),"start":ys[0],"end":ys[-1],"a_measure":ka[5:],"b_measure":kb[5:],**m})
    return {"mode":mode,"min_common_years":minimum,"tail_fraction":frac,"input_eligible_rows":eligible,"invalid_rows":nonfinite,"conflicting_series_excluded":len(bad),"n_series_chosen":len(chosen),"summary":summarize(pairs),"pairs":pairs}
configs=[("seed_cont",15,.25),("seed_all",15,.25),("repro_all",15,.25),("seed_cont",10,.25),("seed_cont",20,.25),("seed_cont",15,1/3)]
results=[analyze(*x) for x in configs]
report={"scope":"Exploratory conditional reproductive opportunity; MASTREE+ does not measure rodent use or resource biomass. Equal ranks ignore quantities, substitutability and seed phenology within year. Same source, exact site and coordinates, stand/patch, flag A, named genera only. No inference about all plant communities. Circular-shift expectation is exact marginal reference, not inferential null test. Equal study and site summaries; bootstrap descriptive only.","source_sha256":"218790c1cbc2bfad684b56a96be0228d17037c257842582f8a6a7e62f86c1ea9","n_source_rows":len(rows),"results":[{k:v for k,v in r.items() if k!="pairs"} for r in results]}
(out/"receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=True));print(json.dumps(report,indent=2,ensure_ascii=True))
for i,r in enumerate(results):
    if r["pairs"]:
        with (out/f"pairs_{i}.csv").open("w",newline="",encoding="utf8") as f:
            w=csv.DictWriter(f,fieldnames=list(r["pairs"][0]));w.writeheader();w.writerows(r["pairs"])
