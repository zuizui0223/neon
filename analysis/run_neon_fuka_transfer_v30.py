"""V30: cross-species seasonal anomaly transfer within Fuka & Orrock's experiment."""
from collections import Counter,defaultdict
from statistics import mean
import csv,hashlib,io,json,math,pathlib,urllib.request
from analysis.audit_neon_seasonal_seed_role_source_v1 import verified_file
ART=23802342
SHA="336aed38a94bdd5fcbb78407650454259d91bf176d0f2ccea277a72d202ef3f0"
SPEC=("Basswood","BlackCherry","SugarMaple","Buckthorn")
SEAS=("Late Summer","Autumn","Winter","Spring","Early Summer")
SITES={"10","11","12","13","14","15","16","2","3","5","6","7","8","9"}
TRT=("Invaded","Removal")
ARMS=("Rodent","Arthropod")
def require(x,m):
    if not x:raise ValueError(m)
def flag(x):
    s=str(x).strip().lower()
    if s in ("0","0.0","no","n","false","f"):return False
    if s in ("1","1.0","yes","y","true","t"):return True
    raise ValueError("unresolved TippedOver code: "+s[:40])
def n(x):
    y=float(x);require(math.isfinite(y) and y>=0 and y==int(y),"invalid integer count")
    return int(y)
def make_data(raw,out):
    rd=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    rows=list(rd)
    require(len(rows)==140 and set(r["Site"] for r in rows)==SITES,"source row or site roster drift")
    require(len(rd.fieldnames)==len(set(rd.fieldnames)) and all(None not in r for r in rows),"source header/width")
    # Structural inventory (does not export end values).
    out["source_design"]={"tipped_labels":dict(Counter(r["TippedOver"] for r in rows)),
      "session_season_pairs":sorted({(r["Session"],r["Season"]) for r in rows}),
      "missing_end_count_by_access":{a:sum(any(r[k+"End"].strip().lower() in ("","na","nan") for k in SPEC) for r in rows if r["Access"]==a) for a in ARMS}}
    require(set((r["Session"],r["Season"]) for r in rows)==set((str(i+1),s) for i,s in enumerate(SEAS)),"calendar session mapping")
    keys=set();treatment={};retained={};lost=Counter()
    for r in rows:
        p,s,t,a=r["Site"],r["Season"],r["Treatment"],r["Access"]
        require(t in TRT and a in ARMS,"literal treatment/access")
        if p in treatment:require(treatment[p]==t,"plot treatment changes")
        treatment[p]=t;k=(p,s,a);require(k not in keys,"duplicate depot");keys.add(k)
        if flag(r["TippedOver"]):
            lost[a]+=1;continue
        retained[k]=r
    require(len(keys)==140 and Counter(treatment.values())==Counter({"Invaded":7,"Removal":7}),"original design roster")
    out["source_design"]["excluded_tipped_by_access"]=dict(lost)
    require(lost==Counter({"Rodent":5,"Arthropod":5}) and len(retained)==130,"published destroyed-depot support mismatch")
    # Count semantics checked only after matching the documented exclusions.
    valid={}
    for k,r in retained.items():
        starts=[n(r[x+"Start"]) for x in SPEC];ends=[n(r[x+"End"]) for x in SPEC]
        require(starts==[10]*4 and all(0<=v<=10 for v in ends),"nonstandard supply or end count")
        require(n(r["TotalSeedStart"])==sum(starts) and n(r["TotalSeedEnd"])==sum(ends),"total count discrepancy")
        valid[k]=ends
    data=[]
    for p in sorted(SITES):
        for s in SEAS:
            a=(p,s,"Rodent");b=(p,s,"Arthropod")
            if a not in valid or b not in valid:continue
            for j,sp in enumerate(SPEC):
                # Proportion absent from the all-access depot minus proportion absent
                # from the arthropod-only depot. Not confirmed consumption or fate.
                data.append({"site":p,"season":s,"treatment":treatment[p],"species":sp,
                    "all_access_removed":(10-valid[a][j])/10,"arthropod_only_removed":(10-valid[b][j])/10,
                    "y":(valid[b][j]-valid[a][j])/10})
    out["support"]={"retained_depots":len(retained),"matched_plot_sessions":len(data)//4,"matched_species_rows":len(data),
       "plots":len({r["site"] for r in data}),"paired_plots_by_treatment_season":[{"treatment":t,"season":s,"plots":len({r["site"] for r in data if r["treatment"]==t and r["season"]==s})} for t in TRT for s in SEAS]}
    require(len(data)>=240 and len({r["site"] for r in data})==14,"matched support")
    return data
def score(data):
    sites=sorted({r["site"] for r in data})
    errors=[]
    for held in sites:
        tr=[r for r in data if r["site"]!=held];te=[r for r in data if r["site"]==held]
        cells=defaultdict(list)
        for r in tr:cells[(r["treatment"],r["species"],r["season"])].append(r)
        # Minimum 3 distinct other plots in every treatment/species/session.
        for t in TRT:
            for k in SPEC:
                for s in SEAS:
                    v=cells[t,k,s]
                    require(len({r["site"] for r in v})>=3,"training cells below 3 plots")
        mu={k:mean(r["y"] for r in v) for k,v in cells.items()}
        base={(t,k):mean(mu[t,k,s] for s in SEAS) for t in TRT for k in SPEC}
        for r in te:
            t,k,s=r["treatment"],r["species"],r["season"]
            b=base[t,k]
            # Other taxa only. Season-balanced intercept and anomaly.
            shared=mean(mu[t,j,s]-base[t,j] for j in SPEC if j!=k)
            specific=mu[t,k,s]-b
            clip=lambda x:min(1,max(-1,x))
            pred={"baseline":b,"cross_species":clip(b+shared),"species_specific":clip(b+specific)}
            errors.append({**r,"pred":pred,"sqerr":{m:(r["y"]-v)**2 for m,v in pred.items()}})
    models=("baseline","cross_species","species_specific")
    def agg(e):
        ss=sorted({r["site"] for r in e})
        return {m:math.sqrt(mean(mean(r["sqerr"][m] for r in e if r["site"]==p) for p in ss)) for m in models}
    rm=agg(errors)
    fold=[{"site":p,"n":sum(r["site"]==p for r in errors),"rmse":agg([r for r in errors if r["site"]==p])} for p in sites]
    win=sum(r["rmse"]["cross_species"]<r["rmse"]["baseline"] for r in fold)
    return {"equal_plot_RMSE":rm,"cross_species_improvement_fraction":1-rm["cross_species"]/rm["baseline"] if rm["baseline"]>0 else None,
       "plots_improved":win,"required_plots_improved":11,"meets_fixed_gate":rm["cross_species"]<rm["baseline"] and win>=11,
       "plot_scores":fold,"species_scores":{k:agg([r for r in errors if r["species"]==k]) for k in SPEC},
       "treatment_scores":{t:agg([r for r in errors if r["treatment"]==t]) for t in TRT},"predictions":errors}
def main():
    out={"status":"STOP_SOURCE_OR_SUPPORT","source_doi":"10.6084/m9.figshare.23802342.v1","source_sha256":SHA,
      "boundary":"One Wisconsin woodland, one annual cycle. Early recorded removal difference, not confirmed rodent predation, survival, dispersal or recruitment. Held plot, leave focal species out of seasonal anomaly only; species baseline learned on other plots. No independent temporal or geographic validation, no causal invasion-season interaction. Original data and outcomes previously published; exploratory reuse."}
    try:
        raw=verified_file(ART,1,41748726,17566,"e3c7be6ac2336a370e46eb766b3a91be",SHA)
        data=make_data(raw,out)
        out["effect"]=score(data)
        out["status"]="DESCRIPTIVE_TRANSFER_SUPPORTED" if out["effect"]["meets_fixed_gate"] else "DESCRIPTIVE_TRANSFER_NOT_SUPPORTED"
    except Exception as ex:out["reason"]=type(ex).__name__+": "+str(ex)[:250]
    p=pathlib.Path("build/neon_fuka_transfer_v30.json");p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    # Print compact receipt; full predictions retained in artifact.
    receipt=dict(out)
    if "effect" in out:receipt["effect"]={k:v for k,v in out["effect"].items() if k!="predictions"}
    print(json.dumps(receipt,indent=2,sort_keys=True))
if __name__=="__main__":main()
