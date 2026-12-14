import {localRule,validateBundle} from './browser_model.mjs';
const $=id=>document.getElementById(id),fmt=x=>typeof x==='number'?x.toFixed(3):'—';
const labels={causal_rule:'Causal rule',causal_mpc:'Causal MPC (precomputed)',perfect_foresight_milp:'Perfect-foresight MILP (precomputed)'};
let data=null,imported=false;
const add=(p,tag,t)=>{const e=document.createElement(tag);e.textContent=t;p.append(e);return e;};
function options(id,values,selected){const e=$(id);e.replaceChildren();for(const [v,label] of values)add(e,'option',label).value=v;e.value=selected;}
function scenario(){return data.scenarios[data.selected_scenario];}
function chart(id,series,limits,dt,unit,h){
 const s=$(id);s.replaceChildren();const n=limits.length,max=Math.max(1,...series.flatMap(a=>a.v)),X=i=>50+i*645/n,Y=v=>h-35-v/max*(h-60);
 const el=(tag,attrs,text)=>{const e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);if(text!==undefined)e.textContent=text;s.append(e);return e;};
 for(let i=0;i<n;i++){if(limits[i]===0)el('rect',{x:X(i),y:25,width:645/n,height:h-60,fill:'#dce4ec','data-outage':i});if(i%Math.max(1,Math.ceil(n/8))===0)el('text',{x:X(i),y:h-13,fill:'#173047','font-size':12},fmt(i*dt));}
 for(let k=0;k<=4;k++){const v=max*k/4,y=Y(v);el('line',{x1:50,x2:695,y1:y,y2:y,stroke:'#d2dae3'});el('text',{x:3,y:y+4,'font-size':11,fill:'#173047'},v.toFixed(1));}
 el('text',{x:3,y:15,'font-size':12,fill:'#173047'},unit);el('text',{x:675,y:h-2,'font-size':11,fill:'#173047'},'h');
 series.forEach((a,j)=>{el('polyline',{points:a.v.map((v,i)=>X(i+.5)+','+Y(v)).join(' '),fill:'none',stroke:a.color,'stroke-width':2.5,'data-series':a.label,'data-values':JSON.stringify(a.v)});el('text',{x:65+j*180,y:15,'font-size':12,fill:a.color},a.label);});
}
function draw(){
 const c=scenario(),a=c.reports[data.selected_policy],r=a.report,p=c.profile;
 $('status').textContent=(imported?'Imported replay · ':'')+labels[data.selected_policy]+' · '+a.status;
 $('source').textContent=c.input_source??'User-supplied inputs';
 $('metrics').replaceChildren();$('intervals').replaceChildren();$('comparison').replaceChildren();
 for(const [k,x] of Object.entries(c.reports)){const tr=add($('comparison'),'tr','');for(const v of [labels[k],x.status,fmt(x.metrics?.critical_unserved_kwh),fmt(x.metrics?.flexible_unserved_kwh),fmt(x.report?.operating_cost),fmt(x.metrics?.terminal_soc_kwh),x.network_counts?.violation??'Not checked'])add(tr,'td',v);}
 if(!r){$('network').textContent=a.reason;$('power').replaceChildren();$('soc').replaceChildren();return;}
 const d=r.dispatch;
 for(const [k,v] of [['Critical ENS (kWh)',r.critical_unserved_kwh],['Flexible ENS (kWh)',r.flexible_unserved_kwh],['Cost (model units)',r.operating_cost],['Terminal SOC (kWh)',a.metrics.terminal_soc_kwh]]){const e=add($('metrics'),'div','');add(e,'span',k);add(e,'strong',fmt(v));}
 chart('power',[{label:'Load',v:p.critical.map((x,i)=>x+p.flexible[i]),color:'#173047'},{label:'PV',v:p.solar,color:'#0e796b'},{label:'Unserved',v:d.shed_critical.map((x,i)=>x+d.shed_flexible[i]),color:'#aa4b17'}],p.grid_limit,r.dt_hours,'kW',220);
 chart('soc',[{label:'SOC',v:d.soc,color:'#146c9c'}],p.grid_limit,r.dt_hours,'kWh',180);
 $('network').textContent=a.network?JSON.stringify(a.network_counts)+' — separate modeled AC checks, including unscheduled losses and reactive support; not proof of hardware feasibility.':'Not checked: local rule simulation has no AC solver.';
 for(let i=0;i<d.soc.length;i++){const tr=add($('intervals'),'tr','');for(const v of [i*r.dt_hours,p.critical[i]+p.flexible[i],p.solar[i],p.grid_limit[i],d.grid[i],d.charge[i],d.discharge[i],d.soc[i],d.shed_critical[i],d.shed_flexible[i]])add(tr,'td',fmt(v));add(tr,'td',a.network?.[i]?.status??'Not checked');}
}
function select(){options('scenario',data.scenarios.map((c,i)=>[String(i),c.id]),String(data.selected_scenario));options('policy',Object.keys(scenario().reports).map(k=>[k,labels[k]]),data.selected_policy);draw();}
function copy(){const c=scenario();$('custom').value=JSON.stringify({id:'custom-local',profile:c.profile,battery:c.battery,dt_hours:c.reports[data.selected_policy].report?.dt_hours??1},null,2);}
$('scenario').onchange=()=>{data.selected_scenario=Number($('scenario').value);if(!Object.hasOwn(scenario().reports,data.selected_policy))data.selected_policy=Object.keys(scenario().reports)[0];select();};
$('policy').onchange=()=>{data.selected_policy=$('policy').value;draw();};
$('copy').onclick=copy;
$('run').onclick=()=>{try{if($('custom').value.length>100000)throw Error('Input too large');const c=JSON.parse($('custom').value),r=localRule(c);if(data.scenarios.length>=200)throw Error('Scenario limit');data.scenarios.push({...c,id:typeof c.id==='string'?c.id.slice(0,200):'custom-local',input_source:'Custom simulated inputs',reports:{causal_rule:r}});data.selected_scenario=data.scenarios.length-1;data.selected_policy='causal_rule';select();$('editor-status').textContent='Computed locally: causal rule';}catch(e){$('editor-status').textContent='Rejected: '+e.message;}};
$('export').onclick=()=>{if(!data)return;const url=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='microgrid-scenarios.json';a.click();URL.revokeObjectURL(url);};
$('import').onchange=async()=>{try{const f=$('import').files[0];if(!f)return;if(f.size>5000000)throw Error('Maximum file size 5 MB');const x=validateBundle(JSON.parse(await f.text()));data=x;imported=true;select();copy();$('import-status').textContent='Imported '+data.scenarios.length+' scenarios';}catch(e){$('import-status').textContent='Rejected: '+e.message;}};
(async()=>{try{const r=await fetch('dashboard.json');if(!r.ok)throw Error('Replay unavailable');data=validateBundle(await r.json());select();copy();}catch(e){$('status').textContent='Error: '+e.message;}})();
