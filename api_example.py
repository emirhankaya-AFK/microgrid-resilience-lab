from microgrid import Battery,optimize
from dispatch import rule_dispatch,check
from mpc import mpc_dispatch
from experiment import profile
p=profile((17,23));b=Battery()
for fn in (rule_dispatch,mpc_dispatch,optimize):
    r=fn(p,b);print(fn.__name__,check(p,b,r)["critical_unserved_kwh"])
