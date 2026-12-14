// Local causal rule, with independent Python parity tests. No network requests.
export const FIELDS=['critical','flexible','solar','tariff','grid_limit'];
const D=['grid','charge','discharge','curtail','shed_critical','shed_flexible','soc','mode'];
const TOL=5e-6, bound=(x,lo,hi)=>typeof x==='number'&&Number.isFinite(x)&&x>=lo&&x<=hi;
export function validate(c){
 const p=c.profile,b=c.battery,dt=c.dt_hours??1,n=p?.critical?.length;
 if(!Number.isInteger(n)||n<1||n>168||!bound(dt,.001,24)||!b)throw Error('Invalid intervals, timestep or battery');
 for(const k of FIELDS)if(!Array.isArray(p[k])||p[k].length!==n||!p[k].every(x=>bound(x,0,100000)))throw Error('Invalid '+k);
 for(const k of ['capacity','reserve','initial','max_kw','eta_charge','eta_discharge','wear_cost'])if(!bound(b[k],0,100000))throw Error('Invalid '+k);
 if(!(b.capacity>0&&b.reserve<=b.initial&&b.initial<=b.capacity&&b.eta_charge>0&&b.eta_charge<=1&&b.eta_discharge>0&&b.eta_discharge<=1))throw Error('Invalid SOC or efficiency');
 return {p,b,dt,n};
}
export function localRule(c){
 const {p,b,dt,n}=validate(c);const d=Object.fromEntries(D.map(k=>[k,[]]));let soc=b.initial;
 const m={critical_unserved_kwh:0,flexible_unserved_kwh:0,import_cost:0,throughput_cost:0,grid_kwh:0,pv_used_kwh:0,curtailed_kwh:0,throughput_kwh:0};
 for(let t=0;t<n;t++){
  const cr=p.critical[t],fl=p.flexible[t],pv=p.solar[t],lim=p.grid_limit[t],def=Math.max(0,cr+fl-pv);
  const g=Math.min(lim,def),q=Math.min(b.max_kw,Math.max(0,(soc-b.reserve)*b.eta_discharge/dt),Math.max(0,def-g));
  const ch=Math.min(b.max_kw,Math.max(0,pv-cr-fl),Math.max(0,(b.capacity-soc)/(dt*b.eta_charge)));
  const s=pv+g+q-ch,sc=Math.max(0,cr-s),sf=Math.max(0,fl-Math.max(0,s-cr)),w=Math.max(0,s-cr-fl),next=soc+dt*(ch*b.eta_charge-q/b.eta_discharge);
  if(next<b.reserve-TOL||next>b.capacity+TOL||Math.min(ch,q)>TOL||Math.abs(g+pv-w+q-ch-cr+sc-fl+sf)>TOL)throw Error('Local verification failed');
  soc=next;const a=[g,ch,q,w,sc,sf,soc,Number(ch>0)];D.forEach((k,i)=>d[k].push(a[i]));
  m.critical_unserved_kwh+=sc*dt;m.flexible_unserved_kwh+=sf*dt;m.import_cost+=g*p.tariff[t]*dt;m.throughput_cost+=(ch+q)*b.wear_cost*dt;m.grid_kwh+=g*dt;m.pv_used_kwh+=(pv-w)*dt;m.curtailed_kwh+=w*dt;m.throughput_kwh+=(ch+q)*dt;
 }
 for(const k of ['critical','flexible']){const total=p[k].reduce((s,x)=>s+x,0)*dt;m[k+'_demand_kwh']=total;m[k+'_served_fraction']=total?1-m[k+'_unserved_kwh']/total:null;}
 m.terminal_soc_kwh=soc;m.net_battery_energy_kwh=soc-b.initial;m.equivalent_full_cycles=m.throughput_kwh/(2*b.capacity);m.pv_available_kwh=p.solar.reduce((s,x)=>s+x,0)*dt;m.renewable_utilization=m.pv_available_kwh?m.pv_used_kwh/m.pv_available_kwh:null;
 return {report:{dispatch:d,dt_hours:dt,critical_unserved_kwh:m.critical_unserved_kwh,flexible_unserved_kwh:m.flexible_unserved_kwh,operating_cost:m.import_cost+m.throughput_cost,solver_status:'rule_feasible'},metrics:m,status:'rule_feasible',failure_stage:null,reason:null,network:null,network_counts:null};
}
// Imported replay is user-supplied, never relabeled as an independently verified run.
export function validateBundle(x){
 if(!x||x.schema_version!==2||!Array.isArray(x.scenarios)||x.scenarios.length<1||x.scenarios.length>200||!Number.isInteger(x.selected_scenario)||x.selected_scenario<0||x.selected_scenario>=x.scenarios.length)throw Error('Invalid scenario bundle');
 for(const c of x.scenarios){
  const {p,n,b}=validate(c);
  if(typeof c.id!=='string'||c.id.length>200||!c.reports||!Object.keys(c.reports).length)throw Error('Invalid scenario or reports');
  for(const [policy,a] of Object.entries(c.reports)){
   if(!['causal_rule','causal_mpc','perfect_foresight_milp'].includes(policy)||!a||typeof a.status!=='string')throw Error('Invalid policy');
   if(!a.report){if(!a.reason)throw Error('Missing failure reason');continue;}
   const r=a.report,d=r.dispatch,dt=r.dt_hours;
   if(!bound(dt,.001,24)||!a.metrics||!D.every(k=>Array.isArray(d?.[k])&&d[k].length===n&&d[k].every(y=>bound(y,-TOL,1e9))))throw Error('Invalid dispatch');
   for(const k of ['critical_unserved_kwh','flexible_unserved_kwh','operating_cost'])if(!bound(r[k],-TOL,1e12))throw Error('Invalid metrics');
   let prev=b.initial;
   for(let i=0;i<n;i++){
    const [g,ch,q,w,sc,sf,s,m]=D.map(k=>d[k][i]);
    if(g>p.grid_limit[i]+TOL||ch>b.max_kw+TOL||q>b.max_kw+TOL||Math.min(ch,q)>TOL||w>p.solar[i]+TOL||sc>p.critical[i]+TOL||sf>p.flexible[i]+TOL||s<b.reserve-TOL||s>b.capacity+TOL||Math.min(Math.abs(m),Math.abs(m-1))>TOL||Math.abs(g+p.solar[i]-w+q-ch-p.critical[i]+sc-p.flexible[i]+sf)>TOL||Math.abs(s-prev-dt*(b.eta_charge*ch-q/b.eta_discharge))>TOL)throw Error('Invalid imported balance or bounds');
    prev=s;
   }
  }
 }
 if(!Object.hasOwn(x.scenarios[x.selected_scenario].reports,x.selected_policy))throw Error('Invalid selected policy');
 return x;
}
