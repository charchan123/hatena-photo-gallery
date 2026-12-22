'use strict';
(() => {
 // Use the visual viewport (when available) so the heading remains reachable
 // while a mobile IME reduces the visible area. Never change focus or modal state.
 const root=document.documentElement;
 function viewport(){
  const v=window.visualViewport;
  const h=v?.height||innerHeight,top=v?.offsetTop||0;
  // Android standalone windows can report different layout and visual heights.
  // Bound the app to the smaller measured height (and CSS dvh), even if the
  // shell gets its resize after first paint. Do not reflow on user pinch zoom.
  const unzoomed=!v||Math.abs(v.scale-1)<.01;
  const candidates=[innerHeight,root.clientHeight,unzoomed?v?.height:undefined].filter(n=>Number.isFinite(n)&&n>0);
  const usable=Math.floor(Math.min(...candidates));
  if(Number.isFinite(usable)){
   root.style.setProperty('--app-vh',usable+'px');
   root.style.setProperty('--app-top',(unzoomed?Math.max(0,Math.min(top,innerHeight-usable)):0)+'px');
   document.body.toggleAttribute('data-app-short',usable<400);
  }
  root.style.setProperty('--dialog-vh',h+'px');
  root.style.setProperty('--dialog-top',top+'px');
  root.style.setProperty('--dialog-bottom',Math.max(0,innerHeight-top-h)+'px');
 }
 viewport();window.addEventListener('resize',viewport);
 window.visualViewport?.addEventListener('resize',viewport);window.visualViewport?.addEventListener('scroll',viewport);
 window.addEventListener('pageshow',viewport);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)viewport()});
 // Diagnostic is on-device only, contains no location and is never stored.
 $('pwaOpen').addEventListener('click',()=>{
  viewport();
  const r=$('sheet').getBoundingClientRect(),a=$('replayControls').hidden?$('exploreActions'):$('replayControls');
  const q=a.getBoundingClientRect();
  $('displayInfo').textContent=(matchMedia('(display-mode: standalone)').matches?'standalone':'browser')+
   ' / '+(root.dataset.rotation||'端末の向きに追従')+' / layout '+innerWidth+'×'+innerHeight+' / visual '+Math.round(vpWidth())+'×'+Math.round(window.visualViewport?.height||innerHeight)+
   ' / panel bottom '+Math.round(r.bottom)+' / actions '+Math.round(q.top)+'–'+Math.round(q.bottom);
 });
 function vpWidth(){return window.visualViewport?.width||innerWidth}
 // Existing installations run this on shell update; manifest stays flexible for PC/tablets.
 // Avoid forcing fullscreen or changing the device's rotation setting.
 let orientationLocked=false,orientationPending=false,orientationAttempt=-Infinity;
 async function preferPortrait(){
  const standalone=matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
  const phone=(matchMedia('(any-pointer: coarse)').matches||navigator.maxTouchPoints>0)&&Math.min(screen.width,screen.height)<600;
  const o=screen.orientation;
  if(!standalone||!phone||document.hidden||!o?.lock){if(orientationLocked&&(!standalone||!phone)){try{o?.unlock();}catch{}orientationLocked=false}return}
  if(orientationPending||orientationLocked||performance.now()-orientationAttempt<2000)return;
  orientationPending=true;orientationAttempt=performance.now();
  try{
   await o.lock('portrait-primary');orientationLocked=true;
   root.dataset.rotation='縦固定を要求済み';
  }catch{root.dataset.rotation='縦固定不可・端末の自動回転設定を確認'}
  finally{orientationPending=false}
 }
 window.addEventListener('pageshow',preferPortrait);document.addEventListener('visibilitychange',()=>{if(!document.hidden){orientationLocked=false;orientationAttempt=-Infinity;preferPortrait()}});
 screen.orientation?.addEventListener?.('change',()=>{
  if(screen.orientation.type.startsWith('landscape')){orientationLocked=false;preferPortrait()}
 });
 document.addEventListener('resume',()=>{orientationLocked=false;preferPortrait()});
 window.addEventListener('resize',preferPortrait);document.addEventListener('pointerdown',preferPortrait,{passive:true});
 preferPortrait();
 const MiB=1024**2,fmt=n=>Number.isFinite(n)?(n/MiB).toFixed(2)+' MiB':'取得不能';
 async function refresh(){
  const node=$('storageSummary');
  try{
   const [maps,inv,history,est,persistent]=await Promise.all([
    MapStore.list(),MapStore.inventory(),KinokoVault.storageUsage().catch(()=>null),
    navigator.storage?.estimate?.().catch(()=>null),navigator.storage?.persisted?.().catch(()=>null)]);
   const left=est&&Number.isFinite(est.quota)&&Number.isFinite(est.usage)?Math.max(0,est.quota-est.usage):null;
   node.textContent='地図 '+maps.length+' / '+MapStore.LIMIT.regions+'地域 · '+fmt(inv.bytes)+' / '+fmt(MapStore.LIMIT.totalBytes)+'\n暗号化履歴 '+(history?fmt(history.bytes):'取得不能')+' / '+fmt(KinokoVault.limits.total)+'（現行領域・件数は解除後）\nブラウザ推定残量 '+fmt(left)+'（本体空き容量ではありません）\n保存維持: '+(persistent===true?'許可済み':persistent===false?'未許可':'確認不可')+'。消失防止の保証ではありません。';
  }catch{node.textContent='保存容量を確認できません。既存データは変更していません。'}
 }
 $('pwaOpen').addEventListener('click',refresh);
 window.KinokoStorage=Object.freeze({refresh});
})();
