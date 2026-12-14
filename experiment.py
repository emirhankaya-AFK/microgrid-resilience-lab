"""Fixed synthetic scenarios; perfect-foresight results, not field data."""
import json, math
from pathlib import Path
from dataclasses import asdict
from microgrid import Battery,optimize

def profile(outage=None,solar_scale=1.,demand_scale=1.):
    return dict(critical=[round(demand_scale*(3+(.6 if 8<=t<=18 else 0)),3) for t in range(24)],flexible=[round(demand_scale*(2+(2 if 17<=t<=22 else 0)),3) for t in range(24)],solar=[round(solar_scale*16*max(0,math.sin(math.pi*(t-6)/12)),3) for t in range(24)],tariff=[.35 if 17<=t<=22 else .10 if t<6 else .20 for t in range(24)],grid_limit=[0 if outage and outage[0]<=t<outage[1] else 25 for t in range(24)])

def run():
    cases=[]
    for name,kw in [('normal',{}),('evening_outage',{'outage':(17,23)}),('day_outage',{'outage':(9,16)}),('low_solar_outage',{'outage':(17,23),'solar_scale':.25}),('high_load_outage',{'outage':(17,23),'demand_scale':1.5}),('extended_outage',{'outage':(8,24),'solar_scale':.3}),('severe_outage',{'outage':(0,24),'solar_scale':0.})]:
        p=profile(**kw);reports={}
        for label,b in [('battery',Battery()),('no_battery',Battery(capacity=1,reserve=0,initial=0,max_kw=0))]:
            reports[label]={'battery':asdict(b),**optimize(p,b)}
        cases.append({'name':name,'profile':p,'reports':reports})
    return {'schema_version':1,'assumptions':'Synthetic 24-hour profiles; known future load, solar and outages; no AC network model; currency arbitrary.', 'cases':cases}
if __name__=='__main__':
    r=run();Path('results.json').write_text(json.dumps(r,indent=2)+'\n')
    for c in r['cases']:
        print(c['name'],{k:round(v['critical_unserved_kwh'],3) for k,v in c['reports'].items()})
