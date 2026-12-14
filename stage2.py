"""Matched synthetic policy comparison; original V1 outputs are untouched."""
import json
from pathlib import Path
from experiment import profile
from microgrid import Battery
from dispatch import attempt
from oracle import run as oracle
CASES=[("normal",{}),("evening_outage",{"outage":(17,23)}),("day_outage",{"outage":(9,16)}),("low_solar",{"outage":(17,23),"solar_scale":.25}),("high_load",{"outage":(17,23),"demand_scale":1.5}),("extended",{"outage":(8,24),"solar_scale":.3}),("severe",{"outage":(0,24),"solar_scale":0.})]
def run():
    rows=[]
    for name,kw in CASES:
        p=profile(**kw);b=Battery()
        pair=[attempt(name,c,p,b) for c in ("causal_rule","perfect_foresight_milp")]
        assert all(x["report"] is not None for x in pair),pair
        a,o=pair
        assert o["metrics"]["critical_unserved_kwh"]<=a["metrics"]["critical_unserved_kwh"]+5e-6
        same=abs(a["metrics"]["terminal_soc_kwh"]-o["metrics"]["terminal_soc_kwh"])<=5e-6
        rows.append({"case":name,"attempts":pair,"critical_ens_difference_kwh":o["metrics"]["critical_unserved_kwh"]-a["metrics"]["critical_unserved_kwh"],"cost_comparable":same,"cost_difference":o["report"]["operating_cost"]-a["report"]["operating_cost"] if same else None})
    return {"oracle":oracle(),"cases":rows,"information":"MILP knows actual future; causal rule sees current only. No controller superiority claim under equal information; cost differences omitted for unequal terminal SOC."}
if __name__=="__main__":
    d=run();Path("stage2-results.json").write_text(json.dumps(d,indent=2)+"\n")
    print("STAGE2="+json.dumps({"oracle_cases":len(d["oracle"]),"pairs":len(d["cases"]),"cases":[{"case":x["case"],"rule_ens":x["attempts"][0]["metrics"]["critical_unserved_kwh"],"milp_ens":x["attempts"][1]["metrics"]["critical_unserved_kwh"],"cost_comparable":x["cost_comparable"]} for x in d["cases"]]}))
