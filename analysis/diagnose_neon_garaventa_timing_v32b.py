"""V32b: verify temporal labels and effort documentation only."""
import io,hashlib,json,pathlib,datetime
import openpyxl
from analysis.audit_neon_garaventa_source_v32 import get
SHA="99145a4a05e4c3df82081a22c042f711734b53d3aa8a16c3e5e8e5f48dd52234"
def source():
    b,_,_=get()
    if hashlib.sha256(b).hexdigest()!=SHA:raise ValueError("pinned publisher workbook drift")
    return openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
def main():
    o={"status":"STOP","effect_opened":False}
    try:
        w=source(); seed=list(w["Seed Counts Final"].values);cam=list(w["Animal Frequency Visits"].values)
        o["seed_header"]=[str(x) if x is not None else None for x in seed[0]]
        o["seed_tray_ids"]=[str(r[0]) for r in seed[1:]]
        o["seed_nonempty_counts"]=[sum(r[i] is not None for r in seed[1:]) for i in range(1,len(seed[0]))]
        o["camera_year_month_rows"]=[[str(v) if v is not None else None for v in r] for r in cam[:3]]
        o["camera_taxa"]=[{"row":i+1,"scientific":str(r[0]),"common":str(r[1]),"nonblank_month_cells":sum(x is not None for x in r[2:18])} for i,r in enumerate(cam[3:15],3)]
        o["camera_notes"]=[{"row":i+1,"labels":[str(v)[:600] for v in r if isinstance(v,str)]} for i,r in enumerate(cam[16:],16) if any(isinstance(v,str) for v in r)]
        o["other_effort_sheet_labels"]=[s for s in w.sheetnames if "effort" in s.lower() or "camera" in s.lower()]
        o["status"]="TEMPORAL_LABEL_DIAGNOSTIC"
    except Exception as e:o["reason"]=type(e).__name__+": "+str(e)[:250]
    p=pathlib.Path("build/neon_garaventa_timing_v32b.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2)+"\n");print(json.dumps(o,indent=2))
if __name__=="__main__":main()
