"""Causal receding-horizon dispatch with explicit forecast information boundary."""
import math,time
from dataclasses import replace,asdict
from microgrid import Battery,FIELDS,inputs,optimize
from dispatch import PROFILE_FIELDS,check,rule_step

HORIZON=6

def train_seasonal(days):
    if not days:raise ValueError("Empty training set")
    # Fixed hour-of-day mean, fitted only on chronological training days.
    return {k:[sum(d["hours"][h][k+"_kw"] for d in days)/len(days) for h in range(24)] for k in ("load","solar")}

def measured_profile(day,outage=None):
    load=[r["load_kw"] for r in day["hours"]]
    return dict(critical=[.4*x for x in load],flexible=[.6*x for x in load],solar=[r["solar_kw"] for r in day["hours"]],tariff=[.35 if 17<=t<=22 else .10 if t<6 else .20 for t in range(24)],grid_limit=[0. if outage and outage[0]<=t<outage[1] else 10. for t in range(24)])

def forecast(observation,t,n,seasonal,tariffs,announced=None,error=0.):
    # n, tariff schedule and announced limits are public design information.
    # Future realized actual load, solar and unannounced limits are absent.
    horizon=min(HORIZON,n-t)
    out={k:[float(observation[k])] for k in PROFILE_FIELDS}
    for j in range(1,horizon):
        h=(t+j)%24
        if seasonal is None:
            cr,fl,pv=(float(observation[k]) for k in ("critical","flexible","solar"))
        else:
            load=seasonal["load"][h]
            cr,fl,pv=.4*load,.6*load,seasonal["solar"][h]
        out["critical"].append(cr*(1+error));out["flexible"].append(fl*(1+error));out["solar"].append(pv*(1-error))
        out["tariff"].append(float(tariffs[t+j]))
        out["grid_limit"].append(float(announced[t+j]) if announced is not None else float(observation["grid_limit"]))
    return out

def mpc_dispatch(profile,b=Battery(),dt=1.,seasonal=None,announced=None,error=0.):
    a,n=inputs(profile,b,dt,None)
    if not math.isfinite(error) or not 0<=error<=.3:raise ValueError("Invalid forecast error")
    if announced is not None and (len(announced)!=n or any(not math.isfinite(x) or x<0 for x in announced)):raise ValueError("Invalid published grid schedule")
    d={k:[] for k in FIELDS};soc=b.initial;steps=[]
    for t in range(n):
        obs={k:float(a[k][t]) for k in PROFILE_FIELDS}
        f=forecast(obs,t,n,seasonal,a["tariff"],announced,error)
        # First interval uses actual current observation, not an unseen future value.
        state=replace(b,initial=soc);start=time.perf_counter()
        try:r=optimize(f,state,dt)
        except (RuntimeError,AssertionError,ValueError) as e:
            raise RuntimeError(f"MPC step={t}: {e}") from e
        row={k:r["dispatch"][k][0] for k in FIELDS}
        # Carry physical SOC, including efficiency; only floating boundary noise is clipped.
        next_soc=soc+dt*(b.eta_charge*row["charge"]-row["discharge"]/b.eta_discharge)
        if not b.reserve-5e-6<=next_soc<=b.capacity+5e-6:raise AssertionError("MPC state bound")
        soc=min(b.capacity,max(b.reserve,next_soc));row["soc"]=soc
        for k in FIELDS:d[k].append(row[k])
        steps.append({"t":t,"forecast":f,"elapsed_ms":(time.perf_counter()-start)*1000,"status":r["solver_status"]})
    result=dict(dispatch=d,dt_hours=dt,critical_unserved_kwh=sum(d["shed_critical"])*dt,flexible_unserved_kwh=sum(d["shed_flexible"])*dt,operating_cost=sum(dt*(d["grid"][t]*a["tariff"][t]+b.wear_cost*(d["charge"][t]+d["discharge"][t])) for t in range(n)),solver_status="mpc_feasible",steps=steps)
    check(profile,b,result);return result

def forecast_mae(days,seasonal):
    totals={k:{"persistence":0.,"seasonal":0.,"count":0} for k in ("load","solar")}
    for day in days:
        for t in range(1,24):
            for k,r in totals.items():
                actual=day["hours"][t][k+"_kw"]
                r["persistence"]+=abs(actual-day["hours"][t-1][k+"_kw"])
                r["seasonal"]+=abs(actual-seasonal[k][t]);r["count"]+=1
    return {k:{"persistence_mae_kw":r["persistence"]/r["count"],"seasonal_mae_kw":r["seasonal"]/r["count"],"count":r["count"]} for k,r in totals.items()}
