"""Stage-4 validation only: the held-out test set is not evaluated."""
import json
from pathlib import Path
from experiment import profile
from microgrid import Battery,optimize
from dispatch import check,rule_dispatch
from mpc import mpc_dispatch,train_seasonal,measured_profile,forecast_mae

def synthetic():
    rows=[]
    for n in (24,48,168):
        p={k:(v*(n//24)) for k,v in profile((17,23)).items()}
        b=Battery();r=mpc_dispatch(p,b);m=check(p,b,r)
        rows.append({"id":f"synthetic-{n}","profile":p,"report":r,"metrics":m})
    return rows

def validation(data):
    parts=data["days"]
    train=parts["train"];val=parts["validation"]
    seasonal=train_seasonal(train)
    b=Battery(4,.4,2,2)
    rows=[]
    for day in val[:2]:
        p=measured_profile(day,(17,23))
        reports={}
        for name,fn in (("causal_rule",lambda:rule_dispatch(p,b)),("causal_mpc",lambda:mpc_dispatch(p,b,seasonal=seasonal)),("perfect_foresight_milp",lambda:optimize(p,b))):
            r=fn();reports[name]={"report":r,"metrics":check(p,b,r)}
        rows.append({"date":day["date"],"profile":p,"reports":reports})
    return {"forecast":seasonal,"training_days":len(train),"validation_days":len(val),"validation_mae":forecast_mae(val,seasonal),"cases":rows,"holdout_evaluated":False}
if __name__=="__main__":
    a=synthetic();v=validation(json.loads(Path("measured-days.json").read_text()))
    Path("stage4-results.json").write_text(json.dumps({"synthetic":a,"validation":v},separators=(",",":"))+"\n")
    print("STAGE4="+json.dumps({"synthetic_steps":[len(r["report"]["steps"]) for r in a],"training_days":v["training_days"],"validation_mae":v["validation_mae"],"holdout_evaluated":False,"cases":[{"date":x["date"],"ens":{k:r["metrics"]["critical_unserved_kwh"] for k,r in x["reports"].items()}} for x in v["cases"]]}))
