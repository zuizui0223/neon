"""V33b: diagnose the two reported camera tables; no preferred-table selection."""
import json,pathlib
from analysis.diagnose_neon_garaventa_timing_v32b import source,SHA
from analysis.run_neon_garaventa_timing_v33 import BIRDS,RODENTS,num
def main():
    o={"status":"STOP","source_sha256":SHA,"no_overlap_fitted":True}
    try:
        w=source();cc=list(w["Animal Frequency Visits"].values)
        out={}
        for name,ids,copies in [("birds",BIRDS,range(26,34)),("rodents",RODENTS,range(38,41))]:
            differences=[];a=[0.]*9;b=[0.]*9
            for i,j in zip(ids,copies):
                if cc[i-1][0]!=cc[j-1][0]:raise ValueError("copy taxon mismatch")
                x=[num(v,True) for v in cc[i-1][9:18]];y=[num(v,True) for v in cc[j-1][2:11]]
                a=[u+v for u,v in zip(a,x)];b=[u+v for u,v in zip(b,y)]
                for k,(u,v) in enumerate(zip(x,y)):
                    if u!=v:differences.append({"taxon":cc[i-1][0],"month":str(cc[2][9+k]),"upper_count":u,"separate_table_count":v})
            out[name]={"upper_table_monthly_recorded_visits":a,"separate_table_monthly_recorded_visits":b,"differences":differences}
        o.update(status="DIAGNOSTIC_COMPLETE",months=list(cc[2][9:18]),guilds=out,
            boundary="Two literal published tables; counts are recorded visits, no active effort or verified same-year seed chronology. No selection, correction, biological absence or overlap prediction.")
    except Exception as e:o["reason"]=type(e).__name__+": "+str(e)[:250]
    p=pathlib.Path("build/neon_garaventa_camera_diagnostic_v33b.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2)+"\n");print(json.dumps(o,indent=2))
if __name__=="__main__":main()
