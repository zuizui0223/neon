"""Cage-weighted reanalysis of 2026 dormouse food x housing factorial.
Only 2018-19: source matches paper's 56 animals, every sex x food x
housing cell present. 2019-20 has 27 raw animals versus 24 stated,
and all grouped AL, all single IF; cannot estimate same-year interaction.
Pre-hibernation nest-temperature proxy, not individual metabolic rate.
Primary: common recorded weeks 6,7,8, average cage-week then cage mean.
Missing weekly duration bounded [0,168] hours; report bounds and complete-cage
sensitivity, no imputation, no significance or independent-year claim.
"""
import csv, collections as C, pathlib, hashlib, json, statistics as st, math
p=next(pathlib.Path("input").glob("62220371_*"))
assert hashlib.sha256(p.read_bytes()).hexdigest()=="168f8b5267abaf4de1e2625c3396d9e49cbeff17ed7af21786c6451b2a17aa5d"
raw=list(csv.DictReader(p.open(encoding="utf-8-sig",newline="")))
assert len(raw)==1246
assert len({(r["year"],r["Animal ID"],r["Time"]) for r in raw})==len(raw)
base=[r for r in raw if r["Time"]=="0"]
assert len(base)==83
assert C.Counter(r["year"] for r in base)=={"2018-19":56,"2019-20":27}
assert all((r["Group"],r["Treatment"]) in [("huddling","AL"),("single","IF")] for r in base if r["year"]=="2019-20")
r0=[r for r in raw if r["year"]=="2018-19"]
roster={r["Animal ID"]:r for r in base if r["year"]=="2018-19"}
assert len(roster)==56
cells=C.defaultdict(set);cages=C.defaultdict(set)
for id,r in roster.items():
    cell=(r["Sex"],r["Group"],r["Treatment"])
    cages[r["Interaction"]].add(id);cells[cell].add(r["Interaction"])
assert len(cages)==32 and len(cells)==8
assert all(len(cs)==(2 if key[1]=="huddling" else 6) for key,cs in cells.items())
assert all(len(ids)==(4 if roster[next(iter(ids))]["Group"]=="huddling" else 1) for ids in cages.values())
idx={(r["Animal ID"],r["Time"]):r for r in r0}
for r in r0:
    b=roster[r["Animal ID"]]
    assert all(r[k]==b[k] for k in ["Sex","Group","Treatment","Interaction","N.ind"])
def num(x):
    if x in ("","NA","NaN"):return None
    v=float(x);assert math.isfinite(v);return v
for r in r0:
    if r["Time"].isdigit() and 1<=int(r["Time"])<=10:
        v=num(r["tot.tolen"])
        assert v is None or 0<=v<=168,(r["Animal ID"],r["Time"],v)
def m(v):return st.mean(v)
def calc(name,windows):
    out=[]
    for c,ids in sorted(cages.items()):
        sex=roster[next(iter(ids))]["Sex"];week=windows[sex]
        vals=[num(idx[id,str(t)]["tot.tolen"]) for id in sorted(ids) for t in week]
        n=len(vals);obs=[v for v in vals if v is not None];nmiss=n-len(obs)
        out.append({"cage":c,"sex":sex,"housing":roster[next(iter(ids))]["Group"],"food":roster[next(iter(ids))]["Treatment"],"n_ind":len(ids),"n_weeks":len(week),"n_missing":nmiss,"mean_observed":m(obs) if obs else None,"low":sum(obs)/n,"high":(sum(obs)+168*nmiss)/n,"complete":not nmiss})
    def summarize(rows):
        cell={}
        for key in cells:
            rr=[r for r in rows if (r["sex"],r["housing"],r["food"])==key]
            if not rr:return None
            cell[key]={"n_cages":len(rr),"n_animals":sum(r["n_ind"] for r in rr),"n_missing":sum(r["n_missing"] for r in rr),"observed":m(r["mean_observed"] for r in rr),"low":m(r["low"] for r in rr),"high":m(r["high"] for r in rr)}
        # linear contrasts, exact interval bounds given independent missing
        # row durations and linear cell means (not sampling intervals).
        def contrast(terms):
            p=sum(a*cell[key]["observed"] for key,a in terms)
            lo=sum(a*cell[key]["low" if a>0 else "high"] for key,a in terms)
            hi=sum(a*cell[key]["high" if a>0 else "low"] for key,a in terms)
            return {"point_observed_hours_per_week":p,"missing_bounds":[lo,hi]}
        sexes={}
        for s in ("F","M"):
            single=[((s,"single","IF"),1),((s,"single","AL"),-1)]
            huddle=[((s,"huddling","IF"),1),((s,"huddling","AL"),-1)]
            interaction=single+[(k,-v) for k,v in huddle]
            sexes[s]={"fast_effect_single":contrast(single),"fast_effect_huddle":contrast(huddle),"huddling_reduction_of_fast_effect":contrast(interaction)}
        res={"cells":{"|".join(k):v for k,v in cell.items()},"sexes":sexes}
        res["equal_sex"]={k:{"point_observed_hours_per_week":m(v[k]["point_observed_hours_per_week"] for v in sexes.values()),"missing_bounds":[m(v[k]["missing_bounds"][i] for v in sexes.values()) for i in (0,1)]} for k in sexes["F"]}
        return res
    observed=summarize(out);complete=summarize([r for r in out if r["complete"]])
    return {"window":name,"weeks":windows,"n_complete_cages":sum(r["complete"] for r in out),"n_missing":sum(r["n_missing"] for r in out),"all_cages":observed,"complete_cages":complete,"cages":out}
windows=[("late_common_6_8",{"F":[6,7,8],"M":[6,7,8]}),("all_common_1_8",{"F":list(range(1,9)),"M":list(range(1,9))}),("last_three_source_labels",{"F":[6,7,8],"M":[8,9,10]}),("early_common_1_4",{"F":[1,2,3,4],"M":[1,2,3,4]})]
results=[calc(*x) for x in windows]
report={"scope":"Descriptive cage-level contrast of within-2018 factorial food and housing intervention. Positive difference-in-differences means fasting effect smaller in huddled cages. No inferential CI, no 2019 replication. Missing-data bounds only; nest-temperature-derived torpor hours do not equal individual core-temperature or metabolic energy. Equal cage and sex weights. All 56 roster animals included in interval bounds. Source animal count 83 vs paper 80 unresolved in 2019; 2018 roster matches reported 56. Original primary time window common weeks 6-8 selected without outcome values.","source":"10.6084/m9.figshare.31429901.v1","sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"n_source_rows":len(raw),"n_animal_years":len(base),"n_2018_animals":56,"n_cages":32,"n_huddle_cages":8,"n_single_cages":24,"n_2019_animals":27,"n_paper_2019":24,"results":[{k:v for k,v in r.items() if k!="cages"} for r in results]}
out=pathlib.Path("build");out.mkdir(exist_ok=True)
(out/"receipt.json").write_text(json.dumps(report,indent=2))
with (out/"primary_cages.csv").open("w",newline="",encoding="utf8") as f:
    z=csv.DictWriter(f,fieldnames=list(results[0]["cages"][0]));z.writeheader();z.writerows(results[0]["cages"])
print("RECEIPT "+json.dumps(report))
