"""Preregistered measured-input paired experiment, including failed attempts."""
import json,math,random,statistics,platform
from pathlib import Path
from collections import Counter
from microgrid import Battery
from mpc import measured_profile,train_seasonal,forecast_mae
from resilience import case,evaluate
PROTOCOL=Path("docs/heldout-protocol.json")
PREREGISTRATION="427dd0f23d12fc57900395f69620f6ca6c6e108c"

def percentile(values,q):
    a=sorted(values)
    if not a:return None
    x=(len(a)-1)*q;i=int(x)
    return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(x-i)
def paired(values,seed):
    if not values:return {"pairs":0,"mean":None,"ci95":None}
    rng=random.Random(seed);n=len(values)
    boot=[statistics.mean(rng.choices(values,k=n)) for _ in range(1000)]
    return {"pairs":n,"mean":statistics.mean(values),"ci95":[percentile(boot,.025),percentile(boot,.975)]}
def penalty(c,r):
    # Explicit service-failure score, not a fabricated dispatch.
    return r["metrics"]["critical_unserved_kwh"] if r["metrics"] else sum(c["profile"]["critical"])
def analyze(cases,seed):
    rows=[r for c in cases for r in c["attempts"]];pairs=[]
    for c in cases:
        a={r["controller"]:r for r in c["attempts"]}
        x,y=a["causal_rule"],a["causal_mpc"]
        complete=x["metrics"] is not None and y["metrics"] is not None
        same=complete and abs(x["metrics"]["terminal_soc_kwh"]-y["metrics"]["terminal_soc_kwh"])<=5e-6
        pairs.append({"case_id":c["id"],"condition":c["category"],"penalized_ens_improvement":penalty(c,x)-penalty(c,y),"complete_ens_improvement":x["metrics"]["critical_unserved_kwh"]-y["metrics"]["critical_unserved_kwh"] if complete else None,"cost_improvement":x["report"]["operating_cost"]-y["report"]["operating_cost"] if same else None,"cost_comparable":same})
    outage=[x["penalized_ens_improvement"] for x in pairs if x["condition"]=="unannounced_outage"]
    primary=paired(outage,seed)
    primary["supported"]=primary["mean"]>=.1 and primary["ci95"][0]>0
    secondary={}
    for condition in ("normal","unannounced_outage"):
        p=[x for x in pairs if x["condition"]==condition]
        secondary[condition]={k:paired([x[k] for x in p if x[k] is not None],seed) for k in ("complete_ens_improvement","cost_improvement")}
    metrics={}
    for policy in ("causal_rule","causal_mpc","perfect_foresight_milp"):
        a=[r for r in rows if r["controller"]==policy];v=[r for r in a if r["metrics"] is not None]
        metrics[policy]={"attempts":len(a),"statuses":dict(Counter(r["status"] for r in a)),"verified":len(v),"critical_ens_kwh":sum(r["metrics"]["critical_unserved_kwh"] for r in v),"critical_demand_kwh":sum(r["metrics"]["critical_demand_kwh"] for r in v),"p50_ms":percentile([r["elapsed_ms"] for r in a],.5),"p95_ms":percentile([r["elapsed_ms"] for r in a],.95),"network_counts":dict(Counter(z["status"] for r in v for z in r["network"]))}
    failures=[{k:r[k] for k in ("case_id","controller","status","failure_stage","reason")} for r in rows if r["report"] is None]
    assert all(r["failure_stage"] and r["reason"] for r in failures)
    return {"attempts":len(rows),"primary":primary,"secondary":secondary,"policies":metrics,"pairs":pairs,"failures":failures}
def run(data):
    p=json.loads(PROTOCOL.read_text())
    assert data["manifest"]==json.loads(Path(p["data_manifest"]).read_text())
    assert data["manifest"]["sha256"]==p["source_sha256"]
    parts=data["days"];train=parts["train"];validation=parts["validation"];test=parts["test"]
    assert len({d["date"] for d in train+validation+test})==len(train+validation+test)
    assert train[-1]["date"]<validation[0]["date"] and validation[-1]["date"]<test[0]["date"]
    days=test[:40];assert len(days)==40
    seasonal=train_seasonal(train);battery=Battery(**p["battery"]);cases=[]
    for i,day in enumerate(days):
        for condition in p["conditions"]:
            start=16+i%3;outage=(start,start+6) if condition=="unannounced_outage" else None
            profile=measured_profile(day,outage)
            assert all(abs(a+b-h["load_kw"])<1e-9 for a,b,h in zip(profile["critical"],profile["flexible"],day["hours"]))
            c=case(day["date"]+"-"+condition,condition,profile,battery)
            order=["causal_rule","causal_mpc"] if len(cases)%2==0 else ["causal_mpc","causal_rule"]
            cases.append({**c,"source_date":day["date"],"attempts":[evaluate(c,k) for k in order+["perfect_foresight_milp"]]})
    summary=analyze(cases,p["bootstrap_seed"])
    assert summary["attempts"]==240 and summary["primary"]["pairs"]==40
    return {"preregistration":PREREGISTRATION,"data_sha256":p["source_sha256"],"dates":[d["date"] for d in days],"forecast_mae":forecast_mae(days,seasonal),"cases":cases,"summary":summary}
if __name__=="__main__":
    r=run(json.loads(Path("measured-days.json").read_text()))
    Path("heldout-results.json").write_text(json.dumps(r,separators=(",",":"))+"\n")
    print("HELDOUT="+json.dumps({"preregistration":PREREGISTRATION,"dates":r["dates"],"forecast_mae":r["forecast_mae"],"summary":{k:v for k,v in r["summary"].items() if k!="pairs"}},separators=(",",":")))
    print("RUNTIME_ENV="+json.dumps({"python":platform.python_version(),"system":platform.platform(),"processor":platform.processor()}))
