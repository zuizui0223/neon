"""V34c normal anonymous public UI only. Never sign in or submit a request."""
import io,hashlib,json,pathlib,tempfile,zipfile,re
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
URL="https://www.scidb.cn/detail?dataSetId=068f9d078cd748b49f098d1516c0616b"
DOI="10.57760/sciencedb.j00001.00471"
LIMIT=2_000_000
def schema(name,b):
    if name.lower().endswith(".xlsx") and zipfile.is_zipfile(io.BytesIO(b)):
        import openpyxl
        w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
        return {"sheets":[{"name":s.title,"rows":s.max_row,"columns":s.max_column,
            "first_row_labels":[str(v)[:120] if isinstance(v,str) else None for v in next(s.values)]} for s in w.worksheets]}
    if name.lower().endswith(".csv"):
        import csv
        a=list(csv.reader(io.StringIO(b.decode("utf-8-sig"),newline="")))
        return {"rows":len(a)-1,"header":a[0]}
    return {"format":"not parsed"}
def visible_downloads(page):
    ans=[]
    # Restrict to ordinary visible actionable controls, not guessed endpoints.
    pat=re.compile(r"^(下载|下载文件|下载全部|全部下载|Download|Download All|Download file|Download File|Download dataset)$",re.I)
    for role in ("button","link"):
        loc=page.get_by_role(role,name=pat)
        for i in range(loc.count()):
            item=loc.nth(i)
            if item.is_visible():
                ans.append((role,item,(item.inner_text() or item.get_attribute("aria-label") or "").strip()[:100]))
    return ans
def main():
    o={"status":"STOP_PUBLIC_UI","source_outcomes_opened":False,"dataset_doi":DOI}
    try:
        with sync_playwright() as p:
            b=p.chromium.launch()
            page=b.new_page(accept_downloads=True)
            page.goto(URL,wait_until="domcontentloaded",timeout=40000)
            page.get_by_text("Diversity and stability of a rodent community",exact=True).first.wait_for(state="visible",timeout=20000)
            page.wait_for_timeout(2000)
            body=page.locator("body").inner_text(timeout=10000)
            # Only store short public UI excerpts related to files/access.
            o["page_title"]=page.title()
            o["file_and_access_labels"]=[x.strip()[:160] for x in body.splitlines() if re.search(r"\.(xlsx|xls|csv|zip|rar|txt|rds|RData)\b|download|下载|公开|申请|登录|sign in|log in|access|111964|109\.3",x,re.I)][:45]
            if DOI not in body:raise ValueError("dataset DOI not visible")
            options=visible_downloads(page)
            o["visible_download_controls"]=[{"role":r,"label":s} for r,_,s in options]
            # Accept a single ordinary download control, preferring an
            # explicitly labeled Download All button if both variants exist.
            all_options=[x for x in options if re.fullmatch(r"下载全部|全部下载|Download All|Download dataset",x[2],re.I)]
            chosen=all_options if len(all_options)==1 else options
            if len(chosen)!=1:raise ValueError("no unique visible public download control")
            with page.expect_download(timeout=30000) as ev:
                chosen[0][1].click(timeout=10000)
                # No login, personal details, agreements, or access application.
            d=ev.value
            with tempfile.TemporaryDirectory() as td:
                q=pathlib.Path(td)/"download"
                d.save_as(q)
                if q.stat().st_size>LIMIT:raise ValueError("source too large")
                raw=q.read_bytes()
            name=d.suggested_filename
            o["download"]={"name":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"provider_checksum_available":False}
            if name.lower().endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    files=[m for m in z.infolist() if not m.is_dir()]
                    if len(files)!=1 or files[0].file_size!=111964:raise ValueError("one-file metadata size mismatch")
                    m=files[0];x=z.read(m)
                    o["file"]={"name":m.filename,"bytes":len(x),"sha256":hashlib.sha256(x).hexdigest(),"schema":schema(m.filename,x)}
            else:
                if len(raw)!=111964:raise ValueError("one-file metadata size mismatch")
                o["file"]={"name":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"schema":schema(name,raw)}
            o["status"]="PUBLIC_UI_FILE_RETRIEVED_SIZE_MATCH"
            b.close()
    except Exception as e:o["reason"]=type(e).__name__+": "+str(e)[:220]
    o["boundary"]="Ordinary public browser action only. No credential, login or access request. Source retrieval/schema only; no effects or verified cohort data."
    p=pathlib.Path("build/neon_yang_public_ui_v34c.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n");print(json.dumps(o,indent=2,ensure_ascii=False))
if __name__=="__main__":main()
