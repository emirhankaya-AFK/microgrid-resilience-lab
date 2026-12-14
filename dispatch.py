"""Causal rule baseline and independent scalar checks for the V2 dispatch reports."""
import math,re,time
from dataclasses import asdict
from microgrid import Battery,FIELDS,inputs,optimize

PROFILE_FIELDS=("critical","flexible","solar","tariff","grid_limit")
TOL=5e-6

def check(profile,b,r,terminal=None):
    """Scalar verification independent of the MILP constraint matrix."""
    a,n=inputs(profile,b,r["dt_hours"],terminal)
    d=r["dispatch"];dt=r["dt_hours"];prev=b.initial
    assert set(d)==set(FIELDS)
    assert all(len(d[k])==n for k in FIELDS)
    sums={"critical_unserved_kwh":0.,"flexible_unserved_kwh":0.,"import_cost":0.,"throughput_cost":0.,"grid_kwh":0.,"pv_used_kwh":0.,"curtailed_kwh":0.,"throughput_kwh":0.}
    for t in range(n):
        g,c,q,w,sc,sf,s,m=(d[k][t] for k in FIELDS)
        caps=(a["grid_limit"][t],b.max_kw,b.max_kw,a["solar"][t],a["critical"][t],a["flexible"][t],b.capacity,1)
        for v,cap in zip((g,c,q,w,sc,sf,s,m),caps):assert math.isfinite(v) and -TOL<=v<=cap+TOL
        assert min(abs(m),abs(m-1))<=TOL and s>=b.reserve-TOL
        assert min(c,q)<=TOL
        assert c<=b.max_kw*m+TOL and q<=b.max_kw*(1-m)+TOL
        assert abs(g+a["solar"][t]-w+q-c-(a["critical"][t]-sc)-(a["flexible"][t]-sf))<=TOL
        assert abs(s-prev-dt*(b.eta_charge*c-q/b.eta_discharge))<=TOL
        if a["grid_limit"][t]==0:assert abs(g)<=TOL
        sums["critical_unserved_kwh"]+=sc*dt;sums["flexible_unserved_kwh"]+=sf*dt
        sums["import_cost"]+=g*a["tariff"][t]*dt;sums["throughput_cost"]+=(c+q)*b.wear_cost*dt
        sums["grid_kwh"]+=g*dt;sums["pv_used_kwh"]+=(a["solar"][t]-w)*dt
        sums["curtailed_kwh"]+=w*dt;sums["throughput_kwh"]+=(c+q)*dt
        prev=s
    assert terminal is None or prev>=terminal-TOL
    for k in ("critical_unserved_kwh","flexible_unserved_kwh"):assert abs(sums[k]-r[k])<=TOL
    assert abs(sums["import_cost"]+sums["throughput_cost"]-r["operating_cost"])<=TOL
    for k in ("critical","flexible"):
        total=float(sum(a[k])*dt)
        sums[k+"_demand_kwh"]=total
        sums[k+"_served_fraction"]=1-sums[k+"_unserved_kwh"]/total if total else None
    sums.update(terminal_soc_kwh=prev,net_battery_energy_kwh=prev-b.initial,equivalent_full_cycles=sums["throughput_kwh"]/(2*b.capacity))
    return sums

def rule_step(observation,b,soc,dt=1.):
    """Only current scalar observations; solar first, grid next, battery last.
    Charge from surplus PV only. No foresight, export, grid arbitrage or grid charging.
    """
    a,_=inputs({k:[observation[k]] for k in PROFILE_FIELDS},b,dt,None)
    if not math.isfinite(soc) or not b.reserve-TOL<=soc<=b.capacity+TOL:raise ValueError("Invalid current SOC")
    cr,fl,pv,_,lim=(float(a[k][0]) for k in PROFILE_FIELDS)
    deficit=max(0.,cr+fl-pv);g=min(lim,deficit)
    q=min(b.max_kw,max(0.,(soc-b.reserve)*b.eta_discharge/dt),max(0.,deficit-g))
    surplus=max(0.,pv-cr-fl)
    c=min(b.max_kw,surplus,max(0.,(b.capacity-soc)/(dt*b.eta_charge)))
    supply=pv+g+q-c
    sc=max(0.,cr-supply);sf=max(0.,fl-max(0.,supply-cr))
    w=max(0.,supply-cr-fl)
    return dict(grid=g,charge=c,discharge=q,curtail=w,shed_critical=sc,shed_flexible=sf,soc=soc+dt*(c*b.eta_charge-q/b.eta_discharge),mode=int(c>0))

def rule_dispatch(profile,b=Battery(),dt=1.):
    a,n=inputs(profile,b,dt,None);d={k:[] for k in FIELDS};soc=b.initial
    for t in range(n):
        row=rule_step({k:a[k][t] for k in PROFILE_FIELDS},b,soc,dt);soc=row["soc"]
        for k in FIELDS:d[k].append(row[k])
    r=dict(dispatch=d,dt_hours=dt,critical_unserved_kwh=sum(d["shed_critical"])*dt,flexible_unserved_kwh=sum(d["shed_flexible"])*dt,operating_cost=sum(dt*(d["grid"][t]*a["tariff"][t]+b.wear_cost*(d["charge"][t]+d["discharge"][t])) for t in range(n)),solver_status="rule_feasible")
    check(profile,b,r);return r

def attempt(case_id,controller,profile,b,dt=1.,terminal=None):
    start=time.perf_counter()
    row={"case_id":case_id,"controller":controller,"battery":asdict(b),"terminal_minimum":terminal,"profile":profile,"failure_stage":None,"reason":None}
    stage="dispatch"
    try:
        if controller=="perfect_foresight_milp":r=optimize(profile,b,dt,terminal)
        elif controller=="causal_rule":
            if terminal is not None:raise ValueError("Rule controller does not enforce a future terminal target")
            r=rule_dispatch(profile,b,dt)
        else:raise ValueError("Unknown controller")
        stage="independent_verification"
        row.update(report=r,metrics=check(profile,b,r,terminal),status=r["solver_status"])
    except (ValueError,RuntimeError,AssertionError) as e:
        m=re.search(r"status=(\d+)",str(e))
        status={"1":"solver_limit","2":"infeasible","3":"unbounded","4":"solver_error"}.get(m.group(1),"failure") if m else "invalid_input" if isinstance(e,ValueError) else "verification_failure" if stage=="independent_verification" else "failure"
        row.update(status=status,report=None,metrics=None,failure_stage=stage,reason=str(e) or type(e).__name__)
    row["elapsed_ms"]=(time.perf_counter()-start)*1000
    return row
