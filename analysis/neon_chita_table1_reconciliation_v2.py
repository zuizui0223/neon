"""Table 1 reconciliation and within-2014 held-month transfer, NOT independent-year confirmation."""
import pathlib,xml.etree.ElementTree as ET,hashlib,re,collections,statistics as st,json,csv
import openpyxl
out=pathlib.Path("build");out.mkdir(exist_ok=True)
xml=pathlib.Path("reconciliation/fujii.xml");p=pathlib.Path("source/fujii_s5.xlsx")
assert hashlib.sha256(xml.read_bytes()).hexdigest()=="f7100dd5a006444baa8c392ea1694e5041cacc3eb2b0e0c0073c606d5af525d6"
assert hashlib.sha256(p.read_bytes()).hexdigest()=="f996e590f5009a7ff2ede8d6d3896caae70e1e28f054cf94db5fe05aeb1a9a2a"
def label(s):
    # Only normalize whitespace and documented footnote marks, never guess taxonomic synonyms.
    return re.sub(r"\s+\d+\)$|\*+$",""," ".join(str(s).split())).strip()
def season(m):return "spring" if 3<=m<=5 else "summer" if 6<=m<=8 else "autumn" if 9<=m<=11 else "winter"
seasons=["spring","summer","autumn","winter"]
ns=dict(zip(seasons,[22,35,32,11]))
d=ET.fromstring(xml.read_bytes())
t=next(x for x in d.findall(".//table-wrap") if x.findtext("label")=="Table 1")
raw=[[" ".join("".join(c.itertext()).split()) for c in tr if c.tag in ("td","th")] for tr in t.findall(".//tr")][3:]
assert len(raw)==72 and all(len(r)==11 for r in raw)
tab={label(r[1]):[int(re.match(r"\d+",v).group()) for v in r[6:]] for r in raw}
assert len(tab)==72 and all(sum(v[:4])==v[4] for v in tab.values())
assert all(v[i]<=ns[s] for v in tab.values() for i,s in enumerate(seasons))
def norm(p):
    z=sum(p.values());assert z>0;return {k:v/z for k,v in p.items()}
def mean(ps):
    c=collections.Counter()
    for p in ps:
        for k,v in p.items():c[k]+=v/len(ps)
    return dict(c)
def tv(a,b):return .5*sum(abs(a.get(k,0)-b.get(k,0)) for k in a.keys()|b.keys())
def core(a,b):
    c=sorted(a,key=lambda k:(-a[k],k))[:4]
    e=sorted(b,key=lambda k:(-b[k],k))[:4]
    return {"train_top":c,"test_top":e,"overlap":len(set(c)&set(e)),"train_mass":sum(a[k] for k in c),"test_mass":sum(b.get(k,0) for k in c)}
# Independent reproduction of published aggregate table: prevalence-normalized
# detection mass, NOT per-sample composition or RRA.
agg={s:norm({k:v[i]/ns[s] for k,v in tab.items()}) for i,s in enumerate(seasons)}
agg_rows=[]
for s in seasons:
    base=mean([agg[z] for z in seasons if z!=s]);test=agg[s]
    agg_rows.append({"held_season":s,"TV":tv(base,test),**core(base,test)})
report={"scope":"Published Chita seasonal detection table and exploratory within-year transfer; no cross-marker pooling or inference of seed tissue","published_aggregate":{"n_taxa":len(tab),"n_samples":sum(ns.values()),"folds":agg_rows,"mean_TV":st.mean(x["TV"] for x in agg_rows),"mean_held_core_mass":st.mean(x["test_mass"] for x in agg_rows)}}
w=openpyxl.load_workbook(p,read_only=True,data_only=True);sh=w.active;sh.reset_dimensions();r=list(sh.values);w.close()
cols=[i for i,x in enumerate(r[3]) if isinstance(x,str) and re.fullmatch(r"\d{4}_[A-Za-z]+\d+",x)]
keys=[r[3][i] for i in cols];assert len(keys)==len(set(keys))==100
meta={k:(2000+int(k[:2]),int(k[2:4])) for k in keys}
rows=[x for x in r if len(x)>1 and isinstance(x[1],str) and re.fullmatch(r"rbcL_\d+",x[1])]
assert len(rows)==201
def identity(v):
    if isinstance(v,(int,float)):return v if v<=1 else v/100
    try:
        s=str(v).strip();q=float(s.rstrip("%"));return q/100 if "%" in s or q>1 else q
    except ValueError:return -1
profiles={k:collections.Counter() for k in keys};asvs={k:collections.Counter() for k in keys}
retained=[];alltot=collections.Counter();unresolved=[]
for x in rows:
    loc,ext=identity(x[7]),identity(x[10])
    a=label(x[4]) if loc>=.98 else label(x[8]) if ext>=.98 else None
    keep=a in tab
    if keep:retained.append(x[1])
    elif a:unresolved.append({"asv":x[1],"label":a})
    for i,k in zip(cols,keys):
        v=x[i];assert isinstance(v,(int,float)) and v>=0 and int(v)==v
        alltot[k]+=int(v)
        if keep and v:profiles[k][a]+=int(v);asvs[k][x[1]]+=int(v)
assert set(alltot.values())=={1000}
# Explicit author-published taxon whitelist (NOT an inferred ASV count).
# Every season-by-taxon marginal must agree exactly; 192-ASV prose discrepancy stays open.
obs={t:[sum(t in profiles[k] for k in keys if season(meta[k][1])==s) for s in seasons] for t in tab}
diff=[{"taxon":k,"source":v[:4],"reconstructed":obs[k]} for k,v in tab.items() if v[:4]!=obs[k]]
a=report["sample_reconciliation"]={"retained_asvs":len(retained),"published_prose_asvs":192,"observed_taxa":len({t for v in profiles.values() for t in v}),"n_cells_checked":288,"mismatches":diff,"n_unmatched_eligible_asvs":len(unresolved),"excluded_eligible_labels":collections.Counter(x["label"] for x in unresolved),"empty_samples":[k for k,v in profiles.items() if not v],"status":"STOP" if diff or any(not v for v in profiles.values()) else "TABLE1_MATCH","held_year_support":"2013 lacks >=3 observations in at least three common seasons; previous gate preserved"}
# New within-2014 holdout: fixed three seasons with two collection months each, >=3 samples in each.
groups={(s,m):[k for k in keys if meta[k]==(2014,m)] for s,ms in [("spring",[3,5]),("summer",[6,7]),("autumn",[9,10])] for m in ms}
a["within_2014_support"]={str(m):len(v) for (s,m),v in groups.items()}
a["results"]=[]
if a["status"]=="TABLE1_MATCH" and all(len(v)>=3 for v in groups.values()):
    for rep,pr in [("taxon_RRA",profiles),("taxon_incidence",{k:{t:1 for t in v} for k,v in profiles.items()}),("ASV_RRA",asvs)]:
        cp={k:norm(v) for k,v in pr.items()}
        mp={m:mean([cp[k] for k in v]) for (s,m),v in groups.items()}
        folds=[]
        for s,ms in [("spring",[3,5]),("summer",[6,7]),("autumn",[9,10])]:
            for m in ms:
                same=mp[next(x for x in ms if x!=m)]
                # other-month constant baseline: equal-season, equal-month within season
                b=mean([mean([mp[x] for x in mm if x!=m]) for mm in [[3,5],[6,7],[9,10]]])
                folds.append({"month":m,"n":len(groups[s,m]),"constant_TV":tv(b,mp[m]),"season_TV":tv(same,mp[m]),"core":core(b,mp[m])})
        a["results"].append({"representation":rep,"folds":folds,"mean_constant_TV":st.mean(x["constant_TV"] for x in folds),"mean_season_TV":st.mean(x["season_TV"] for x in folds),"mean_core_mass":st.mean(x["core"]["test_mass"] for x in folds)})
(out/"receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
print(json.dumps(report,indent=2,ensure_ascii=False))
