"""V34b inspect public page metadata and documented open-API discovery."""
import json,re,pathlib,hashlib,html,urllib.parse
from html.parser import HTMLParser
from analysis.audit_neon_yang_source_v34 import get,DOI
LAND="https://www.scidb.cn/detail?dataSetId=068f9d078cd748b49f098d1516c0616b"
class Inspect(HTMLParser):
    def __init__(self):
        super().__init__();self.items=[];self.in_script=False;self.scripts=[];self.cur=""
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="script":self.in_script=True;self.cur=""
        if tag in ("a","button","input") and any(re.search(r"download|下载|文件|file",str(v),re.I) for v in a.values()):
            self.items.append({"tag":tag,"attributes":{k:str(v)[:220] for k,v in a.items() if k in ("href","title","id","class","type","aria-label","data-file-id","download") and not re.search(r"token|signature|credential",str(v),re.I)}})
    def handle_data(self,s):
        if self.in_script:self.cur+=s
    def handle_endtag(self,tag):
        if tag=="script":
            self.scripts.append(self.cur);self.cur="";self.in_script=False
def main():
    o={"status":"PUBLIC_METADATA_DIAGNOSTIC","data_outcomes_opened":False}
    try:
        b,u,m,h=get(LAND)
        text=b.decode("utf8","replace");p=Inspect();p.feed(text)
        o.update(page_sha256=hashlib.sha256(b).hexdigest(),page_bytes=len(b),public_ui_elements=p.items[:60])
        # Capture only plain public file metadata, not user/session state.
        terms=[r'["\x27]([^"\x27<>]{1,140}\.(?:xlsx|xls|csv|zip|rar|txt|RData|rds))["\x27]',r'"(?:fileName|fileSize|fileType|fileMd5|md5|sha256|fileId|accessType|dataSetId)"\s*:\s*(?:"[^"<>]{1,140}"|\d+)']
        matches=[]
        for pat in terms:
            for z in re.finditer(pat,text,re.I):
                t=z.group(0)
                if not re.search(r"token|session|credential|authorization|password",t,re.I):matches.append(t)
        o["file_metadata_candidates"]=list(dict.fromkeys(matches))[:100]
        o["script_state_markers"]=[{"prefix":x[:50],"length":len(x)} for x in p.scripts if x.startswith(("window.__NUXT__","window.__INITIAL_STATE__"))]
        o["public_file_text_context"]=[]
        for match in re.finditer(r"111964|111,964|109\.34\s*KB|109\.3\s*KB",text):
            x=html.unescape(text[max(0,match.start()-220):match.end()+220])
            if not re.search(r"token|session|credential|authorization|password|cookie",x,re.I):
                o["public_file_text_context"].append(x[:450])
        o["public_file_text_context"]=o["public_file_text_context"][:12]
    except Exception as e:o["page_error"]=type(e).__name__+": "+str(e)[:180]
    try:
        b,u,m,h=get("https://www.scidb.cn/open-api/swagger-ui.html",cap=500000)
        text=b.decode("utf8","replace")
        # Follow only an explicitly advertised API-description URL in a
        # public document, not guessed service paths.
        urls=re.findall(r'(?:url|configUrl)\s*:\s*["\x27]([^"\x27]+)["\x27]',text)
        o["api_documentation"]={"http":h,"mime":m,"advertised_spec_urls":[urllib.parse.urljoin(u,z) for z in urls if "api" in z.lower()][:12]}
    except Exception as e:o["api_documentation"]={"status":"STOP","reason":type(e).__name__+": "+str(e)[:180]}
    o["boundary"]="No source table bytes. Inspect public SSR metadata and advertised API docs only, no JS execution, guessing endpoints or bypassing access controls."
    p=pathlib.Path("build/neon_yang_public_metadata_v34b.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n");print(json.dumps(o,indent=2,ensure_ascii=False))
if __name__=="__main__":main()
