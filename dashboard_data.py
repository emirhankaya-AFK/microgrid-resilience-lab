"""Generate labeled replay data and independent browser-rule fixtures."""
import base64,hashlib,json
from pathlib import Path
from microgrid import Battery
from resilience import case,evaluate,stress
from mpc import measured_profile
from reproduce import normalize
def build(data):
    rows=[]
    v1=json.loads(Path("baseline/v1-results.json").read_text())
    for old in v1["cases"]:
        c=case(old["name"],"synthetic_v1",old["profile"])
        rows.append({**c,"input_source":"synthetic V1 profile","reports":{p:normalize(evaluate(c,p)) for p in ("causal_rule","causal_mpc","perfect_foresight_milp")}})
    d=data["days"]["test"][0]
    for label,outage in [("normal",None),("unannounced_outage",(16,22))]:
        c=case(d["date"]+"-"+label,label,measured_profile(d,outage),Battery(4,.4,2,2))
        rows.append({**c,"input_source":"OPSD measured PV/derived load; simulated outage, battery and tariff","reports":{p:normalize(evaluate(c,p)) for p in ("causal_rule","causal_mpc","perfect_foresight_milp")}})
    return {"schema_version":2,"metadata":{"source_sha256":data["manifest"]["sha256"],"source_license":"CC BY 4.0","scope":"Simulated dispatch and separate AC diagnostic; no physical validation","information":"MPC and MILP are precomputed; custom runs use local causal rule."},"scenarios":rows,"selected_scenario":0,"selected_policy":"causal_rule"}
def main():
    r=build(json.loads(Path("measured-days.json").read_text()))
    raw=(json.dumps(r,separators=(",",":"),allow_nan=False)+"\n").encode()
    Path("dashboard.json").write_bytes(raw)
    fixtures=[{"case":c,"expected":normalize(evaluate(c,"causal_rule"))} for c in list(stress())[:12]]
    assert all(x["expected"]["report"] is not None for x in fixtures)
    Path("browser-fixtures.json").write_text(json.dumps(fixtures,separators=(",",":"),allow_nan=False))
    print("DASHBOARD_SHA256="+hashlib.sha256(raw).hexdigest())
    # Emit chunked source for exact artifact import; source is public synthetic/attributed input data.
    data=base64.b64encode(raw).decode()
    for i in range(0,len(data),4096):print("DASHBOARD_B64="+data[i:i+4096])
    print("DASHBOARD_CASES="+str(len(r["scenarios"])))
if __name__=="__main__":main()
