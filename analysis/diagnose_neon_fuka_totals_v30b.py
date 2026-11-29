"""Diagnose V30 total-vs-species count semantics before prediction."""
import csv,io,json,pathlib,hashlib,urllib.request,collections
from analysis.run_neon_fuka_transfer_v30 import ART,SHA,SPEC,flag,n
from analysis.audit_neon_seasonal_seed_role_source_v1 import verified_file
from analysis.audit_neon_fuka_source_v29 import read
def main():
    o={"status":"STOP","effect_fit":False}
    try:
        b=verified_file(ART,1,41748726,17566,"e3c7be6ac2336a370e46eb766b3a91be",SHA)
        rr=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline="")))
        keep=[r for r in rr if not flag(r["TippedOver"])]
        o["kept"]=len(keep);bad=[];c=collections.Counter();pairs=collections.Counter()
        for r in keep:
            start=sum(n(r[k+"Start"]) for k in SPEC)
            end=sum(n(r[k+"End"]) for k in SPEC)
            outside=sum(n(r[k+"Outside"]) for k in SPEC)
            ds=n(r["TotalSeedStart"])-start;de=n(r["TotalSeedEnd"])-end
            do=n(r["SeedsOutsideTotal"])-outside
            c["start_matches"]+=ds==0
            c["end_matches"]+=de==0
            c["outside_matches"]+=do==0
            c["end_matches_plus_outside"]+=de==outside
            c["end_matches_minus_outside"]+=de==-outside
            if ds or de or do:
                bad.append({"key":[r[k] for k in ("Site","Session","Access")],"start_total_minus_components":ds,
                    "end_total_minus_components":de,"outside_total_minus_components":do,"outside_count":outside})
            if all(n(r[k+"Start"])==10 and 0<=n(r[k+"End"])<=10 for k in SPEC):
                c["all_species_valid_count"]+=1
            pairs[(r["Site"],r["Season"])]+=1
        o.update(reconciliation=dict(c),discrepancies=bad,complete_pairs=sum(v==2 for v in pairs.values()))
        a=json.loads(read("https://api.figshare.com/v2/articles/23802342/versions/1",2_000_000))
        o["metadata_roster"]=[{k:f.get(k) for k in ("id","name","size","computed_md5","supplied_md5")} for f in a["files"]]
        o["author_code_relevant_lines"]=[]
        for f in a["files"]:
            if f["name"].lower().endswith((".r",".rmd",".txt",".md")) and f["size"]<=500000:
                z=read(f["download_url"],f["size"])
                digest=f.get("computed_md5") or f.get("supplied_md5")
                if len(z)!=f["size"] or not digest or hashlib.md5(z).hexdigest()!=digest:
                    o["author_code_relevant_lines"].append({"file":f["name"],"status":"checksum STOP"});continue
                lines=z.decode("utf-8",errors="replace").splitlines()
                o["author_code_relevant_lines"].append({"file":f["name"],"sha256":hashlib.sha256(z).hexdigest(),
                    "lines":[[i+1,s[:300]] for i,s in enumerate(lines) if any(k.lower() in s.lower() for k in ("TotalSeedEnd","TotalSeedStart","BasswoodEnd","SeedsOutsideTotal","TippedOver","BlackCherryEnd","SugarMapleEnd","BuckthornEnd"))][:60]})
        o["status"]="DIAGNOSTIC_COMPLETE"
    except Exception as e:o["reason"]=type(e).__name__+": "+str(e)[:300]
    p=pathlib.Path("build/neon_fuka_total_diagnostic_v30b.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2)+"\n");print(json.dumps(o,indent=2))
if __name__=="__main__":main()
