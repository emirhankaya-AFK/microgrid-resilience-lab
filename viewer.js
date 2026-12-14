'use strict';
const $=id=>document.getElementById(id), fmt=x=>Number(x).toFixed(2);
const add=(parent,tag,text)=>{const el=document.createElement(tag);el.textContent=text;parent.append(el);return el;};
const svg=(tag,props)=>{const el=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(props))el.setAttribute(k,v);$('chart').append(el);return el;};
async function boot(){
 const r=await fetch('results.json');if(!r.ok)throw Error('Results unavailable');const data=await r.json();
 for(const [i,c] of data.cases.entries()){add($('scenario'),'option',c.name.replaceAll('_',' ')).value=i;const tr=add($('comparison'),'tr','');for(const x of [c.name,fmt(c.reports.battery.critical_unserved_kwh),fmt(c.reports.no_battery.critical_unserved_kwh)])add(tr,'td',x);}
 function draw(){const c=data.cases[Number($('scenario').value)],a=c.reports[$('battery').value],d=a.dispatch,n=d.soc.length; $('metrics').replaceChildren();for(const [k,v] of [['Critical unserved (kWh)',a.critical_unserved_kwh],['Flexible unserved (kWh)',a.flexible_unserved_kwh],['Operating cost (model units)',a.operating_cost]]){const b=add($('metrics'),'div','');add(b,'span',k);add(b,'strong',fmt(v));}
 $('chart').replaceChildren();const max=Math.max(1,...d.soc,...d.shed_critical.map(x=>x*a.dt_hours));const X=i=>45+i*650/n,Y=v=>255-v/max*230;
 for(let i=0;i<n;i++){if(!c.profile.grid_limit[i])svg('rect',{x:X(i),y:25,width:650/n,height:230,fill:'#e3e8ee'});svg('rect',{x:X(i)+2,y:Y(d.shed_critical[i]*a.dt_hours),width:650/n-4,height:255-Y(d.shed_critical[i]*a.dt_hours),fill:'#b75c24'});if(i%4===0){const t=svg('text',{x:X(i),y:278,'font-size':12,fill:'#173047'});t.textContent=i;}}
 for(let j=0;j<=4;j++){const y=Y(max*j/4);svg('line',{x1:45,y1:y,x2:695,y2:y,stroke:'#aebcc9','stroke-dasharray':'3 3'});const t=svg('text',{x:4,y:y+4,'font-size':11,fill:'#173047'});t.textContent=fmt(max*j/4);}
 svg('polyline',{points:d.soc.map((v,i)=>`${X(i+.5)},${Y(v)}`).join(' '),fill:'none',stroke:'#146c9c','stroke-width':3});
 $('intervals').replaceChildren();for(let i=0;i<n;i++){const tr=add($('intervals'),'tr','');for(const v of [i,d.grid[i],c.profile.solar[i],d.charge[i],d.discharge[i],d.soc[i],d.shed_critical[i],d.shed_flexible[i]])add(tr,'td',fmt(v));}$('status').textContent='Verified optimization output · '+a.solver_status;}
 $('scenario').onchange=draw;$('battery').onchange=draw;draw();
}boot().catch(e=>{$('status').textContent=e.message;});
