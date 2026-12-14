"""Balanced three-bus radial AC power flow, separate from energy dispatch.
Three-phase totals; per-unit impedance on 400 V line-line, 100 kVA base.
"""
import math,cmath
BASE_KVA=100.
BASE_KV=.4
Z_BASE=BASE_KV**2*1000/BASE_KVA
I_BASE_KA=BASE_KVA/(math.sqrt(3)*BASE_KV*1000)
LINES=((.12,.08,.12),(.16,.09,.08)) # total R, X [ohm], rating [kA]
PF=.95
def classify(v,loading):
    return [f"voltage_bus_{i}" for i,x in enumerate(v) if not .95<=x<=1.05]+[f"thermal_line_{i}" for i,x in enumerate(loading) if x>100.]
def solve(pq,lines=LINES,max_iter=200):
    if len(pq)!=2 or any(not math.isfinite(x.real) or not math.isfinite(x.imag) for x in pq):raise ValueError("Two finite complex PQ loads required")
    if len(lines)!=2 or any(len(x)!=3 or not all(math.isfinite(v) and v>0 for v in x) for x in lines):raise ValueError("Invalid lines")
    z=[complex(r,x)/Z_BASE for r,x,_ in lines];s=[q/BASE_KVA for q in pq];v=[1+0j,1+0j,1+0j]
    for it in range(max_iter):
        if min(abs(x) for x in v)<1e-8:break
        i2=(s[1]/v[2]).conjugate();i1=(s[0]/v[1]).conjugate()+i2
        nxt=[1+0j,1-z[0]*i1,1-z[0]*i1-z[1]*i2]
        if max(abs(a-b) for a,b in zip(v,nxt))<=1e-11:
            v=nxt;break
        v=nxt
    else:return {"status":"nonconverged","reason":"iteration_limit","iterations":max_iter}
    if min(abs(x) for x in v)<1e-8:return {"status":"nonconverged","reason":"near_zero_voltage","iterations":it+1}
    i2=(s[1]/v[2]).conjugate();i1=(s[0]/v[1]).conjugate()+i2
    residual=max(abs(v[1]-1+z[0]*i1),abs(v[2]-v[1]+z[1]*i2))
    if residual>1e-9:return {"status":"nonconverged","reason":"residual","iterations":it+1}
    slack=i1.conjugate()*BASE_KVA
    losses=sum(abs(i)**2*r for i,r in zip([i1,i2],z))*BASE_KVA
    assert abs(slack-sum(pq)-losses)<1e-6
    vm=list(map(abs,v));loading=[100*abs(i)*I_BASE_KA/l[2] for i,l in zip([i1,i2],lines)]
    violations=classify(vm,loading)
    return {"status":"violation" if violations else "feasible","voltages_pu":vm,"loading_percent":loading,"slack_p_kw":slack.real,"slack_q_kvar":slack.imag,"loss_p_kw":losses.real,"loss_q_kvar":losses.imag,"violations":violations,"iterations":it+1,"residual_pu":residual}

def audit(profile,report):
    d=report["dispatch"];rows=[];qfactor=math.tan(math.acos(PF))
    for t in range(len(d["soc"])):
        # Bus 1: critical load, battery, PV. Bus 2: flexible load.
        cr=profile["critical"][t]-d["shed_critical"][t]
        fl=profile["flexible"][t]-d["shed_flexible"][t]
        pv=profile["solar"][t]-d["curtail"][t]
        a=complex(cr+d["charge"][t]-d["discharge"][t]-pv,cr*qfactor)
        b=complex(fl,fl*qfactor)
        r=solve([a,b]);r.update(interval=t,scheduled_grid_kw=d["grid"][t],grid_limit_kw=profile["grid_limit"][t])
        # An ideal slack still solves the AC diagnostic during islanding; it
        # is NOT an available physical source. Expose unmodeled slack P/Q.
        if r["status"]!="nonconverged":
            r["slack_mismatch_kw"]=r["slack_p_kw"]-d["grid"][t]
            if r["slack_p_kw"]>profile["grid_limit"][t]+5e-6 or r["slack_p_kw"]<-5e-6:r["violations"].append("slack_grid_limit")
            if profile["grid_limit"][t]==0 and abs(r["slack_q_kvar"])>5e-6:r["violations"].append("island_reactive_support_unmodeled")
            if abs(r["slack_mismatch_kw"])>5e-6:r["violations"].append("dispatch_network_loss_mismatch")
            if r["violations"]:r["status"]="violation"
        rows.append(r)
    return rows
