"""Neby 2024 independent-year transfer of seasonal plant diet composition.
Source filtered archive at author GitLab commit 63645c91241bf0c1ef2426c95fba7bb57b8a0641.
Exploratory; plant DNA (not seed tissue/intake); no individual longitudinal or abundance inference.
Lock: one Sper01/G-H.plant marker, explicit host metadata from demultiplex labels, 2018/2019 matched calendar months, Jan-Apr vs Jun-Aug, min 3 samples per month-year and min 2 common months per season. Equal month weights. Hold out one entire year. Compare constant vs seasonal centroid via total variation, both training years. Direct samples primary; all source habitat strata sensitivity (95 indirect hosts not independently verified). Genus with unresolved bucket and literal taxonomic name representations retained.
"""
import pathlib,tarfile,io,csv,hashlib,collections,statistics as st,json,math,re
src=pathlib.Path("input/neby_filtered.tar.gz")
assert hashlib.sha256(src.read_bytes()).hexdigest()=="42a3659367cddb88f2176f7763c35b010bf7f5a1a70fd3f1482623545658694a"
with tarfile.open(src,"r:gz") as t:
    paths=[p for p in t.getmembers() if p.isfile()]
    files=[p for p in paths if p.name.endswith("/Table_J_overviewOnAllData_edible.csv")]
    assert len(files)==1
    data=list(csv.DictReader(io.StringIO(t.extractfile(files[0]).read().decode("utf-8-sig"))))
    ids=collections.defaultdict(set)
    for p in paths:
        if "/1_Demultiplexing sample descriptions/" not in p.name or not p.name.endswith(".txt"):continue
        for line in t.extractfile(p).read().decode("utf-8-sig").splitlines():
            a=line.split("\t")
            if len(a)<2:continue
            m=re.fullmatch(r"([^_]+)_r\d+_(\d{4}-\d{2}-\d{2})_.*_(bank_vole|tundra_vole)",a[1])
            if m:ids[m[1],m[2][:7]].add(m[3])
assert len(data)==10923
meta=collections.defaultdict(set)
for r in data:meta[r["Sample_ID"],r["date"]].add((r["TypeOfSampling"],r["Habitat"]))
assert all(len(v)==1 for v in meta.values())
primer_counts=collections.Counter(r["Primer"] for r in data)
plant=[r for r in data if r["Primer"]=="G-H.plant"]
assert len(plant)==4150
profiles=collections.defaultdict(lambda:collections.Counter())
genus_profiles=collections.defaultdict(lambda:collections.Counter())
motu_profiles=collections.defaultdict(lambda:collections.Counter())
unmapped=collections.Counter(); direct_unmapped=0; host_conflicts=0; direct_host={}; habitat_host={"Forest":"bank_vole","Ditch":"tundra_vole"}
seen=set();duplicate=0
for r in plant:
    key=(r["Sample_ID"],r["date"]);host=ids.get(key,set())
    if len(host)!=1:
        unmapped["ambiguous" if len(host)>1 else "absent"]+=1
        if r["TypeOfSampling"]=="Direct":direct_unmapped+=1
    else:
        h=next(iter(host));direct_host[key]=h
        if habitat_host.get(r["Habitat"])!=h:host_conflicts+=1
    assert r["Habitat"] in habitat_host
    v=float(r["TaxaRRA"]);assert math.isfinite(v) and 0<=v<=1
    k=(key,r["MotusID"])
    if k in seen:duplicate+=1
    seen.add(k)
    name=r["scientific_name"];g=r["genus_name"]
    profiles[key][name]+=v
    genus_profiles[key][g if g not in ("","NA") else "__unresolved_genus__"]+=v
    motu_profiles[key][r["MotusID"]]+=v
# Duplicate MOTU rows require explanation, not dedup by guess.
report={"scope":"exploratory temporal transfer of filtered plant DNA proportions, no natural resource or density series","all_rows":len(data),"primer_rows":dict(primer_counts),"gh_rows":len(plant),"unmapped_gh_rows":dict(unmapped),"duplicate_sample_MOTU":duplicate,"host_habitat_method_counts":{},"support":[],"results":[]}
counts=collections.Counter((habitat_host[next(iter(meta[k]))[1]],*next(iter(meta[k]))) for k in profiles)
report["direct_unmapped_rows"]=direct_unmapped
report["host_habitat_conflicting_rows"]=host_conflicts
report["host_assignment"]="Direct: explicit demultiplex host labels; all_habitat: source habitat strata corroborated by all explicit labels and published 127/66 plant sample counts, not independently verified host for 95 indirect samples."
assert len(profiles)==193 and sum(n for (h,m,a),n in counts.items() if h=="bank_vole")==127
report["host_habitat_method_counts"]=[{"host":h,"method":m,"habitat":a,"n":n} for (h,m,a),n in sorted(counts.items())]
report["gh_sample_totals_range"]=[min(map(sum,[v.values() for v in profiles.values()])),max(map(sum,[v.values() for v in profiles.values()]))]
out=pathlib.Path("build");out.mkdir(exist_ok=True)
def centroid(ps):
    assert ps
    c=collections.Counter()
    for p in ps:
        for k,v in p.items():c[k]+=v/len(ps)
    return c
def normalize(p):
    s=sum(p.values());assert s>0
    return {k:v/s for k,v in p.items()}
def tv(a,b):return .5*sum(abs(a.get(k,0)-b.get(k,0)) for k in a.keys()|b.keys())
def season(m):return "winter" if m<=4 else "summer"
for host in ["bank_vole","tundra_vole"]:
    for mode in ["Direct","all_habitat"]:
        eligible=[k for k in profiles if (direct_host.get(k)==host if mode=="Direct" else habitat_host[next(iter(meta[k]))[1]]==host) and (mode=="all_habitat" or next(iter(meta[k]))[0]==mode) and k[1][:4] in ("2018","2019") and int(k[1][5:]) in (1,2,3,4,6,7,8)]
        grouped=collections.defaultdict(list)
        for k in eligible:grouped[int(k[1][:4]),int(k[1][5:])].append(k)
        months=[m for m in [1,2,3,4,6,7,8] if all(len(grouped[y,m])>=3 for y in (2018,2019))]
        support={"host":host,"mode":mode,"month_counts":{f"{y}-{m:02d}":len(grouped[y,m]) for y in (2018,2019) for m in [1,2,3,4,6,7,8]},"matched_months":months,"status":"GO" if sum(m<=4 for m in months)>=2 and sum(m>=6 for m in months)>=2 else "INSUFFICIENT_SUPPORT"}
        report["support"].append(support)
        if support["status"]!="GO" or direct_unmapped or host_conflicts or duplicate:continue
        for rep,ps in [("literal_taxon",profiles),("genus_with_unresolved",genus_profiles),("motu",motu_profiles)]:
            means={(y,m):centroid([normalize(ps[k]) for k in grouped[y,m]]) for y in (2018,2019) for m in months}
            scores=[]
            for train,test in [(2018,2019),(2019,2018)]:
                sc={s:centroid([means[train,m] for m in months if season(m)==s]) for s in ("winter","summer")}
                base=centroid([sc["winter"],sc["summer"]]) # balanced seasons, equal month within season
                for m in months:
                    a=tv(means[test,m],base);b=tv(means[test,m],sc[season(m)])
                    scores.append({"train_year":train,"test_year":test,"month":m,"n":len(grouped[test,m]),"constant_TV":a,"season_TV":b,"gain":a-b})
            row={"host":host,"mode":mode,"representation":rep,"n_matched_months":len(months),"n_samples":sum(len(grouped[y,m]) for y in (2018,2019) for m in months),"mean_constant_TV":st.mean(s["constant_TV"] for s in scores),"mean_season_TV":st.mean(s["season_TV"] for s in scores),"mean_gain":st.mean(s["gain"] for s in scores),"wins":sum(s["gain"]>0 for s in scores),"n_month_predictions":len(scores),"year_gains":{str(y):st.mean(s["gain"] for s in scores if s["test_year"]==y) for y in (2018,2019)},"scores":scores}
            report["results"].append(row)
report["status"]="SOURCE_KEY_STOP" if direct_unmapped or host_conflicts or duplicate else "ANALYSIS_COMPLETE"
(out/"receipt.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
