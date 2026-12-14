"""Independent exhaustive integer microcase oracle, unit efficiency, 2–3 intervals.
Enumerate physical grid/charge/discharge/curtail flows, then allocate supply
to critical load first. Integer extreme points exist for these unit-flow cases.
"""
import itertools,random
from microgrid import Battery,optimize
from dispatch import check

def enumerate_optimum(p,b,terminal=None):
    n=len(p["critical"]);best=None
    def rec(t,soc,objective):
        nonlocal best
        if t==n:
            if terminal is None or soc>=terminal:
                if best is None or objective<best:best=objective
            return
        for g,delta,w in itertools.product(range(p["grid_limit"][t]+1),range(-b.max_kw,b.max_kw+1),range(p["solar"][t]+1)):
            ns=soc+delta
            if not b.reserve<=ns<=b.capacity:continue
            supply=g+p["solar"][t]-w-delta
            cr,fl=p["critical"][t],p["flexible"][t]
            if not 0<=supply<=cr+fl:continue
            sc=max(0,cr-supply);sf=max(0,fl-max(0,supply-cr))
            rec(t+1,ns,(objective[0]+sc,objective[1]+sf,objective[2]+g*p["tariff"][t]+abs(delta)*b.wear_cost))
    rec(0,b.initial,(0,0,0));return best

def fixtures():
    rng=random.Random(12601)
    for i in range(24):
        n=2+i%2
        p={k:[rng.randrange(3) for _ in range(n)] for k in ("critical","flexible","solar","grid_limit")}
        p["tariff"]=[rng.randrange(1,4) for _ in range(n)]
        b=Battery(3,0,i%4,2,1,1,1)
        yield i,p,b
def run():
    rows=[]
    for i,p,b in fixtures():
        expected=enumerate_optimum(p,b);assert expected is not None
        r=optimize(p,b);check(p,b,r)
        got=(r["critical_unserved_kwh"],r["flexible_unserved_kwh"],r["operating_cost"])
        assert all(abs(x-y)<=1e-5 for x,y in zip(expected,got)),(i,expected,got)
        rows.append({"id":i,"expected":expected,"actual":got})
    return rows
