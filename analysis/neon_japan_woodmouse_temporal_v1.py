"""Original-source audit and predeclared temporal prediction, Fujii & Sato.
No inference of biomass, seed tissue, natural availability or individual switching.
"""
import csv,json,pathlib,collections,statistics as st,math,re,hashlib
import openpyxl
root=pathlib.Path("input");out=pathlib.Path("build");out.mkdir(exist_ok=True)
def load(name,digest):
 p=root/name; assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
 w=openpyxl.load_workbook(p,read_only=True,data_only=True);s=w.active;s.reset_dimensions();a=list(s.values);w.close();return a
f=load("fujii_s5.xlsx","f996e590f5009a7ff2ede8d6d3896caae70e1e28f054cf94db5fe05aeb1a9a2a")
s=load("sato_si8.xlsx","830e2df98b43a80293f6c9cd349eb7b715c5c26790eaf482a396018b03a3aeae")
f4=load("fujii_s4.xlsx","e3f1bb9b68a780ad9e06100f2f80e2cb3c06e507f9e0ba950d51b538ade7c7f5")
def season(m):return "spring" if 3<=m<=5 else "summer" if 6<=m<=8 else "autumn" if 9<=m<=11 else "winter"
def normalize(c):
 z=sum(c.values());assert z>0;return {k:v/z for k,v in c.items()}
def centroid(profs):
 assert profs;c=collections.Counter()
 for p in profs:
  for k,v in p.items():c[k]+=v/len(profs)
 return dict(c)
def tv(a,b):return .5*sum(abs(a.get(k,0)-b.get(k,0)) for k in a.keys()|b.keys())
def core_metrics(train,test,k=4):
 core=sorted(train,key=lambda x:(-train[x],x))[:k]
 top_test=sorted(test,key=lambda x:(-test[x],x))[:k]
 return {"training_top":core,"training_mass":sum(train[x] for x in core),"test_mass":sum(test.get(x,0) for x in core),"top_overlap":len(set(core)&set(top_test)),"test_top":top_test}
# All samples are specimen-level profiles, not longitudinal individuals.
# For Fujii: exact source 201 ASVs; use published local/NCBI identity and named exclusions.
# Identity threshold 98%; exclude source's explicit bait and alpine taxa.
h=f[3]; cols=[i for i,x in enumerate(h) if isinstance(x,str) and re.fullmatch(r"\d{4}_[A-Za-z]+\d+",x)]
keys=[h[i] for i in cols];assert len(keys)==len(set(keys))==100,(len(keys),keys)
fkeys={r[1] for r in f4 if len(r)>1 and isinstance(r[1],str) and re.fullmatch(r"\d{4}_[A-Za-z]+\d+",r[1])}
assert set(keys)<=fkeys
meta={k:(2000+int(k[:2]),int(k[2:4])) for k in keys}
assert collections.Counter(season(m) for y,m in meta.values())=={"spring":22,"summer":35,"autumn":32,"winter":11}
rows=[r for r in f if len(r)>1 and isinstance(r[1],str) and re.fullmatch(r"rbcL_\d+",r[1])]
assert len(rows)==len({r[1] for r in rows})==201
def identity(v):
 if isinstance(v,(float,int)):return float(v) if v<=1 else float(v)/100
 if isinstance(v,str):
  try:return float(v.strip().strip("%"))/(100 if "%" in v or float(v.strip().strip("%"))>1 else 1)
  except ValueError:return None
 return None
audit=[];tot={k:0 for k in keys};prof={k:collections.Counter() for k in keys};asv={k:collections.Counter() for k in keys}
def excluded(label,details):
 q=(str(label)+" "+str(details)).casefold()
 return any(x in q for x in ["hordeum vulgare","juglans regia","gentiana nipponica","sieversia pentapetala"]) or str(label).casefold().startswith("vaccinium")
for r in rows:
 name=r[1];loc,ext=identity(r[7]),identity(r[10])
 if loc is not None and loc>=.98:label,details,method=r[4],r[5],"local"
 elif ext is not None and ext>=.98:label,details,method=r[8],r[9],"ncbi"
 else:label,details,method=None,None,"low_identity"
 keep=bool(label) and not excluded(label,details)
 audit.append({"asv":name,"local_label":r[4],"local_identity":loc,"ncbi_label":r[8],"ncbi_identity":ext,"chosen":label,"method":method,"keep":keep})
 for i,k in zip(cols,keys):
  v=r[i];assert isinstance(v,(int,float)) and v>=0 and int(v)==v,(name,k,v)
  tot[k]+=int(v)
  if keep and v:prof[k][str(label).strip()]+=int(v);asv[k][name]+=int(v)
assert set(tot.values())=={1000},collections.Counter(tot.values())
retained=sum(x["keep"] for x in audit); taxa=len({str(x["chosen"]).strip() for x in audit if x["keep"]})
report={"scope":"Exploratory temporal transfer of processed plant DNA profiles; markers differ, do not pool studies.","fujii":{"all_asvs":len(rows),"sample_count":len(keys),"kept_asvs":retained,"taxa":taxa,"exclusions":[x for x in audit if not x["keep"]],"year_month_counts":{f"{y}-{m:02}":n for (y,m),n in sorted(collections.Counter(meta.values()).items())},"postfilter_zero_samples":[k for k in keys if not prof[k]],"status":"AUDIT_ONLY","results":[]},"sato":{}}
# No main outcome if exact reported retained 192 ASVs and 72 taxa not reproduced.
if retained==192 and taxa==72 and all(prof[k] for k in keys):
 ff=report["fujii"];ff["status"]="GO"
 for rep,profiles in [("taxon_RRA",prof),("ASV_RRA",asv),("taxon_incidence_normalized",{k:{t:1 for t in v} for k,v in prof.items()})]:
  p={k:normalize(c) for k,c in profiles.items()}
  # fixed 2013/2014 held-year, >=3 samples in each year/season, >=3 matched seasons
  years=[2013,2014]; seasons=["spring","summer","autumn","winter"]
  groups={(y,z):[k for k in keys if meta[k][0]==y and season(meta[k][1])==z] for y in years for z in seasons}
  common=[z for z in seasons if min(len(groups[y,z]) for y in years)>=3]
  entry={"representation":rep,"support":{f"{y}_{z}":len(v) for (y,z),v in groups.items()},"common_seasons":common}
  if len(common)<3:entry["status"]="INSUFFICIENT_SUPPORT"
  else:
   entry["status"]="GO";folds=[]
   for train,test in [(2013,2014),(2014,2013)]:
    cp={z:centroid([p[k] for k in groups[train,z]]) for z in common};base=centroid(list(cp.values()))
    for z in common:
     t=centroid([p[k] for k in groups[test,z]])
     folds.append({"train_year":train,"test_year":test,"season":z,"n":len(groups[test,z]),"constant_TV":tv(t,base),"season_TV":tv(t,cp[z]),"core":core_metrics(base,t)})
   entry.update(folds=folds,mean_constant_TV=st.mean(x["constant_TV"] for x in folds),mean_season_TV=st.mean(x["season_TV"] for x in folds),mean_test_core_mass=st.mean(x["core"]["test_mass"] for x in folds),core_mass_range=[min(x["core"]["test_mass"] for x in folds),max(x["core"]["test_mass"] for x in folds)])
  ff["results"].append(entry)
# Sato table: literal sample IDs, month headers. Use all identified order/family/genus rows
# except author-excluded unassigned order and Avena. Verify each row total.
scols=[i for i,x in enumerate(s[2]) if isinstance(x,str) and re.fullmatch(r"ID#\d+",x)]
skeys=[s[2][i] for i in scols];assert len(skeys)==len(set(skeys))==12
months={};month=None
for i in scols:
 if s[1][i] is not None:month=s[1][i]
 months[s[2][i]]=month
sp={k:collections.Counter() for k in skeys};sr=[];totals={k:0 for k in skeys}
for row in s[3:]:
 if len(row)<16 or not all(isinstance(row[i],(int,float)) for i in scols) or not isinstance(row[0],str):continue
 if row[0].strip().lower() in ("total","sum","grand total"):continue
 if not all(isinstance(row[i],str) for i in [0,1,2]):continue
 a,b,c=row[:3]
 vals=[int(row[i]) for i in scols]
 assert all(v>=0 and row[i]==v for i,v in zip(scols,vals))
 assert isinstance(row[15],(int,float)) and sum(vals)==row[15],(row[:3],sum(vals),row[15])
 keep=a.casefold()!="unassigned" and not c.casefold().startswith("avena")
 sr.append({"order":a,"family":b,"genus":c,"keep":keep,"reads":sum(vals)})
 for k,v in zip(skeys,vals):
  totals[k]+=v
  if keep and v:sp[k][b if b.casefold()!="unassigned" else a+"__unassigned_family"]+=v
r=report["sato"]={"sample_count":len(skeys),"month_counts":dict(collections.Counter(months.values())),"row_count":len(sr),"raw_read_totals":totals,"excluded":[x for x in sr if not x["keep"]],"zero_samples":[k for k,v in sp.items() if not v],"status":"AUDIT_ONLY"}
# Source reported 63 OTUs and 6000 reads; no outcome if table differs.
if len(sr)==63 and set(totals.values())=={6000} and all(sp[k] for k in skeys):
 r["status"]="GO"
 p={k:normalize(v) for k,v in sp.items()};q={z:centroid([p[k] for k in skeys if months[k] in mm]) for z,mm in [("spring",["March","April","May","June"]),("summer",["July","August"])]}
 r["family_profiles"]=q;r["season_TV"]=tv(q["spring"],q["summer"]);r["cross_phase_core"]={z:core_metrics(q[z],q[other]) for z,other in [("spring","summer"),("summer","spring")]}
# Audit outputs keep source taxon labels and exact sample-year support, independent of pass/fail.
(out/"receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
with (out/"fujii_asv_audit.csv").open("w",newline="") as z:
 w=csv.DictWriter(z,fieldnames=list(audit[0]));w.writeheader();w.writerows(audit)
with (out/"fujii_profiles.csv").open("w",newline="") as z:
 w=csv.writer(z);w.writerow(["sample","year","month","taxon","reads"])
 for k,v in prof.items():
  for t,n in v.items():w.writerow([k,*meta[k],t,n])
print(json.dumps(report,indent=2,ensure_ascii=False))
