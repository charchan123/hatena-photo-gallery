'use strict';
// Sheet state is deliberately transient, including graph markers and observations.
(() => {
 const sheet=$('sheet'),handle=$('handle'),drawer=$('drawer');
 let level=0,drag=null,stampKey='',pinKey='';
 const chart=$('replayChart'),g=chart.getContext('2d');
 function show(next){
  level=next;sheet.dataset.level=String(level);
  handle.setAttribute('aria-expanded',String(!!level));
  $('handleText').textContent=level?'詳細を閉じる ▾':'詳細を開く ▴';
  $('extra').hidden=!level;$('profileBox').hidden=level!==2;
  $('graphClose').hidden=level!==2;$('quick').hidden=level===2;
  sync();$('extra').scrollTop=0;resize()
 }
 function clear(){
  stampKey=pinKey='';$('rangeInfo').textContent=$('ascent').textContent='';
  $('graphPins').replaceChildren();$('graphUnknown').hidden=true;g.clearRect(0,0,720,180);
  $('extra').hidden=true;level=0;sheet.dataset.level='0';handle.setAttribute('aria-expanded','false');
  $('handleText').textContent='詳細を開く ▴';drag=null;
  if(drawer.open)drawer.close()
 }
 function sync(){
  if(!level)return;
  const span=restoredRecord?.elapsed??(live?elapsed:Math.floor(elapsed));
  const key=[activeSession,span,elevations.length,elevations.at(-1)?.[1],pins.length,level].join('/');
  if(key!==stampKey){
   stampKey=key;
   let lo=Infinity,hi=-Infinity,up=0,down=0,anchor=null;
   for(const [,h,precision] of elevations){
    if(h==null){anchor=null;continue}
    lo=Math.min(lo,h);hi=Math.max(hi,h);
    if(anchor===null)anchor=h;
    if(Math.abs(h-anchor)>=(live?Math.max(5,precision??10):3)){up+=Math.max(0,h-anchor);down+=Math.max(0,anchor-h);anchor=h}
   }
   const m=n=>Number.isFinite(n)?n+' m':'—';
   $('rangeInfo').textContent='最高 '+m(hi)+'　最低 '+m(lo)+(level===2?'　発見 '+pins.length+'件':'');
   $('ascent').textContent='上昇 '+m(lo===Infinity?null:up)+'　下降 '+m(lo===Infinity?null:down)+(live?'　鉛直精度 '+(!problem&&fix?.alt!=null&&fix.vertical!=null?'±'+m(Math.ceil(fix.vertical)):'未取得'):'');
   if(live){
    const last=elevations.findLast(p=>p[1]!=null);
    $('ascent').append(document.createElement('br'),'GPS高度 '+(last?new Date(last[3]).toLocaleTimeString('ja-JP',{hour12:false}):'未取得')+'・地形標高ではありません')
   }
   if(level===2&&!restoredRecord)KinokoReplay.paintActive(elevations,elapsed);
  }
  if(level!==2)return;
  const w=chart.clientWidth,h=chart.clientHeight;
  const pk=[stampKey,w,h,pins.map(p=>[p.id,p.p.time,p.p.alt].join(':')).join(),!!restoredRecord].join('/');
  if(pk===pinKey)return;
  pinKey=pk;
  const layer=$('graphPins');layer.replaceChildren();
  // Only collision grouping, never merge or shift a discovery's graph coordinate.
  // The group badge is anchored on its first actual plotted discovery.
  const groups=[],unknown=[];
  const points=pins.map((p,i)=>({i,point:KinokoReplay.markerPoint(p.p)}));
  for(const {i,point} of points){
   if(!point){unknown.push(i);continue}
   const x=point.x*w,y=point.y*h;
   const hit=groups.find(a=>Math.abs(x-a.x)<40&&Math.abs(y-a.y)<40);
   if(hit)hit.ids.push(i);else groups.push({x,y,ids:[i]})
  }
  for(const {x,y,ids} of groups){
   const i=ids[0],item=btn(ids.length>1?'×'+ids.length:String(i+1),()=>{
    if(ids.length>1){book();return}
    if(restoredRecord)KinokoReplay.visit(pins[i].p.time);
    details(pins[i])
   });
   item.style.left=x+'px';item.style.top=y+'px';
   item.dataset.indices=ids.join(',');item.setAttribute('aria-label',ids.length>1?'近接する発見 '+ids.length+'件の一覧':'発見 '+(i+1)+' の詳細');layer.append(item)
  }
  $('graphUnknown').hidden=!unknown.length;
  $('graphUnknown').textContent='標高位置なし '+unknown.length+'件（一覧）';
 }
 handle.onpointerdown=e=>{if(e.button!==0)return;handle.setPointerCapture(e.pointerId);drag={id:e.pointerId,y:e.clientY}};
 handle.onpointercancel=handle.onlostpointercapture=()=>{drag=null};
 handle.onpointerup=e=>{
  if(!drag||drag.id!==e.pointerId)return;
  const dy=e.clientY-drag.y;drag=null;
  show(Math.abs(dy)<15?(level?0:1):dy<0?(level||1):0)
 };
 const stats=sheet.querySelector('.stats');
 let anchor=null;
 stats.onpointerdown=e=>{if(e.button===0){anchor=e.clientY;stats.setPointerCapture(e.pointerId)}};
 stats.onpointercancel=()=>{anchor=null};
 stats.onpointerup=e=>{
  if(anchor!==null&&Math.abs(e.clientY-anchor)>=20)show(e.clientY>anchor?0:level||1);
  anchor=null
 };
 handle.onclick=e=>{if(e.detail===0)show(level?0:1)};
 $('graphUnknown').onclick=book;
 $('showProfile').onclick=()=>show(2);$('graphClose').onclick=()=>show(1);
 $('sim').onclick=()=>{
  $('protectMenu').hidden=live||!!restoredRecord||!window.Rescue?.available();
  $('pastOpen').disabled=live||phase==='running'||phase==='paused';
  $('menuHint').textContent=live?'実GPSは画面内のみ。非表示で測位を停止します。':$('pastOpen').disabled?'履歴は探索終了後に開けます。':'合成GPSの記録だけを暗号化して保存します。';
  drawer.showModal()
 };
 drawer.addEventListener('click',e=>{
  if(e.target===drawer&&e.clientX<drawer.getBoundingClientRect().left)drawer.close();
  const b=e.target.closest('button');if(!b||b.disabled)return;
  drawer.close();
  const target={mapsOpen:'mapManagerOpen',pastOpen:'pastTab',findOpen:'journal',updateOpen:'pwaOpen'}[b.id];
  if(target)$(target).click()
 },true);
 new ResizeObserver(sync).observe(chart);
 window.FieldUI=Object.freeze({show,sync,clear});show(0);
 new ResizeObserver(()=>{if(W)resize()}).observe(document.querySelector('.cards'))
})();
