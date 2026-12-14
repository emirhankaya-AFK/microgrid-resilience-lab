"""Fixed synthetic stress and sizing study. Retain every attempt and AC diagnostic."""
import json,math,re,time,statistics
from dataclasses import asdict,replace
from pathlib import Path
from collections import Counter
from experiment import profile
from microgrid import Battery,optimize
from dispatch import check,rule_dispatch
from mpc import mpc_dispatch
from network import audit
POLICIES=("causal_rule","causal_mpc")
def case(id,category,p,b=Battery(),error=0.,announced=False,terminal=None):
    return {"id":id,"category":category,"profile":p,"battery":asdict(b),"forecast_error":error,"announced":announced,"terminal_minimum":terminal}
def stress():
    for i in range(4):
        yield case(f"long-{i}","long_outage",profile((4+i,24),solar_scale=.4))
        p=profile()
        for h in range(24):
            if 3+i<=h<8+i or 16<=h<21+i:p["grid_limit"][h]=0
        yield case(f"consecutive-{i}","consecutive_outage",p)
        yield case(f"pv-{i}","low_pv",profile((17,23),solar_scale=.1*i))
        p=profile((17,23))
        for h in range(17+i,21+i):
            p["critical"][h]*=2;p["flexible"][h]*=2
        yield case(f"surge-{i}","load_surge",p)
        yield case(f"soc-{i}","low_soc",profile((0,8)),replace(Battery(),initial=4+2*i))
        yield case(f"error-{i}","forecast_error",profile((14+i,23),solar_scale=.5),error=.3,announced=bool(i%2))
def error_cases():
    for i in range(12):
        for e in (0.,.1,.3):
            yield case(f"forecast-{i}-{e}","forecast_magnitude",profile((8+i%6,21+i%3),solar_scale=.3+.15*(i%4),demand_scale=1+.2*(i//4)),error=e,announced=bool(i%2))
def sizing():
    for cap in (10,20,40,80):
        for frac in (.2,.5,.8):
            b=Battery(cap,cap*.1,cap*frac,12)
            yield case(f"size-{cap}-{frac}","sizing",profile((12,24),solar_scale=.3),b)
def durations():
    for duration in (2,6,12,24):
        yield case(f"duration-{duration}","duration",profile((24-duration,24),solar_scale=0.),Battery(),announced=True)
    # Infeasible terminal target under a full-day blackout. Retain separate oracle attempt.
    yield case("terminal-impossible","infeasible_terminal",profile((0,24),solar_scale=0.),Battery(),terminal=40)
def evaluate(c,policy,seasonal=None):
    start=time.perf_counter();stage="dispatch"
    row={"case_id":c["id"],"category":c["category"],"controller":policy,"failure_stage":None,"reason":None,"status":None,"report":None,"metrics":None,"network":None}
    p=c["profile"];b=Battery(**c["battery"])
    try:
        if policy=="causal_rule":r=rule_dispatch(p,b)
        elif policy=="causal_mpc":r=mpc_dispatch(p,b,seasonal=seasonal,announced=p["grid_limit"] if c["announced"] else None,error=c["forecast_error"])
        elif policy=="perfect_foresight_milp":r=optimize(p,b,terminal=c["terminal_minimum"])
        else:raise ValueError("Unknown controller")
        stage="energy_verification";m=check(p,b,r,c["terminal_minimum"])
        pv=sum(p["solar"])*r["dt_hours"];m["pv_available_kwh"]=pv;m["renewable_utilization"]=m["pv_used_kwh"]/pv if pv else None
        stage="network_validation";ac=audit(p,r)
        assert len(ac)==len(p["critical"])
        row.update(status=r["solver_status"],report=r,metrics=m,network=ac,network_counts=dict(Counter(x["status"] for x in ac)))
    except (ValueError,RuntimeError,AssertionError) as e:
        m=re.search(r"status=(\d+)",str(e))
        status={"1":"solver_limit","2":"infeasible","3":"unbounded","4":"solver_error"}.get(m.group(1),"failure") if m else "invalid_input" if isinstance(e,ValueError) else "verification_failure" if isinstance(e,AssertionError) else "failure"
        row.update(status=status,failure_stage=stage,reason=str(e) or type(e).__name__)
    row["elapsed_ms"]=(time.perf_counter()-start)*1000
    return row
def run():
    cases=[]
    for c in [*stress(),*error_cases(),*sizing(),*durations()]:
        controllers=("perfect_foresight_milp",) if c["terminal_minimum"] is not None else POLICIES
        cases.append({**c,"attempts":[evaluate(c,k) for k in controllers]})
    return cases
def summarize(cases):
    rows=[r for c in cases for r in c["attempts"]];pairs=[]
    for c in cases:
        if len(c["attempts"])!=2:continue
        a,b=c["attempts"]
        if not a["metrics"] or not b["metrics"]:continue
        diff=b["metrics"]["critical_unserved_kwh"]-a["metrics"]["critical_unserved_kwh"]
        same=abs(a["metrics"]["terminal_soc_kwh"]-b["metrics"]["terminal_soc_kwh"])<=5e-6
        pairs.append({"id":c["id"],"category":c["category"],"ens_difference":diff,"cost_comparable":same,"cost_difference":b["report"]["operating_cost"]-a["report"]["operating_cost"] if same else None})
    failures=[r for r in rows if r["report"] is None]
    assert all(r["failure_stage"] and r["reason"] for r in failures)
    return {"cases":len(cases),"attempts":len(rows),"statuses":dict(Counter(r["status"] for r in rows)),"categories":dict(Counter(c["category"] for c in cases)),"mpc_better":sum(x["ens_difference"]<-5e-6 for x in pairs),"rule_better":sum(x["ens_difference"]>5e-6 for x in pairs),"ties":sum(abs(x["ens_difference"])<=5e-6 for x in pairs),"network_counts":dict(Counter(z["status"] for r in rows for z in (r["network"] or []))),"pairs":pairs,"failures":[{k:r[k] for k in ("case_id","controller","status","failure_stage","reason")} for r in failures]}
if __name__=="__main__":
    c=run();s=summarize(c)
    Path("stage6-results.json").write_text(json.dumps({"cases":c,"summary":s},separators=(",",":"))+"\n")
    print("STAGE6="+json.dumps({k:v for k,v in s.items() if k!="pairs"}))
