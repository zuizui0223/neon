"""V29 official Figshare source-only inventory; no response statistics."""
import csv, io, hashlib, json, pathlib, urllib.request, zipfile, re
ARTICLE=23802342
CAP=12_000_000
def read(u,cap):
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"NEON research inventory/1.0"}),timeout=25) as r:
        b=r.read(cap+1)
    if len(b)>cap:raise ValueError("size cap")
    return b
def schema(name,b):
    if name.lower().endswith((".csv",".tsv")):
        txt=b.decode("utf-8-sig")
        sep="\t" if name.endswith(".tsv") else ","
        rr=list(csv.reader(io.StringIO(txt,newline=""),delimiter=sep))
        if not rr or not all(len(r)==len(rr[0]) for r in rr[1:]):return {"status":"ambiguous CSV width"}
        h=rr[0]
        # Only literal design metadata, never biological response counts.
        pat=re.compile(r"^(plot(_?id|_?number)?|site|block|season|session|period|treatment|trt|access|species|date|year|month|depot(_?id)?)$",re.I)
        return {"header":h,"rows":len(rr)-1,"design_fields":{k:sorted({r[i] for r in rr[1:]})[:50] for i,k in enumerate(h) if pat.fullmatch(k.strip())}}
    if name.lower().endswith((".r",".rmd",".txt",".md")):
        return {"documentation":b.decode("utf-8",errors="replace")[:4500]}
    if name.lower().endswith(".xlsx"):
        import openpyxl
        w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
        return {"sheets":[{"name":s.title,"rows":s.max_row,"columns":s.max_column,"first_row":[str(x or "") for x in next(s.values)]} for s in w.worksheets]}
    return {"status":"unparsed member"}
def main():
    o={"status":"STOP_SOURCE","article":ARTICLE,"effect_opened":False}
    try:
        a=json.loads(read(f"https://api.figshare.com/v2/articles/{ARTICLE}/versions/1",CAP))
        if a["id"]!=ARTICLE or not a.get("is_public",True):raise ValueError("article identity")
        o.update(title=a["title"],doi=a["doi"],version=a["version"],license=a.get("license"),description=a.get("description","")[:3500],files=[])
        if a["doi"]!="10.6084/m9.figshare.23802342.v1" or a["title"]!="Fuka and Orrock Ecosphere" or "granivory" not in a.get("description","").lower():raise ValueError("source metadata mismatch")
        for f in a["files"]:
            z={k:f.get(k) for k in ("id","name","size","computed_md5","supplied_md5")};o["files"].append(z)
            if not 0<f["size"]<=CAP:raise ValueError("file size")
            b=read(f["download_url"],f["size"])
            if len(b)!=f["size"] or hashlib.md5(b).hexdigest()!=f["computed_md5"]:raise ValueError("provider checksum")
            z["sha256"]=hashlib.sha256(b).hexdigest()
            if zipfile.is_zipfile(io.BytesIO(b)) and not f["name"].lower().endswith(".xlsx"):
                with zipfile.ZipFile(io.BytesIO(b)) as zz:
                    z["members"]=[]
                    if len(zz.infolist())>100 or sum(m.file_size for m in zz.infolist())>CAP:raise ValueError("archive bounds")
                    for m in zz.infolist():
                        if not m.is_dir():z["members"].append({"name":m.filename,"size":m.file_size,"schema":schema(m.filename,zz.read(m))})
            else:z["schema"]=schema(f["name"],b)
        o["status"]="VERIFIED_INVENTORY"
    except Exception as e:o["reason"]=type(e).__name__+": "+str(e)[:250]
    p=pathlib.Path("build/neon_fuka_source_v29.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n");print(json.dumps(o,indent=2,ensure_ascii=False))
if __name__=="__main__":main()
