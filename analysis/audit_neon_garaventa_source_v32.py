"""V32: original PLOS supplement schema, no response values or prediction."""
import io,json,hashlib,pathlib,urllib.request
import openpyxl
DOI="10.1371/journal.pone.0250290.s001"
URL="https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0250290.s001&type=supplementary"
CAP=10_000_000
def get():
    q=urllib.request.Request(URL,headers={"User-Agent":"NEON ecological research source inventory/1.0","Accept":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet, application/octet-stream"})
    with urllib.request.urlopen(q,timeout=40) as f:
        b=f.read(CAP+1); typ=f.headers.get("Content-Type"); final=f.geturl()
    if len(b)>CAP or not b.startswith(b"PK"):raise ValueError("source not bounded XLSX: "+str(typ))
    return b,typ,final
def main():
    o={"status":"STOP_SOURCE","source_doi":DOI,"publisher_url":URL,"effect_opened":False}
    try:
        b,typ,final=get();w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
        o.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),mime=typ,final_url=final,
                 provider_checksum_available=False,sheets=[])
        for s in w.worksheets:
            # Export column/row-label candidates only. Numeric response cells
            # deliberately omitted; no outcome summaries or correlations.
            rr=list(s.values)
            labels=[]
            for i,r in enumerate(rr[:20]):
                cells=[{"col":j+1,"text":str(v)[:100]} for j,v in enumerate(r) if isinstance(v,str)]
                if cells:labels.append({"row":i+1,"labels":cells[:30]})
            o["sheets"].append({"sheet":s.title,"rows":s.max_row,"columns":s.max_column,"header_candidates":labels})
        o["status"]="PUBLISHER_XLSX_SCHEMA_GO"
    except Exception as e:o["reason"]=type(e).__name__+": "+str(e)[:250]
    p=pathlib.Path("build/neon_garaventa_source_v32.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(o,indent=2,ensure_ascii=False))
if __name__=="__main__":main()
