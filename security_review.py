import re,subprocess
from pathlib import Path
patterns=[rb"gh[pousr]_[A-Za-z0-9]{30,}",rb"github_pat_[A-Za-z0-9_]{50,}",rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",rb"AKIA[A-Z0-9]{16}",rb"sk-[A-Za-z0-9_-]{32,}"]
count=0
for line in subprocess.check_output(["git","rev-list","--objects","--all"]).splitlines():
    sha,_,name=line.partition(b" ")
    if not name or name==b"security_review.py":continue
    if subprocess.check_output(["git","cat-file","-t",sha.decode()]).strip()!=b"blob":continue
    content=subprocess.check_output(["git","cat-file","blob",sha.decode()])
    assert not any(re.search(p,content) for p in patterns),"Credential pattern: "+name.decode()
    count+=1
for p in Path(".github/workflows").glob("*.yml"):
    s=p.read_text();assert "permissions:\n  contents: read" in s and "persist-credentials: false" in s and not re.search(r"(?m)^\s+(?:contents|pages|actions|id-token): write$",s),p
print(f"SECURITY_REVIEW=PASS {count} tracked history blobs; common patterns only")
