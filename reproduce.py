"""Strict recursive equality, excluding only measured duration fields."""
import json,sys
from pathlib import Path
TIMING={"elapsed_ms","p50_ms","p95_ms"}
def normalize(x):
    if isinstance(x,dict):return {k:normalize(v) for k,v in x.items() if k not in TIMING}
    if isinstance(x,list):return [normalize(v) for v in x]
    return x
def compare(a,b):
    return normalize(a)==normalize(b)
if __name__=="__main__":
    a,b=[json.loads(Path(x).read_text()) for x in sys.argv[1:]]
    equal=compare(a,b)
    print("STRICT_REPRODUCTION="+("PASS" if equal else "FAIL"))
    sys.exit(0 if equal else 1)
