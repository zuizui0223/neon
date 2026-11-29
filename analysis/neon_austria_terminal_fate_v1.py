"""Exploratory annual matched-method natural-seed comparison; not a seasonal test.
Source: Sachser et al 2025, 10.1098/rsbl.2024.0586.
Input: checksum-verified supplement table audit of collection 7590246.
No individual- or plot-level inference from published aggregate fates.
"""
import csv,json,pathlib,collections,math
root=pathlib.Path("input")
out=pathlib.Path("build");out.mkdir(exist_ok=True)
def read(s):
    paths=list(root.glob(s));assert len(paths)==1,paths
    return list(csv.DictReader(paths[0].open(encoding="utf8",newline="")))
seed=read("*_si_002_table1.csv")
trap=read("*_si_003_table1.csv")
fate=read("*_si_005_table1.csv")
lab=read("*_si_007_table1.csv")
assert len(seed)==12 and len(trap)==71 and len(fate)==32 and len(lab)==12
trials=["2012/13","2018/19","2019/20","2020/21"]
trapgroups=collections.defaultdict(list)
for r in trap:
    trapgroups[r["TRIAL"],r["SITE"],r["DATE"]].append(r)
assert all(len({r["TAXON"] for r in rows})==len(rows) and 0<=sum(int(r["N"]) for r in rows)<=50 for rows in trapgroups.values())
labdata=collections.defaultdict(list);yr=None
for r in lab:
    if r["Trial"].strip():yr=r["Trial"].replace(" ","")
    values=list(r.values())
    counts=list(map(int,values[2:5]));total=int(values[5]);assert sum(counts)==total
    labdata[yr].append(total)
records={}
for trial in trials:
    a=[r for r in fate if r["TRIAL"]==trial]
    assert len(a)==8
    fs={(r["FATE"],r["INEXSITU"]):int(r["N"]) for r in a}
    assert set(fs)=={(x,y) for x in ("germinated","intact","missing","predated") for y in ("ex","in")}
    ns={int(r["NTOTAL"]) for r in a};assert len(ns)==1
    n=ns.pop();assert sum(fs.values())==n and all(x>=0 for x in fs.values())
    keys=[k for k in trapgroups if k[0]==trial]
    sites={k[1] for k in keys}
    assert len(sites)==2
    assert all(sum(k[1]==site for k in keys)==(3 if trial=="2012/13" else 5) for site in sites)
    counts=sum(int(r["N"]) for k in keys for r in trapgroups[k]);nights=50*len(keys)
    catch=counts/nights
    s={r["Species"]:float(r["mean"]) for r in seed if r["Year"]==trial[:4]}
    assert set(s)=={"B","S","F"}
    g=sum(fs["germinated",x] for x in ("ex","in"));p=sum(fs["predated",x] for x in ("ex","in"))
    m=sum(fs["missing",x] for x in ("ex","in"));ex=sum(fs[k,"ex"] for k in ("germinated","intact","missing","predated"))
    alive=n-p-m
    # Ex-site recorded even if final fate missing. In-site missing may have moved.
    r={"N":n,"seed_rain_beech":s["B"],"seed_rain_three_species":sum(s.values()),"capture_records":counts,"trap_nights":nights,"catch_fraction":catch,
       "beech_per_unit_catch_index":s["B"]/catch,"three_species_per_unit_catch_index":sum(s.values())/catch,
       "fates":{"_".join(k):v for k,v in fs.items()},"recorded_ex":ex,"germinated":g,"predated":p,"missing":m,"intact_or_germinated":alive,
       "confirmed_ex_germinated":fs["germinated","ex"],
       "germination_lab_pct":sum(labdata[trial])/len(labdata[trial]) if trial in labdata else None,
       "bounds":{"movement":[ex/n,(ex+fs["missing","in"])/n],"germination":[g/n,(g+m)/n],"predation":[p/n,(p+m)/n],"intact_or_germinated":[alive/n,(alive+m)/n],"moved_and_germinated":[fs["germinated","ex"]/n,(fs["germinated","ex"]+m)/n]}}
    records[trial]=r
assert sum(r["N"] for r in records.values())==639
assert sum(r["N"]-r["missing"] for r in records.values())==536
assert all(r["confirmed_ex_germinated"]==0 for r in records.values())
assert [round(records[t]["catch_fraction"]*100,1) for t in trials]==[38.3,8.8,36.6,11.8]
a=records["2018/19"];b=records["2020/21"]
def change(key):return 100*(b[key]/b["N"]-a[key]/a["N"])
def bounds(key):return [100*(b["bounds"][key][0]-a["bounds"][key][1]),100*(b["bounds"][key][1]-a["bounds"][key][0])]
report={"status":"EXPLORATORY_MATCHED_METHOD_NATURAL_SEED_AGGREGATE","trials":records,
"contrast":"2020/21 minus 2018/19; exclude 2012 pilot (different tagging and final ascertainment) and 2019 sterilized commercial seeds; no p-value; single landscape, two years; ex status does not prove rodent agency",
"seed_rain_beech_ratio":b["seed_rain_beech"]/a["seed_rain_beech"],"beech_per_catch_index_ratio":b["beech_per_unit_catch_index"]/a["beech_per_unit_catch_index"],"three_species_per_catch_index_ratio":b["three_species_per_unit_catch_index"]/a["three_species_per_unit_catch_index"],
"changes_pp":{k:{"observed":change(src),"worst_case_bounds":bounds(k)} for k,src in [("movement","recorded_ex"),("germination","germinated"),("predation","predated"),("intact_or_germinated","intact_or_germinated"),("moved_and_germinated","confirmed_ex_germinated")]},
"lab_germination_change_pp":b["germination_lab_pct"]-a["germination_lab_pct"],
"conditional_germination_in_recorded_in_situ":[a["fates"]["germinated_in"]/(a["N"]-a["recorded_ex"]),b["fates"]["germinated_in"]/(b["N"]-b["recorded_ex"])],
"warning":"S2 means 59.2/543 differ from manuscript rounded 65/530; use S2 literal means only. Capture records per scheduled trap-night, not distinct individuals/density. Movement bounds require recorded in-situ known outcomes to be truly in-situ under source classification; no inference of unobserved transient movement or causal benefit. Missing bounds are not sampling intervals."}
(out/"receipt.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
