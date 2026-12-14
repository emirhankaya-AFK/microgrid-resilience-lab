"""Verify actual HTTP asset bytes; local preflight never counts as public evidence."""
import argparse,hashlib,json,urllib.request
from pathlib import Path
from urllib.parse import urljoin,urlsplit
PUBLIC="https://emirhankaya-afk.github.io/microgrid-resilience-lab/"
ASSETS={"":"index.html","index.html":"index.html","style.css":"style.css","viewer.mjs":"viewer.mjs","browser_model.mjs":"browser_model.mjs","dashboard.json":"dashboard.json"}
def verify(root,base):
    u=urlsplit(base)
    if base!=PUBLIC and not (u.scheme=="http" and u.hostname=="127.0.0.1" and u.port and u.path=="/"):
        raise ValueError("Only the exact project Pages URL or localhost is permitted")
    rows=[]
    for path,name in ASSETS.items():
        data=(Path(root)/name).read_bytes();url=urljoin(base,path)
        req=urllib.request.Request(url,headers={"Accept-Encoding":"identity","Cache-Control":"no-cache","User-Agent":"Microgrid release verifier"})
        with urllib.request.urlopen(req,timeout=20) as r:
            assert r.status==200 and r.geturl()==url,(r.status,r.geturl(),url)
            got=r.read(len(data)+1)
        assert got==data,"Runtime asset mismatch: "+name
        rows.append({"url":url,"source":name,"sha256":hashlib.sha256(got).hexdigest(),"bytes":len(got),"status":200})
    return {"scope":"public" if base==PUBLIC else "local_preflight","assets":rows}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--url",default=PUBLIC);p.add_argument("--output",default="release-evidence.json");a=p.parse_args()
    r=verify(".",a.url);Path(a.output).write_text(json.dumps(r,indent=2)+"\n")
    print("RELEASE_ASSETS=PASS "+json.dumps(r))
