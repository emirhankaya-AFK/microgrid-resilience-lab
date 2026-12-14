"""Generate plots from recorded results and current raw sizing evidence."""
import json
from pathlib import Path
def ens():
    d=json.loads(Path("docs/evidence/observed-results.json").read_text())["heldout"]["summary"]["policies"]
    v=[(k,d[k]["critical_ens_kwh"]) for k in ("causal_rule","causal_mpc","perfect_foresight_milp")]
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 660 240"><rect width="660" height="240" fill="white"/><text x="15" y="25" font-size="18">Held-out critical energy not served (kWh)</text>']
    for i,(k,x) in enumerate(v):
        y=48+52*i
        out.append(f'<text x="15" y="{y+17}" font-size="13">{k}</text><rect x="215" y="{y}" width="{350*x/max(z for _,z in v):.4f}" height="24" fill="#28627f"/><text x="580" y="{y+17}" font-size="13">{x:.3f}</text>')
    return "".join(out)+'<text x="15" y="228" font-size="12">80 attempts per policy; perfect foresight is an informational reference.</text></svg>\n'
def sizing(raw):
    rows=[]
    for c in raw["cases"]:
        if c["category"]!="sizing":continue
        for r in c["attempts"]:
            if r["metrics"]:rows.append(dict(capacity=c["battery"]["capacity"],initial=c["battery"]["initial"],ens=r["metrics"]["critical_unserved_kwh"],cost=r["report"]["operating_cost"],soc=r["metrics"]["terminal_soc_kwh"],policy=r["controller"]))
    for r in rows:
        # Descriptive raw operating cost, not equal-terminal economic comparison.
        keys=("capacity","ens","cost")
        r["nondominated"]=not any(all(z[k]<=r[k] for k in keys) and any(z[k]<r[k] for k in keys) for z in rows if z["initial"]/z["capacity"]==r["initial"]/r["capacity"])
    return rows
if __name__=="__main__":
    Path("docs/evidence/ens.svg").write_text(ens())
    rows=sizing(json.loads(Path("stage6-results.json").read_text()))
    Path("sizing-tradeoffs.json").write_text(json.dumps(rows,indent=2))
    print("SIZING_ROWS="+str(len(rows)))
