import sys
from pathlib import Path
from importlib.metadata import version,metadata
assert sys.version_info[:3]==(3,12,16),sys.version
for line in Path("requirements-lock.txt").read_text().splitlines():
    k,v=line.split("==");assert version(k)==v,(k,version(k),v)
    m=metadata(k);print(k,v,m.get("License-Expression") or (m.get("License") or "see upstream metadata")[:160])
print("LOCKED_PYTHON=PASS")
