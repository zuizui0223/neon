"""V34: bounded official DOI and supplementary-source discovery. No effect scoring."""
import hashlib,io,json,pathlib,urllib.request,urllib.parse,re,xml.etree.ElementTree as ET
from html.parser import HTMLParser
DOI="10.57760/sciencedb.j00001.00471"
CAP=3_000_000
class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.links=[];self.meta=[];self.active=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a":self.active=[a.get("href",""),""]
        if tag=="meta" and a.get("name","").lower() in ("citation_title","dc.title","citation_doi","dc.identifier"):self.meta.append(a)
    def handle_data(self,s):
        if self.active is not None:self.active[1]+=s
    def handle_endtag(self,tag):
        if tag=="a" and self.active is not None:
            self.links.append(self.active);self.active=None
def get(url,cap=CAP,accept="*/*"):
    if urllib.parse.urlparse(url).scheme!="https":raise ValueError("non HTTPS")
    req=urllib.request.Request(url,headers={"User-Agent":"NEON academic source inventory/1.0","Accept":accept})
    with urllib.request.urlopen(req,timeout=20) as f:
        b=f.read(cap+1);final=f.geturl();mime=f.headers.get("Content-Type");status=f.status
    if len(b)>cap:raise ValueError("bounded response exceeded")
    return b,final,mime,status
def landing(url):
    out={"requested_url":url}
    try:
        b,u,m,s=get(url,accept="text/html,application/json;q=0.8")
        p=Links();p.feed(b.decode("utf-8",errors="replace"))
        candidates=[]
        for href,label in p.links:
            if re.search(r"download|attachment|file|数据下载|附件",href+" "+label,re.I):
                target=urllib.parse.urljoin(u,href)
                # Do not retain signed query tokens or arbitrary form submissions.
                parts=urllib.parse.urlsplit(target)
                if parts.scheme=="https" and not re.search(r"token|signature|credential|ticket",parts.query,re.I):
                    candidates.append({"url":target[:500],"label":label.strip()[:140]})
        out.update(status="REACHED_LANDING",http=s,final_host=urllib.parse.urlparse(u).hostname,final_path=urllib.parse.urlparse(u).path,
                   mime=m,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),metadata=p.meta,
                   advertised_file_links=candidates[:30],title=re.search(r"<title[^>]*>(.*?)</title>",b.decode("utf8","replace"),re.I|re.S).group(1)[:180] if re.search(r"<title[^>]*>(.*?)</title>",b.decode("utf8","replace"),re.I|re.S) else None)
    except Exception as e:out.update(status="STOP",reason=type(e).__name__+": "+str(e)[:200])
    return out
def metadata():
    out={}
    try:
        b,u,m,s=get("https://api.datacite.org/dois/"+DOI,accept="application/json")
        a=json.loads(b)["data"]["attributes"]
        if a["doi"].lower()!=DOI:raise ValueError("DOI identity")
        out.update(status="DATACITE_METADATA",doi=a["doi"],titles=a.get("titles"),url=a.get("url"),sizes=a.get("sizes"),formats=a.get("formats"),rightsList=a.get("rightsList"))
    except Exception as e:out.update(status="STOP",reason=type(e).__name__+": "+str(e)[:200])
    return out
def supplements():
    o={}
    try:
        b,u,m,s=get("https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9748286/fullTextXML",accept="application/xml")
        r=ET.fromstring(b)
        ids=[x.text for x in r.findall(".//article-id") if x.attrib.get("pub-id-type")=="doi"]
        if "10.3389/fpls.2022.1068795" not in ids:raise ValueError("article identity")
        out=[]
        for x in r.findall(".//supplementary-material"):
            names=[v for k in x.iter() for a,v in k.attrib.items() if a.endswith("href")]
            out.append({"id":x.attrib.get("id"),"hrefs":names,"label":" ".join(x.itertext()).strip()[:300]})
        o.update(status="SUPPLEMENT_ROSTER",files=out)
    except Exception as e:o.update(status="STOP",reason=type(e).__name__+": "+str(e)[:200])
    return o
def main():
    # Use official DOI resolution and metadata only; no guessed private API.
    o={"status":"SOURCE_DISCOVERY_ONLY","doi":DOI,"paper_doi":"10.3389/fpls.2022.1068795","source_outcomes_opened":False}
    o["doi_landing"]=landing("https://doi.org/"+DOI)
    o["datacite"]=metadata()
    o["article_supplement_roster"]=supplements()
    o["boundary"]="No dataset bytes or empirical interactions verified. Official discovery only; any file download requires explicit identity, advertised link and source metadata. Never infer a release cohort from a network index."
    p=pathlib.Path("build/neon_yang_source_v34.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n");print(json.dumps(o,indent=2,ensure_ascii=False))
if __name__=="__main__":main()
