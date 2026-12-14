"""Lexicographic MILP dispatch for an idealized, single-bus microgrid.
Hourly energy (kWh) and average power (kW) with explicit timestep scaling.
No AC power-flow or physical hardware claims.
"""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import lil_matrix

@dataclass(frozen=True)
class Battery:
    capacity: float=40
    reserve: float=4
    initial: float=20
    max_kw: float=12
    eta_charge: float=.95
    eta_discharge: float=.95
    wear_cost: float=.02

FIELDS=('grid','charge','discharge','curtail','shed_critical','shed_flexible','soc','mode')

def inputs(profile,b,dt,terminal):
    a={k:np.asarray(profile[k],dtype=float) for k in ('critical','flexible','solar','tariff','grid_limit')}
    n=len(a['critical'])
    if not 1<=n<=168 or any(v.shape!=(n,) or not np.isfinite(v).all() or np.any(v<0) for v in a.values()):raise ValueError('Invalid nonnegative finite hourly profile (1–168 intervals)')
    vals=[b.capacity,b.reserve,b.initial,b.max_kw,b.eta_charge,b.eta_discharge,b.wear_cost,dt]
    if not np.isfinite(vals).all() or not (0<=b.reserve<=b.initial<=b.capacity and b.capacity>0 and b.max_kw>=0 and 0<b.eta_charge<=1 and 0<b.eta_discharge<=1 and b.wear_cost>=0 and 0<dt<=24):raise ValueError('Invalid battery or timestep')
    if terminal is not None and not (b.reserve<=terminal<=b.capacity):raise ValueError('Invalid terminal SOC')
    return a,n

def optimize(profile,b=Battery(),dt=1.,terminal=None):
    a,n=inputs(profile,b,dt,terminal);N=n*len(FIELDS)
    idx=lambda k,t:FIELDS.index(k)*n+t
    low=np.zeros(N);high=np.full(N,np.inf);integrality=np.zeros(N)
    for t in range(n):
        for k,v in [('grid',a['grid_limit'][t]),('charge',b.max_kw),('discharge',b.max_kw),('curtail',a['solar'][t]),('shed_critical',a['critical'][t]),('shed_flexible',a['flexible'][t]),('soc',b.capacity),('mode',1)]:high[idx(k,t)]=v
        low[idx('soc',t)]=b.reserve;integrality[idx('mode',t)]=1
    if terminal is not None:low[idx('soc',n-1)]=terminal
    rows=[];lo=[];hi=[]
    def add(coeff,l,u):rows.append(coeff);lo.append(l);hi.append(u)
    for t in range(n):
        # grid + solar - curtail + discharge - charge = served demand
        add({idx('grid',t):1,idx('curtail',t):-1,idx('discharge',t):1,idx('charge',t):-1,idx('shed_critical',t):1,idx('shed_flexible',t):1},a['critical'][t]+a['flexible'][t]-a['solar'][t],a['critical'][t]+a['flexible'][t]-a['solar'][t])
        e={idx('soc',t):1,idx('charge',t):-dt*b.eta_charge,idx('discharge',t):dt/b.eta_discharge}
        if t:e[idx('soc',t-1)]=-1
        add(e,b.initial if t==0 else 0,b.initial if t==0 else 0)
        add({idx('charge',t):1,idx('mode',t):-b.max_kw},-np.inf,0)
        add({idx('discharge',t):1,idx('mode',t):b.max_kw},-np.inf,b.max_kw)
    def solve(obj):
        M=lil_matrix((len(rows),N))
        for i,row in enumerate(rows):
            for j,v in row.items():M[i,j]=v
        res=milp(obj,integrality=integrality,bounds=Bounds(low,high),constraints=LinearConstraint(M.tocsr(),lo,hi),options={'time_limit':15,'mip_rel_gap':0.0})
        if res.status!=0:raise RuntimeError(f'No certified optimal solution: status={res.status}: {res.message}')
        return res
    # Exact priorities up to explicit numerical tolerance; no economic trade for critical service.
    goals=[]
    for k in ('shed_critical','shed_flexible'):
        c=np.zeros(N);c[FIELDS.index(k)*n:(FIELDS.index(k)+1)*n]=dt
        res=solve(c);v=max(0,float(res.fun));goals.append(v)
        add({i:float(c[i]) for i in np.flatnonzero(c)},-np.inf,v+1e-6)
    c=np.zeros(N);c[:n]=a['tariff']*dt
    c[n:3*n]=b.wear_cost*dt
    res=solve(c)
    out={k:[float(x) for x in res.x[i*n:(i+1)*n]] for i,k in enumerate(FIELDS)}
    result={'dispatch':out,'critical_unserved_kwh':sum(out['shed_critical'])*dt,'flexible_unserved_kwh':sum(out['shed_flexible'])*dt,'operating_cost':float(res.fun),'objective_optima':goals,'solver_status':'optimal','dt_hours':dt}
    verify(profile,b,result,terminal)
    return result

def verify(profile,b,result,terminal=None,tol=5e-6):
    """Independent scalar verifier for energy balance, bounds and exclusivity."""
    dt=result['dt_hours'];a,n=inputs(profile,b,dt,terminal);d=result['dispatch'];prev=b.initial
    if any(len(d[k])!=n or not all(np.isfinite(d[k])) for k in FIELDS):raise AssertionError('Invalid dispatch length or values')
    cost=0
    for t in range(n):
        g,c,q,w,sc,sf,s,m=(d[k][t] for k in FIELDS)
        limits=(a['grid_limit'][t],b.max_kw,b.max_kw,a['solar'][t],a['critical'][t],a['flexible'][t],b.capacity,1)
        for val,cap in zip((g,c,q,w,sc,sf,s,m),limits):assert -tol<=val<=cap+tol
        assert s>=b.reserve-tol and min(abs(m),abs(m-1))<=tol
        assert c<=b.max_kw*m+tol and q<=b.max_kw*(1-m)+tol
        assert abs(g+a['solar'][t]-w+q-c-a['critical'][t]-a['flexible'][t]+sc+sf)<=tol
        assert abs(s-(prev+dt*(b.eta_charge*c-q/b.eta_discharge)))<=tol
        prev=s;cost+=dt*(g*a['tariff'][t]+b.wear_cost*(c+q))
    assert terminal is None or prev>=terminal-tol
    assert abs(cost-result['operating_cost'])<=tol
    for k,key in [('shed_critical','critical_unserved_kwh'),('shed_flexible','flexible_unserved_kwh')]:assert abs(sum(d[k])*dt-result[key])<=tol
    return True
