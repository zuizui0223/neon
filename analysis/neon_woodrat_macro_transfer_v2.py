"""V2 source-only quarantine, original V1 metrics and support unchanged.
Exploratory independent population and whole-year holdouts on Weinstein 2025.
Fixed after source schema/prior-art review, before this outcome.
Do not conflate precipitation gradient with seasonal food persistence.
Population: leave entire State+County out, compare same-species centroid,
two geographical neighbors vs two long-term precipitation analogs; both
neighbors selected from remaining same-species populations, distinct counties
not required among training populations. Two-climate-neighbor is not trained on diet.
Whitewater: leave whole calendar year AND held-year known individual IDs out;
predict each survey from two outside-year nearest greenness analogs vs two
nearest calendar days and pooled training centroid. Fixed 60-day maximum
nearest NDVI date discrepancy; no lag selection. Both primary tests use
family RRA; normalized incidence sensitivity. Raw relative DNA, not biomass.
"""
import csv, pathlib, json, math, statistics as st, collections, datetime as dt, hashlib
root=pathlib.Path("source"); ext=pathlib.Path("extracted"); out=pathlib.Path("build");out.mkdir(exist_ok=True)
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def verify(name,h):
    p=root/name
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h,(name,"hash")
    return p
m=read(ext/"metadata.csv");r=read(ext/"family_reads.csv")
assert len(m)==len(r)==len({x["sample_key"] for x in m})==len({x["sample_key"] for x in r})
M={x["sample_key"]:x for x in m}
families=[k for k in r[0] if k!="sample_key"]; assert len(families)==len(set(families))
counts={}
for x in r:
    k=x["sample_key"];assert k in M
    a=tuple(int(float(x[f])) for f in families)
    assert all(v>=0 for v in a) and sum(a)>0
    counts[k]=a
assert set(counts)==set(M)
def normal(a):return tuple(x/sum(a) for x in a)
def avg(a):return tuple(map(st.mean,zip(*a)))
def tv(a,b):return .5*sum(abs(x-y) for x,y in zip(a,b))
def hav(a,b):
    lat1,lat2=map(math.radians,[float(a["Latitude"]),float(b["Latitude"])])
    dlon=math.radians(float(b["Longitude"])-float(a["Longitude"]))
    x=math.sin((lat2-lat1)/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return 6371*2*math.asin(min(1,math.sqrt(x)))
pr=read(verify("diet_pops_30yrnorm_ppt_1980to2010_prism.csv","a51d02b4ce31753c7db68f9d3674012c63b549bbfd6b25420d0ef53df8761006"))
P={x["Phylo_Code"]:x for x in pr};assert len(P)==len(pr)==57
popgroups=collections.defaultdict(list)
for k,x in M.items():
    if x["author_pop_keep"]=="TRUE":popgroups[x["Phylo_Code"]].append(k)
assert len(popgroups)==57 and set(popgroups)==set(P)
spec={}
for p,ks in popgroups.items():
    ss={M[k]["Spec"] for k in ks};assert len(ss)==1
    spec[p]=next(iter(ss));assert all(M[k]["County"].strip()==P[p]["County"].strip() for k in ks)
assert len(set(spec.values()))==13
ppt="ppt_mm_1980to2010mean_prism"
assert all(float(x[ppt])>0 and math.isfinite(float(x[ppt])) for x in P.values())
def county(p):return (P[p]["State"].strip(),P[p]["County"].strip())
nd=read(verify("whitewater_ndvi_evi_colnames_19891001_20231218.csv","bd4b735a39d8629b9bf75cd759da076d771349ea5c26d233e80a328a59a7f83f"))
ND=[]
for x in nd:
    v=float(x["ndvi"]);assert math.isfinite(v)
    ND.append((dt.datetime.strptime(x["date"],"%m/%d/%Y").date(),v))
assert len(ND)==len({x[0] for x in ND})
def knownid(k):
    v=M[k]["Animal_ID"].strip()
    return v if v not in ("","NA","NaN","None") else None
# V2 source-only correction: quarantine all known individuals with a conflicting
# date/year/month, including their otherwise valid records. Never choose a date.
# Keep original author spatial roster intact, check that conflict rows do not enter it.
ww0=collections.defaultdict(list); conflicts=[]
for k,x in M.items():
    if x["Site"]=="White Water":
        d=dt.datetime.strptime(x["Date"],"%m/%d/%y").date()
        ww0[d].append(k)
        if d.year!=int(x["Year"]) or d.strftime("%B")!=x["Month"]:
            conflicts.append({"sample_key":k,"Date":x["Date"],"Year":x["Year"],"Month":x["Month"],"known_ID":bool(knownid(k)),"author_pop_keep":x["author_pop_keep"]})
assert len(ww0)==13 and sum(map(len,ww0.values()))==179
badkeys={x["sample_key"] for x in conflicts}
badids={knownid(k) for k in badkeys if knownid(k)}
ww={d:[k for k in ks if k not in badkeys and knownid(k) not in badids] for d,ks in ww0.items()}
ww={d:ks for d,ks in ww.items() if ks}
audit={"conflicts":conflicts,"conflicting_individuals":len(badids),"temporal_excluded_samples":179-sum(map(len,ww.values())),"spatial_retained_conflicts":sum(k in badkeys for ks in popgroups.values() for k in ks),"spatial_roster_conflict_individuals":sum(knownid(k) in badids for ks in popgroups.values() for k in ks)}
# Report source-defined spatial roster; if a disputed row is retained, skip
# spatial comparison rather than silently altering the original roster.
print("DATE_AUDIT",json.dumps(audit),flush=True)
def circular(d1,d2):
    # map month/day to leap-neutral calendar for date-of-year analog.
    a=dt.date(2000,d1.month,d1.day).timetuple().tm_yday
    b=dt.date(2000,d2.month,d2.day).timetuple().tm_yday
    h=abs(a-b);return min(h,366-h)
gi={};dist={}
for d in ww:
    t,v=min(ND,key=lambda z:(abs((z[0]-d).days),z[0]))
    dist[d]=abs((t-d).days);gi[d]=v
def summarize(rows,keys,block):
    if not rows:return {"n":0,"status":"INSUFFICIENT_SUPPORT"}
    result={"n":len(rows),"blocks":len({r[block] for r in rows}),"mean_TV":{k:st.mean(r[k] for r in rows) for k in keys},
            "block_means":{}}
    for b in sorted({r[block] for r in rows}):
        z=[r for r in rows if r[block]==b]
        result["block_means"][b]={k:st.mean(r[k] for r in z) for k in keys}
    result["equal_block_TV"]={k:st.mean(v[k] for v in result["block_means"].values()) for k in keys}
    return result
results=[]
for rep in ["RRA","incidence"]:
    prof={k:normal(v if rep=="RRA" else tuple(int(x>0) for x in v)) for k,v in counts.items()}
    cp={p:avg([prof[k] for k in ks]) for p,ks in popgroups.items()}
    geo=[]
    for p in sorted(cp) if audit['spatial_retained_conflicts']==0 else []:
        train=[q for q in cp if q!=p and spec[q]==spec[p] and county(q)!=county(p)]
        if len(train)<3:continue
        near=sorted(train,key=lambda q:(hav(P[p],P[q]),q))[:2]
        rain=sorted(train,key=lambda q:(abs(math.log(float(P[p][ppt])/float(P[q][ppt]))),q))[:2]
        base=avg([cp[q] for q in train]);x=cp[p]
        geo.append({"population":p,"species":spec[p],"n":len(popgroups[p]),"n_train":len(train),"county":"|".join(county(p)),
                    "species_pool":tv(x,base),"geo2":tv(x,avg([cp[q] for q in near])),"rain2":tv(x,avg([cp[q] for q in rain])),
                    "geo_neighbors":near,"rain_neighbors":rain,
                    "geo_mean_km":st.mean(hav(P[p],P[q]) for q in near),"rain_mean_km":st.mean(hav(P[p],P[q]) for q in rain)})
    temporal=[]
    for d in sorted(ww):
        if len(ww[d])<3 or dist[d]>60:continue
        blocked_ids={knownid(k) for dd,ks in ww.items() if dd.year==d.year for k in ks if knownid(k)}
        target=[k for k in ww[d] if knownid(k)] # matched primary individual-known support
        if len(target)<3:continue
        train={dd:[k for k in ks if knownid(k) and knownid(k) not in blocked_ids] for dd,ks in ww.items() if dd.year!=d.year and dist[dd]<=60}
        train={dd:ks for dd,ks in train.items() if len(ks)>=3}
        if len(train)<3:continue
        ts={dd:avg([prof[k] for k in ks]) for dd,ks in train.items()}
        analog=sorted(train,key=lambda dd:(abs(gi[d]-gi[dd]),dd))[:2]
        cal=sorted(train,key=lambda dd:(circular(d,dd),dd))[:2]
        x=avg([prof[k] for k in target]);base=avg(list(ts.values()))
        temporal.append({"survey":str(d),"year":str(d.year),"n":len(target),"ndvi":gi[d],"nearest_ndvi_days":dist[d],"training_surveys":len(train),
                         "all_years_pool":tv(x,base),"calendar2":tv(x,avg([ts[q] for q in cal])),"ndvi2":tv(x,avg([ts[q] for q in analog])),
                         "calendar_neighbors":[str(q) for q in cal],"ndvi_neighbors":[str(q) for q in analog],
                         "calendar_mean_days":st.mean(circular(d,q) for q in cal),"ndvi_mean_diff":st.mean(abs(gi[d]-gi[q]) for q in analog)})
    results.append({"representation":rep,"spatial":summarize(geo,["species_pool","geo2","rain2"],"species"),"spatial_folds":geo,
                   "temporal":summarize(temporal,["all_years_pool","calendar2","ndvi2"],"year"),"temporal_folds":temporal})
report={"scope":"Exploratory processed DNA family composition; macro spatial and single-site temporal panels separate. No direct food biomass, intake, causal effect or temporal response across all populations.","n_samples":len(M),"n_families":len(families),"n_population_samples":sum(map(len,popgroups.values())),"n_populations":len(popgroups),"n_species":len(set(spec.values())),"n_WW_samples":sum(map(len,ww.values())),"WW_n_surveys":len(ww),"date_audit":audit,"WW_original_samples":179,"WW_original_surveys":13,"WW_support":[{"date":str(d),"n":len(ks),"known_ID":sum(bool(knownid(k)) for k in ks),"ndvi":gi[d],"ndvi_date_gap":dist[d]} for d,ks in sorted(ww.items())],"results":results}
(out/"receipt.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
