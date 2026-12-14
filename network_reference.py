"""Independent pandapower Newton-Raphson cross-check on fixed fixtures."""
import json
from pathlib import Path
from collections import Counter
from network import solve,audit,LINES,BASE_KVA,BASE_KV
from experiment import profile
from microgrid import Battery,optimize
from dispatch import rule_dispatch
from mpc import mpc_dispatch
def reference(pq,lines=LINES):
    import pandapower as pp
    net=pp.create_empty_network(sn_mva=BASE_KVA/1000)
    bs=[pp.create_bus(net,vn_kv=BASE_KV) for _ in range(3)]
    pp.create_ext_grid(net,bs[0],vm_pu=1.,va_degree=0.)
    for i,(r,x,amp) in enumerate(lines):
        pp.create_line_from_parameters(net,bs[i],bs[i+1],length_km=1.,r_ohm_per_km=r,x_ohm_per_km=x,c_nf_per_km=0.,max_i_ka=amp)
    for i,s in enumerate(pq):
        pp.create_load(net,bs[i+1],p_mw=s.real/1000,q_mvar=s.imag/1000)
    pp.runpp(net,algorithm="nr",numba=False,tolerance_mva=1e-11,max_iteration=100,calculate_voltage_angles=True)
    assert net.converged
    return {"voltages_pu":net.res_bus.vm_pu.tolist(),"slack_p_kw":float(net.res_ext_grid.p_mw.iloc[0])*1000,"slack_q_kvar":float(net.res_ext_grid.q_mvar.iloc[0])*1000,"loading_percent":net.res_line.loading_percent.tolist()}
def run():
    refs=[]
    for name,pq in [("nominal",[10+3j,15+5j]),("zero",[0j,0j]),("reverse",[-12+1j,5+2j]),("heavy",[20+8j,35+15j])]:
        a=solve(pq);b=reference(pq);assert a["status"]!="nonconverged"
        errors={"v_pu":max(abs(x-y) for x,y in zip(a["voltages_pu"],b["voltages_pu"])),"p_kw":abs(a["slack_p_kw"]-b["slack_p_kw"]),"q_kvar":abs(a["slack_q_kvar"]-b["slack_q_kvar"])}
        assert errors["v_pu"]<=1e-4 and errors["p_kw"]<=.001*BASE_KVA and errors["q_kvar"]<=.001*BASE_KVA,(name,errors)
        refs.append({"name":name,"actual":a,"reference":b,"errors":errors})
    schedules=[]
    for case,p in [("normal",profile()),("outage",profile((17,23))),("surge",profile(demand_scale=4))]:
        for policy,fn in [("rule",rule_dispatch),("mpc",mpc_dispatch),("milp",optimize)]:
            r=fn(p,Battery());rows=audit(p,r)
            schedules.append({"case":case,"policy":policy,"intervals":rows})
    counts=Counter(x["status"] for s in schedules for x in s["intervals"])
    return {"reference_cases":refs,"schedules":schedules,"counts":dict(counts)}
if __name__=="__main__":
    r=run();Path("stage5-results.json").write_text(json.dumps(r,indent=2)+"\n")
    print("STAGE5="+json.dumps({"reference":[{"name":x["name"],"errors":x["errors"]} for x in r["reference_cases"]],"counts":r["counts"]}))
