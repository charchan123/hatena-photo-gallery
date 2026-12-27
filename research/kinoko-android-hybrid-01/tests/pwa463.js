// Test-only extracts from #230 f64eaf99c92ca2b2edcab11dc2f20a47ea82bb36.
// navigation.js vector, replay.js build/state and map-store.js map reference selection.
cases=>{
'use strict'
const require=x=>{if(!x)throw Error("bridge mismatch")}
const R=6371008.8,rad=Math.PI/180,num=(v,a,b)=>Number.isFinite(v)&&v>=a&&v<=b,int=(v,a,b)=>Number.isInteger(v)&&num(v,a,b)
let model=null
const bearingNames=['北','北東','東','南東','南','南西','西','北西'];
function vector(a,b){
  const u=a.lat*rad,v=b.lat*rad,l=(b.lon-a.lon)*rad;
  const h=Math.sin((v-u)/2)**2+Math.cos(u)*Math.cos(v)*Math.sin(l/2)**2;
  const d=2*R*Math.asin(Math.sqrt(Math.min(1,h)));
  const deg=(Math.atan2(Math.sin(l)*Math.cos(v),Math.cos(u)*Math.sin(v)-Math.sin(u)*Math.cos(v)*Math.cos(l))/rad+360)%360;
  return {d,deg,name:bearingNames[Math.round(deg/45)%8]};
}
 const upper=(a,v,get=x=>x)=>{let lo=0,hi=a.length;while(lo<hi){const m=(lo+hi)>>1;if(get(a[m])<=v)lo=m+1;else hi=m}return lo};
 function build(r){
  const pauses=[];let extra=0;
  for(const p of r.pauses.slice().sort((a,b)=>a.elapsed-b.elapsed)){
   const duration=Math.max(0,(p.resumedAt-p.pausedAt)/1000);
   if(!Number.isFinite(duration)||duration>86400*30||extra+duration>86400*90)throw Error('pause-range');
   if(duration>0){pauses.push({active:p.elapsed,from:p.elapsed+extra,to:p.elapsed+extra+duration});extra+=duration}
  }
  const samples=r.samples.slice().sort((a,b)=>a.time-b.time);
  const heights=r.altitudes.slice().sort((a,b)=>a[0]-b[0]);
  const distances=[];let sum=0;
  for(const s of r.track)for(let i=0;i<s.length;i++){if(i)sum+=vector(s[i-1],s[i]).d;distances.push({time:s[i].time,metres:sum})}
  distances.sort((a,b)=>a.time-b.time);
  // A synthetic sample is normally recorded each active second. No interpolation, even during a gap.
  const total=r.elapsed+extra;
  const timeline=t=>t+pauses.reduce((n,p)=>n+(p.active<=t?p.to-p.from:0),0);
  return {r,pauses,samples,heights,distances,total,timeline};
 }
 function state(t){
  const m=model;let active=t,paused=false;
  for(const p of m.pauses){if(t<p.from)break;if(t<p.to){active=p.active;paused=true;break}active-=p.to-p.from}
  active=t>=m.total-1e-8?m.r.elapsed:Math.max(0,Math.min(m.r.elapsed,active));
  // Samples can share the same timestamp after resume; prefer the latest recorded one.
  const idx=upper(m.samples,active,p=>p.time)-1,p=m.samples[idx]||null;
  const ended=t>=m.total-1e-8;
  const valid=!!p&&active-p.time<1&&!(ended&&m.r.problem);
  const fixNow=valid?(ended?m.r.end:p):null;
  const h=m.heights[upper(m.heights,active,a=>a[0])-1]||null;
  const height=fixNow&&h&&active-h[0]<1?h[1]:null;
  const d=m.distances[upper(m.distances,active,v=>v.time)-1]?.metres||0;
  return {active,paused,fix:fixNow,height:height??null,metres:ended?m.r.metres:d,ended};
 }
 const refKeys=['regionId','sourceId','center','radius','min','max','anchor','name'];
 const referenceOK=r=>r===null||!!(r&&typeof r==='object'&&Object.keys(r).length===refKeys.length&&refKeys.every(k=>Object.hasOwn(r,k))&&
   /^[a-f0-9]{24}$/.test(r.regionId)&&typeof r.regionId==='string'&&typeof r.sourceId==='string'&&
   /^(sample-v1-(topo|pale)|pack-[a-f0-9]{64})$/.test(r.sourceId)&&Array.isArray(r.center)&&r.center.length===2&&r.center.every(n=>num(n,0,1))&&
   num(r.radius,100,5000)&&int(r.min,12,18)&&int(r.max,r.min,18)&&
   (r.anchor===null||Array.isArray(r.anchor)&&r.anchor.length===2&&r.anchor.every(n=>num(n,0,1)))&&
   typeof r.name==='string'&&r.name.length<=80);
 function reference(region){
  const a=region?.active,s=a?.source;
  if(!s||!(s.kind==='sample'||s.kind==='pack-synthetic'||s.kind==='local'&&s.demoAnchor))return null;
  const r={regionId:region.id,sourceId:s.id,center:[...a.center],radius:a.radius,min:a.min,max:a.max,anchor:s.demoAnchor?[...s.demoAnchor]:null,name:region.name};
  if(!referenceOK(r))throw Error('map-reference');return r
 }
 const samePlan=(a,b)=>!!a&&!!b&&a.sourceId===b.sourceId&&a.radius===b.radius&&a.min===b.min&&a.max===b.max&&
  JSON.stringify(a.center)===JSON.stringify(b.center)&&JSON.stringify(a.anchor)===JSON.stringify(b.anchor);
 function resolveReference(ref,rows){
  if(ref===undefined)return {kind:'unknown',region:null};
  if(ref===null)return {kind:'builtin',region:null};
  const matches=rows.filter(r=>r.active?.status==='complete'&&samePlan(ref,reference(r)));
  const exact=matches.find(r=>r.id===ref.regionId);
  if(exact)return {kind:'recorded',region:exact};
  if(matches.length===1)return {kind:'reacquired',region:matches[0]};
  return {kind:matches.length?'ambiguous':'missing',region:null}
 }
// Adapter for the generated trace. This code is outside the application.
function convert(d){
 if(d.real!==false||d.v!==1||d.more||d.from!==0||d.points.length!==d.accepted)throw Error('input');
 const samples=d.points.map(([lat,lon,accuracy,alt,utc,segment,ms])=>({lat,lon,accuracy,alt,utc,segment,time:ms/1000}));
 const track=[];
 for(const p of samples){
   if(track.at(-1)?.at(-1).segment!==p.segment)track.push([]);
   track.at(-1).push(p)
 }
 return {samples,track,altitudes:samples.map(p=>[p.time,p.alt]),metres:d.distance,elapsed:d.ms/1000,
   pauses:[],problem:!d.valid,end:samples.at(-1),marks:d.marks.map(i=>samples[i])};
}
function match(pts,stamp,offset,uncertainty){
 if(![stamp,offset,uncertainty].every(Number.isFinite)||uncertainty<0||uncertainty>2500)return null;
 if(pts.some((p,i)=>i && (p.utc<=pts[i-1].utc || Math.abs(p.utc-pts[i-1].utc-1000*(p.time-pts[i-1].time))>1000)))return null;
 const candidates=pts.filter(p=>Math.abs(p.utc-(stamp-offset))+uncertainty<=2500)
 return candidates.length===1?candidates[0]:null;
}
for(const d of cases){
 const r=convert(d); model=build(r)
 require(r.track.length===d.segments && r.marks.every((p,i)=>p.utc===d.points[d.marks[i]][4]))
 // The old player sums every edge. Match native jitter filtering without dropping display points.
 const raw=model.distances.at(-1).metres
 let sum=0
 model.distances=[]
 for(const segment of r.track){
    let anchor=segment[0]
    for(const p of segment){
       const edge=vector(anchor,p).d
       if(edge>=Math.max(4,.85*Math.max(anchor.accuracy,p.accuracy))){sum+=edge;anchor=p}
       model.distances.push({time:p.time,metres:sum})
    }
 }
 if(d.ms===18000000||d.segments>1)console.log("PASS replay distance",d.ms,raw.toFixed(3),sum.toFixed(3),d.distance.toFixed(3))
 require(Math.abs(sum-d.distance)<0.01)
 require(state(0).height===d.points[0][3] && state(2).fix===null)
 require(model.heights.length===d.accepted&&state(model.total).ended)
 const p=r.samples[3]
 require(match(r.samples,p.utc+3500,3500,200)===p)
 require(match(r.samples,p.utc+2500,0,0)===null)
 require(match(r.samples,p.utc,null,0)===null)
 require(match(r.samples.slice().reverse(),p.utc,0,0)===null)
 if(d.ms===45000)require(match(r.samples,r.samples.at(-1).utc+12000,0,50)===null)
}
let blocked=false;try{convert({...cases[0],real:true})}catch{blocked=true}require(blocked)
const region=(letter,id)=>({id:letter.repeat(24),name:'fixture',active:{status:'complete',source:{kind:'sample',id:'sample-v1-'+id},center:[0.5,0.5],radius:100,min:12,max:14}})
const a=region('a','topo'), b=region('b','pale'), ref=reference(a);
require(resolveReference(ref,[b,a]).region===a && resolveReference(ref,[b]).kind==='missing')
require(resolveReference(ref,[region('c','topo'),region('d','topo')]).kind==='ambiguous')
return cases.length
}
