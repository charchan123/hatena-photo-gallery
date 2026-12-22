'use strict';
// Read-only playback: the source record is not modified; no GPS or storage calls.
(() => {
 const controls=$('replayControls'), graph=$('replayChart'), seek=$('replaySeek'), g=graph.getContext('2d');
 let model=null,at=0,running=false,interval=0,stamp=0,base=null,current=null,activeBase=null;
 const upper=(a,v,get=x=>x)=>{let lo=0,hi=a.length;while(lo<hi){const m=(lo+hi)>>1;if(get(a[m])<=v)lo=m+1;else hi=m}return lo};
 const fmt=t=>clock(Math.max(0,t));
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
 function chartBase(m=model){
  const c=document.createElement('canvas');c.width=720;c.height=180;const x=c.getContext('2d');
  x.fillStyle='#f7faf6';x.fillRect(0,0,720,180);
  const hs=m.heights.map(a=>a[1]).filter(Number.isFinite),lo=hs.length?Math.min(...hs):0,hi=hs.length?Math.max(...hs):1;
  const low=lo-1,high=hi+1,tx=t=>64+592*t/Math.max(m.total,0.001),ty=h=>35+107*(high-h)/(high-low);
  for(const v of hs.length?(hi-lo>3?[hi,(hi+lo)/2,lo]:[hi]):[]){const y=ty(v);path(x,[[64,y],[656,y]],'#dce6db',1);label(x,Math.round(v)+'m',27,y,21,'#526c58','#f7faf6')}
  for(const p of m.pauses){x.fillStyle='#e8e0c788';x.fillRect(tx(p.from),30,Math.max(1,tx(p.to)-tx(p.from)),116)}
  let line=[],last=-1;
  const flush=()=>{path(x,line,'#28744e',3);if(line.length===1)disc(x,line[0][0],line[0][1],2,'#28744e');line=[]};
  for(const [t,h] of m.heights){
   if(h===null||last>=0&&(t-last>(m.gapLimit||1.01)||m.pauses.some(p=>p.active>last&&p.active<=t))){flush()}
   if(h!==null){line.push([tx(m.timeline(t)),ty(h)]);last=t}else last=-1;
  }
  flush();
  if(!hs.length)label(x,'標高の記録なし',360,84,22,'#526c58','#f7faf6');
  label(x,'開始',82,168,16,'#526c58','#f7faf6');label(x,fmt(m.total),655,168,16,'#526c58','#f7faf6');
  return {c,tx,ty,samples:new Set(m.heights.filter(a=>a[1]!=null).map(a=>a[0]+"/"+a[1])),timeline:m.timeline,total:m.total};
 }
 function update(){
  if(!model||!restoredRecord)return;
  current=state(at);elapsed=current.active;lastSample=Math.floor(elapsed);metres=current.metres;
  fix=current.fix?{...current.fix,alt:current.height}:null;problem=fix?'':'記録欠測';
  // Heading derived only from already recorded points in the same valid interval.
  heading=null;headingAnchor=null;headingStamp=null;headingKind='記録方向';
  if(fix){const i=upper(model.samples,elapsed,p=>p.time)-1,a=model.samples[i-1];if(a&&fix.time-a.time<=1.01&&fix.time>a.time&&vector(a,fix).d>.5)heading=vector(a,fix).deg}
  render();
  if(!fix){$('warning').textContent='記録欠測｜現在位置なし';$('last').textContent='記録位置なし'}
  $('replayState').textContent=current.paused?'記録中の休止':!fix?'欠測':current.ended?'再生終了':running?'再生中':'一時停止';
  $('replayTime').textContent=fmt(at)+' / '+fmt(model.total);
  seek.value=String(at);seek.setAttribute('aria-valuetext',fmt(at));
  $('replayPlay').textContent=running?'Ⅱ 一時停止':'▶ 再生';
  const hit=model.r.discoveries.filter(d=>highlight(d.point.time));
  $('replayPin').textContent=hit.length?'発見：'+hit.map(d=>d.name).join('、'):current.paused?'休止中・測位なし':!fix?'欠測区間は位置を表示しません':'';
  g.clearRect(0,0,720,180);g.drawImage(base.c,0,0);
  const xx=base.tx(at);path(g,[[xx,28],[xx,149]],'#d38613',3);
  if(current.height!==null)disc(g,xx,base.ty(current.height),6,'#d38613','#fff',2);
 }
 function pause(){running=false;clearInterval(interval);interval=0;if(model&&restoredRecord){$('replayPlay').textContent='▶ 再生';$('replayState').textContent=current?.paused?'記録中の休止':current?.ended?'再生終了':!current?.fix?'欠測':'一時停止'}}
 function go(t){if(!model||!restoredRecord)return;at=Math.max(0,Math.min(model.total,+t||0));if(at>=model.total)pause();update()}
 function play(){
  if(!model||!restoredRecord)return;
  if(running){pause();return}
  if(at>=model.total)at=0;
  running=true;stamp=performance.now();update();
  interval=setInterval(()=>{
   if(document.hidden||document.querySelector('dialog[open]')||!restoredRecord){pause();return}
   const now=performance.now(),dt=Math.min(1,(now-stamp)/1000);stamp=now;go(at+dt*Number($('replaySpeed').value));
  },120);
 }
 function start(r){
  clear();model=build(r);base=chartBase();controls.hidden=false;document.body.classList.add('replaying');$('replaySpeed').value='1';seek.max=String(Math.max(0,model.total));seek.step='any';go(0);requestAnimationFrame(()=>{if(model)resize()});
 }
 function clear(){
  pause();model=current=base=activeBase=null;at=0;controls.hidden=true;document.body.classList.remove('replaying');g.clearRect(0,0,720,180);
  seek.value='0';seek.max='1';seek.removeAttribute('aria-valuetext');$('replayTime').textContent='';$('replayPin').textContent='';$('replayState').textContent='';$('replayPlay').textContent='▶ 再生';$('replaySpeed').value='1';
 }
 function highlight(t){return !!current&&current.active>=t&&current.active-t<=2}
 seek.oninput=()=>{pause();go(+seek.value)};
 graph.addEventListener('click',e=>{if(!model)return;const rect=graph.getBoundingClientRect(),x=(e.clientX-rect.left)*720/rect.width;pause();go((x-64)/592*model.total)});
 $('replayPlay').onclick=play;$('replayFirst').onclick=()=>{pause();go(0)};$('replayLast').onclick=()=>{pause();go(model?.total||0)};
 $('backExplore').onclick=()=>{
  if(!restoredRecord||window.kinokoVaultBusy)return;
  lockVaultRecord(true);window.KinokoVault.dropSession();resize();
 };
 $('replayHistory').onclick=()=>window.KinokoVault?.returnList();$('replayLock').onclick=()=>window.KinokoVault?.lock();
 // No record or key is returned by this interface.
 function paintActive(heights,total){
  if(model)return;
  activeBase=chartBase({heights,total,pauses:[],timeline:t=>t,gapLimit:live?20:1.01});
  g.drawImage(activeBase.c,0,0)
 }
 function fraction(t,duration){
  return (model?base.tx(model.timeline(t)):64+592*t/Math.max(.001,duration))/720
 }
 // Exact plotted sample only. Never put unknown altitude on an invented y coordinate.
 function markerPoint(point){
  const b=model?base:activeBase;
  if(!b||!Number.isFinite(point.alt)||!b.samples.has(point.time+"/"+point.alt))return null;
  return {x:b.tx(b.timeline(point.time))/720,y:b.ty(point.alt)/180}
 }
 function visit(t){if(model){pause();go(model.timeline(t))}}
 window.KinokoReplay=Object.freeze({start,clear,pause,active:()=>!!model,highlight,paintActive,fraction,markerPoint,visit});
})();
