"""Cage-level energetic comparison in the original 2018-19 full factorial.
Primary: paired pre/post DLW TEE on exact workbook-confirmed values; separate
pre-hibernation torpor and body-mass observations. Pre/post DLW are daily
rates at two windows, NOT total energy during hibernation. No inferential
equivalence test; leave-one-cage-out descriptive influence only.
"""
import csv, collections as C, pathlib, hashlib, json, statistics as st, math
import openpyxl
def pin(glob,h):
    p=next(pathlib.Path("input").glob(glob));assert hashlib.sha256(p.read_bytes()).hexdigest()==h;return p
p=pin("62220371_*","168f8b5267abaf4de1e2625c3396d9e49cbeff17ed7af21786c6451b2a17aa5d")
q=pin("62220368_*","9c8b8aa62d31a82a3bfe9832d2137513c1d9bf582f095a74acf25dc17ee118d8")
raw=list(csv.DictReader(p.open(encoding="utf-8-sig",newline="")))
assert len(raw)==1246 and len({(r["year"],r["Animal ID"],r["Time"]) for r in raw})==1246
def num(x):
    if x in ("","NA","NaN",None):return None
    v=float(x);assert math.isfinite(v);return v
def close(a,b):
    return a is not None and b is not None and abs(a-b)<=max(1e-6,abs(a)*1e-8)
def mean(x):return st.mean(x)
base=[r for r in raw if r["year"]=="2018-19" and r["Time"]=="0"]
roster={r["Animal ID"]:r for r in base}
assert len(base)==len(roster)==56
cages=C.defaultdict(list)
for id,r in roster.items():cages[r["Interaction"]].append(id)
assert len(cages)==32
idx={(r["Animal ID"],r["Time"]):r for r in raw if r["year"]=="2018-19"}
assert all(r["year"]=="2018-19" for r in raw if num(r["TEE"]) is not None)
# Audit workbook Final Results, not alternative imputed/quality columns.
w=openpyxl.load_workbook(q,read_only=True,data_only=True)
sh=w["Final Results"];sh.reset_dimensions();rr=list(sh.values)
header=rr[5]
assert [header[i] for i in [3,4,5,6,14,15,22]]==["ID","Season","group","Treatement","FFM (g)","FM (g)","TEE (KJ)"]
book=C.defaultdict(list)
for i,r in enumerate(rr[6:],7):
    if len(r)<25 or not isinstance(r[3],(int,float)) or not r[4]:continue
    season=str(r[4]).lower().replace(" ","")
    assert season in ("prehib","posthib"),(i,season)
    book[str(int(r[3])),season].append({"row":i,"group":r[5],"food":r[6],"TEE":num(r[22]),"FFM":num(r[14]),"FM":num(r[15]),"alt_TEE":num(r[23]),"quality":r[24],"method":r[1]})
# Check dating evidence without guessing which paper label is correct.
day=w["Estimation BM Day 4"];day.reset_dimensions();dates=list(day.values);w.close()
dated=[]
for r in dates[1:]:
    if len(r)>7 and isinstance(r[0],(float,int)) and hasattr(r[7],"year"):
        dated.append({"id":str(int(r[0])),"date":r[7].isoformat(),"year":r[7].year})
date_counts=dict(C.Counter(x["year"] for x in dated))
matches={};audit=[]
for id,b in sorted(roster.items()):
    for phase,t in [("prehib","8" if b["Sex"]=="F" else "10"),("posthib","hib-post")]:
        r=idx[id,t]
        candidates=book[id,phase]
        # Verify treatment and group code from author workbook. Single vs
        # shared cage label without year suffix; compare case-insensitively.
        expected="single" if b["Group"]=="single" else b["Interaction"].split("-")[0].lower()
        candidates=[z for z in candidates if str(z["food"]).upper()==b["Treatment"] and str(z["group"]).lower()==expected]
        for k in ["TEE","FM","FFM"]:
            v=num(r[k]);hit=[z for z in candidates if close(v,z[k])]
            status="CSV_MISSING" if v is None else "PRIMARY_MATCH" if len(hit)==1 else "AMBIGUOUS_MATCH" if len(hit)>1 else "PRIMARY_UNMATCHED"
            matches[id,phase,k]=(v,status)
            audit.append({"id":id,"phase":phase,"field":k,"status":status,"csv":v,"n_workbook_candidates":len(candidates),"matched_rows":[z["row"] for z in hit],"matched_quality":[z["quality"] for z in hit],"alternative_match":k=="TEE" and any(close(v,z["alt_TEE"]) for z in candidates)})
def value(id,phase,k,strict):
    v,status=matches[id,phase,k]
    return v if (not strict or status=="PRIMARY_MATCH") else None
def tpre(id):return "8" if roster[id]["Sex"]=="F" else "10"
def make_values(strict):
    rr=[]
    for id,b in roster.items():
        pre=idx[id,tpre(id)];post=idx[id,"hib-post"]
        v={"id":id,"cage":b["Interaction"],"sex":b["Sex"],"food":b["Treatment"],"housing":b["Group"]}
        a,z=num(pre["body_mass"]),num(post["body_mass"])
        assert a is not None and a>0 and z is not None and z>0
        v.update(pre_mass=a,post_mass=z,mass_change=z-a,mass_retention=100*z/a,
                 pre_growth=a-num(b["body_mass"]),
                 torpor_week6_8=mean(num(idx[id,str(t)]["tot.tolen"]) for t in (6,7,8)))
        for k in ["TEE","FM","FFM"]:
            a1,b1=value(id,"prehib",k,strict),value(id,"posthib",k,strict)
            if a1 is None or b1 is None:
                v["pre_"+k]=v["post_"+k]=v["change_"+k]=None
            else:
                assert a1>0 and b1>0
                v.update({"pre_"+k:a1,"post_"+k:b1,"change_"+k:b1-a1})
        # Use measured body mass at corresponding source label as sensitivity,
        # not true time-aligned DLW average or a causal mediator adjustment.
        v["pre_TEE_mass075"]=None if v["pre_TEE"] is None else v["pre_TEE"]/a**.75
        v["post_TEE_mass075"]=None if v["post_TEE"] is None else v["post_TEE"]/z**.75
        rr.append(v)
    return rr
fields=["pre_TEE","post_TEE","change_TEE","pre_TEE_mass075","post_TEE_mass075","pre_mass","post_mass","mass_change","mass_retention","pre_growth","torpor_week6_8","pre_FM","post_FM","change_FM","pre_FFM","post_FFM","change_FFM"]
def evaluate(rr):
    # Separate matched endpoints per outcome; cage values average animals
    # with data. No missing-energy bounds because there is no justified bound.
    result={}
    for field in fields:
        cage=[]
        for cid,ids in sorted(cages.items()):
            xs=[r for r in rr if r["cage"]==cid and r[field] is not None]
            if not xs:continue
            a=xs[0]
            cage.append({"cage":cid,"sex":a["sex"],"food":a["food"],"housing":a["housing"],"n":len(xs),"full":len(ids),"mean":mean(r[field] for r in xs)})
        def summarize(c):
            cell=C.defaultdict(list)
            for r in c:cell[r["sex"],r["food"],r["housing"]].append(r)
            if len(cell)!=8:return None
            m={k:mean(r["mean"] for r in v) for k,v in cell.items()}
            # housing contrasts within sex and food; equal four-stratum means
            strata=[{"sex":s,"food":t,"single":m[s,t,"single"],"huddling":m[s,t,"huddling"],
                     "huddling_minus_single":m[s,t,"huddling"]-m[s,t,"single"]} for s in ("F","M") for t in ("AL","IF")]
            single=mean(r["single"] for r in strata);group=mean(r["huddling"] for r in strata)
            return {"n_cages":len(c),"n_animals":sum(r["n"] for r in c),"single_mean":single,"huddling_mean":group,"delta":group-single,
                    "strata":strata,"cell_support":{"|".join(k):{"cages":len(v),"animals":sum(r["n"] for r in v)} for k,v in cell.items()},
                    "percent_change":100*(group/single-1) if single>0 and group>=0 and field not in ("mass_change","change_TEE","change_FM","change_FFM") else None}
        m=summarize(cage)
        if m:
            loo=[summarize([r for r in cage if r["cage"]!=x["cage"]]) for x in cage]
            v=[r["delta"] for r in loo if r]
            m["loo_delta_range"]=[min(v),max(v)] if v else None
            m["n_loo"]=len(v)
        result[field]={"all_observed_cages":m,"complete_cages":summarize([r for r in cage if r["n"]==r["full"]])}
    return result
strict=make_values(True);literal=make_values(False)
# Matched TEE roster's torpor and mass outcomes, separate from full 56.
matched=[r for r in strict if r["pre_TEE"] is not None]
matched_summary=evaluate(matched)
# Respiratory chamber summaries: exact within-cage repeated values, one
# measured grouped cage per sex x diet. Aggregate chamber rate divided by
# cage size only as explicit scaling sensitivity; no claim of confirmed units.
respiro=[]
for cid,ids in sorted(cages.items()):
    b=roster[ids[0]]
    for phase in ["hib-part1","hib-part2","hib-full"]:
        rs=[idx[i,phase] for i in ids]
        fields2=["minTMR","maxEMR","meanTMR","meanEMR","totMR"]
        observed=[r for r in rs if num(r["minTMR"]) is not None]
        if not observed:continue
        assert len(observed)==len(ids)
        m={}
        for k in fields2:
            z=[num(r[k]) for r in observed]
            assert all(v is not None for v in z) and len(set(z))==1,(cid,phase,k,z)
            m[k]=z[0]
        respiro.append({"cage":cid,"sex":b["Sex"],"food":b["Treatment"],"housing":b["Group"],"phase":phase,"n":len(ids),**m})
assert len(respiro)==36 and len({r["cage"] for r in respiro})==12
resp=[]
for phase in ["hib-part1","hib-part2","hib-full"]:
    rr=[r for r in respiro if r["phase"]==phase]
    for s in ("F","M"):
        for t in ("AL","IF"):
            a=[r for r in rr if r["sex"]==s and r["food"]==t and r["housing"]=="single"]
            b=[r for r in rr if r["sex"]==s and r["food"]==t and r["housing"]=="huddling"]
            assert len(a)==2 and len(b)==1
            resp.append({"phase":phase,"sex":s,"food":t,"n_single_cages":2,"n_grouped_cages":1,
                         "ratio_group_raw_to_single":{k:b[0][k]/mean(r[k] for r in a) for k in ["minTMR","maxEMR","meanTMR","meanEMR","totMR"]},
                         "ratio_if_chamber_total_divided_by_4":{k:b[0][k]/4/mean(r[k] for r in a) for k in ["minTMR","maxEMR","meanTMR","meanEMR","totMR"]}})
report={"scope":"Exploratory cage-weighted contrasts from published 2018-19 source labels; pre/post DLW rates and paired mass endpoints are separate. Workbook primary matches only, no filling rejected TEE/FM entries. Phase differences are paired within individual then cage mean; equal sex-food stratum weighting. No equivalence or causal mediation. Nest-temperature torpor is not individual metabolism. Whole winter respirometry has only 12 cages, grouped summaries repeated across four individuals; chamber scaling sensitivity only, not verified units.",
"source":{"doi":"10.1016/j.isci.2026.116211","data":"10.6084/m9.figshare.31429901.v1","CSV_sha":hashlib.sha256(p.read_bytes()).hexdigest(),"workbook_sha":hashlib.sha256(q.read_bytes()).hexdigest()},
"audit":{"n_animals":56,"n_cages":32,"workbook_date_year_counts":date_counts,"n_workbook_dates_matching_roster":sum(x["id"] in roster for x in dated),"n_workbook_key_records":sum(map(len,book.values())),"matches":dict(C.Counter("|".join((r["phase"],r["field"],r["status"])) for r in audit)),"nonmatching_nonmissing":[r for r in audit if r["status"] not in ("CSV_MISSING","PRIMARY_MATCH")],"n_TEE_paired_strict":len(matched),"n_TEE_paired_literal":sum(r["pre_TEE"] is not None for r in literal)},
"strict":evaluate(strict),"literal_CSV_sensitivity":evaluate(literal),"strict_TEE_roster":matched_summary,"respiratory_scaling_sensitivity":resp}
out=pathlib.Path("build");out.mkdir(exist_ok=True)
(out/"receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=True))
# Print summary with full support and selected sensitivity results; archive full receipt.
compact={**report,"strict_TEE_roster":{k:matched_summary[k] for k in ["pre_mass","post_mass","mass_change","torpor_week6_8"]},"literal_CSV_sensitivity":{k:v for k,v in report["literal_CSV_sensitivity"].items() if k in ["pre_TEE","post_TEE","change_TEE","change_FM","change_FFM"]}}
print("RECEIPT "+json.dumps(compact,ensure_ascii=True))
