'use strict';
(() => {
 // Use the visual viewport (when available) so the heading remains reachable
 // while a mobile IME reduces the visible area. Never change focus or modal state.
 const root=document.documentElement;
 function viewport(){
  const v=window.visualViewport;
  const h=v?.height||innerHeight,top=v?.offsetTop||0;
  root.style.setProperty('--dialog-vh',h+'px');
  root.style.setProperty('--dialog-top',top+'px');
  root.style.setProperty('--dialog-bottom',Math.max(0,innerHeight-top-h)+'px');
 }
 viewport();window.addEventListener('resize',viewport);
 window.visualViewport?.addEventListener('resize',viewport);window.visualViewport?.addEventListener('scroll',viewport);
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
 $('pwaPersist').addEventListener('click',()=>setTimeout(refresh,800));
})();
