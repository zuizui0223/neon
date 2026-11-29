"""V31: author-defined unrecovered-seed proportion, cross-species seasonal transfer.
Separate endpoint and source semantics from stopped V30. No total-column repair.
"""
from collections import Counter,defaultdict
import csv,io,json,pathlib,hashlib,math
from analysis.run_neon_fuka_transfer_v30 import ART,SHA,SPEC,SEAS,SITES,TRT,ARMS,flag,n,require,score
from analysis.audit_neon_seasonal_seed_role_source_v1 import verified_file
from analysis.audit_neon_fuka_source_v29 import read
CODE_SHA="72c87ad999e672791f47bd4621f80f617735aa986dfeeaea36290b45f01eaded"
BAD={("14","1","Rodent"),("15","1","Rodent"),("16","1","Arthropod"),("3","4","Arthropod")}
def check_author():
    a=json.loads(read("https://api.figshare.com/v2/articles/23802342/versions/1",2_000_000))
    fs=[f for f in a["files"] if f["id"]==42025362]
    require(len(fs)==1 and fs[0]["name"]=="Fuka_and_Orrock.R" and fs[0]["size"]==9987,"author script metadata")
    b=read(fs[0]["download_url"],9987)
    require(len(b)==9987 and hashlib.sha256(b).hexdigest()==CODE_SHA and hashlib.md5(b).hexdigest()=="0c819187993b058e16e46c210381b057","author script digest")
    text=b.decode("utf8",errors="replace")
    for sp in SPEC:
        require(f"data${sp} = (1-(data${sp}End + data${sp}Outside)/(data${sp}Start))".replace("\$","$") in text,"author formula mismatch "+sp)
    return CODE_SHA
def make(raw,out):
    rd=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline="")); rows=list(rd)
    require(len(rows)==140 and set(r["Site"] for r in rows)==SITES and len(rd.fieldnames)==len(set(rd.fieldnames)) and all(None not in r and all(v is not None for v in r.values()) for r in rows),"source roster")
    require(set((r["Session"],r["Season"]) for r in rows)==set((str(i+1),s) for i,s in enumerate(SEAS)),"calendar")
    keys=set();treat={};lost=Counter();valid={};bad=set();invalid=[]
    for r in rows:
        p,s,t,a,session=(r[k] for k in ("Site","Season","Treatment","Access","Session"))
        require(t in TRT and a in ARMS and treat.get(p,t)==t,"treatment or access")
        treat[p]=t;k=(p,s,a)
        require(k not in keys,"duplicate");keys.add(k)
        if flag(r["TippedOver"]):lost[a]+=1;continue
        start=[n(r[x+"Start"]) for x in SPEC];end=[n(r[x+"End"]) for x in SPEC];outside=[n(r[x+"Outside"]) for x in SPEC]
        require(start==[10]*4 and all(x<=10 for x in end),"source species supply or counts")
        if n(r["TotalSeedStart"])!=sum(start) or n(r["TotalSeedEnd"])!=sum(end) or n(r["SeedsOutsideTotal"])!=sum(outside):bad.add((p,session,a))
        remain=[e+o for e,o in zip(end,outside)]
        if any(x>10 for x in remain):invalid.append({"key":[p,session,a],"species":[SPEC[j] for j,x in enumerate(remain) if x>10]})
        valid[k]=remain
    out["source_support"]={"retained_depots":len(valid),"overturned":dict(lost),"aggregate_discrepancy_keys":sorted(bad),"species_residual_invalid_keys":invalid}
    require(len(keys)==140 and Counter(treat.values())==Counter({"Invaded":7,"Removal":7}) and lost==Counter({"Rodent":5,"Arthropod":5}) and len(valid)==130,"published design")
    require(bad==BAD,"aggregate discrepancy drift")
    require(not invalid,"author species formula yields invalid probability")
    data=[];clean=[]
    for p in sorted(SITES):
        for i,s in enumerate(SEAS,1):
            a=(p,s,"Rodent");b=(p,s,"Arthropod")
            if a not in valid or b not in valid:continue
            for j,sp in enumerate(SPEC):
                row={"site":p,"season":s,"treatment":treat[p],"species":sp,"y":(valid[b][j]-valid[a][j])/10,
                      "all_access_unrecovered":(10-valid[a][j])/10,"arthropod_only_unrecovered":(10-valid[b][j])/10}
                data.append(row)
                if not any((p,str(i),z) in BAD for z in ARMS):clean.append(row)
    out["source_support"].update(matched_plot_sessions=len(data)//4,matched_species_rows=len(data),clean_plot_sessions=len(clean)//4,clean_species_rows=len(clean),
          paired_plots_by_treatment_season=[{"treatment":t,"season":s,"plots":len({r["site"] for r in data if r["treatment"]==t and r["season"]==s})} for t in TRT for s in SEAS])
    require(len(data)==248 and len({r["site"] for r in data})==14,"matched support drift")
    return data,clean
def main():
    out={"status":"STOP_SOURCE_OR_SUPPORT","source_doi":"10.6084/m9.figshare.23802342.v1","paper_doi":"10.1002/ecs2.70134","source_sha256":SHA,
       "prior_V30":"STOP_TOTAL_COUNT_DISCREPANCY",
       "boundary":"Author-defined unrecovered seeds = start - inside residual - found outside, not known predation, survival, dispersal or germination. Rodent access contrast vs arthropod-only. Same annual five sessions; held-plot and other-species seasonal signal only, focal species intercept trained on other plots. Exploratory one woodland, no independent calendar year, region or causality."}
    try:
        out["author_script_sha256"]=check_author()
        raw=verified_file(ART,1,41748726,17566,"e3c7be6ac2336a370e46eb766b3a91be",SHA)
        data,clean=make(raw,out)
        out["primary"]=score(data)
        out["status"]="DESCRIPTIVE_TRANSFER_SUPPORTED" if out["primary"]["meets_fixed_gate"] else "DESCRIPTIVE_TRANSFER_NOT_SUPPORTED"
        try:
            require(len(clean)>=232 and len({r["site"] for r in clean})==14,"sensitivity support")
            out["aggregate_discrepancy_exclusion_sensitivity"]={"status":"COMPLETE","score":score(clean)}
        except ValueError as e:out["aggregate_discrepancy_exclusion_sensitivity"]={"status":"STOP","reason":str(e)}
        out["context_records"]=data
        # Descriptive cross-taxon and temporal patterns; complete paired records only.
        out["treatment_season_species_means"]=[{"treatment":t,"season":s,"species":k,"mean_y":sum(r["y"] for r in data if (r["treatment"],r["season"],r["species"])==(t,s,k))/sum((r["treatment"],r["season"],r["species"])==(t,s,k) for r in data)} for t in TRT for s in SEAS for k in SPEC]
    except Exception as e:out["reason"]=type(e).__name__+": "+str(e)[:250]
    p=pathlib.Path("build/neon_fuka_author_transfer_v31.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    compact=dict(out)
    compact.pop("context_records",None)
    if "primary" in compact:compact["primary"]={k:v for k,v in compact["primary"].items() if k!="predictions"}
    if compact.get("aggregate_discrepancy_exclusion_sensitivity",{}).get("status")=="COMPLETE":
        x=compact["aggregate_discrepancy_exclusion_sensitivity"];compact["aggregate_discrepancy_exclusion_sensitivity"]={"status":x["status"],"score":{k:v for k,v in x["score"].items() if k!="predictions"}}
    print(json.dumps(compact,indent=2,sort_keys=True))
if __name__=="__main__":main()
