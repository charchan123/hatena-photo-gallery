'use strict';
// Generated release metadata from build-release.mjs. No GPS or user data enters this worker.
const RELEASE={"version":"5.9 Preview 4.5","build":"b6cec1ec2f01398b1388bab8","changes":"保存ボタン・履歴検索・地図追従・発見ピン・端末内音声対応。実GPS保存は禁止。","assets":{"index.html":{"bytes":36381,"sha256":"e80af9bf30d1783b2b3d7b0815f54aafadf3c404777dc6d54ef75f7d8fca2d8a"},"navigation.js":{"bytes":54529,"sha256":"cdd42d3ee7efbfeabe3ac5e3441a5aec04697e2052cb322b83a823d32336b7ec"},"pwa.css":{"bytes":1393,"sha256":"cd849dd49011ba5804beeb0170785a294498fc8a44a3de23fba2d81acb4f3126"},"pwa.js":{"bytes":9043,"sha256":"3eb0c7292510c27d5bc2c93c1c8c70b5196c19f40ef7f9cc69f5c8b8dacfb1ab"},"maps.css":{"bytes":3924,"sha256":"07d7b00aa99f115aa025b8be33c22c25dddccc69f29e3d438d7f52295a27eb61"},"map-store.js":{"bytes":15501,"sha256":"fca0e5621ccd8eacb900ea696eb56494836bcfb4288042ce575901fa6faca9c0"},"map-render.js":{"bytes":9641,"sha256":"b37eaa19bc215b325236f9d9cfd74537468ddd0cf49509a88698f7824998be87"},"map-ui.js":{"bytes":21332,"sha256":"e5ee47e9d2f893bd611ea6e705e1ab299740a05e7d182173703b425ea54e5193"},"replay.js":{"bytes":7144,"sha256":"e262c337538e6e435024af8df54f173e0eab8d1b077b195ae384f86be8cfb0a4"},"history.css":{"bytes":2828,"sha256":"ca2bb5b252bb5a1b3d9d98c8ab11a1d07738275724088528768eae5c84d8574b"},"vault.js":{"bytes":28880,"sha256":"915a0a1445545f62e0f0add576d71730eaabecbdbba82de44f433b3e230a77e1"},"search.js":{"bytes":2412,"sha256":"cb360f6737a37634b6b79abc1f6f2b04515f723aa4565e4e0f36633392330426"},"voice.js":{"bytes":3313,"sha256":"29bd4c4a8bcba00c4758ed0f66beb964c316943010e247db81020ce49868a149"},"improvements.css":{"bytes":2463,"sha256":"ac927e7db73d51b072a76f08dd33c47fcfa2445719c0829011087121e1a4f3af"},"manifest.webmanifest":{"bytes":760,"sha256":"aebb553ce4ed41cf04e9223a04c48155963fcb64600d7337c32663ae1e3ed5ab"},"icon-192.png":{"bytes":9524,"sha256":"ef2708cbb0e2f04929a0d0be54b6913cc85927e7c716617ee1804823758949a5"},"icon-512.png":{"bytes":22504,"sha256":"3a42a225e11f7531b22ef382415378a8debcf4f34172046c46d20f1490fc0d3d"},"icon-maskable.png":{"bytes":22504,"sha256":"3a42a225e11f7531b22ef382415378a8debcf4f34172046c46d20f1490fc0d3d"}}};
const PREFIX='kinoko-p5941-shell-';
const CACHE=PREFIX+RELEASE.build;
const SCOPE=new URL(self.registration.scope);
const pathFor=name=>new URL(name,SCOPE).href;
const assets=Object.keys(RELEASE.assets);
const scopeClients=async()=> (await clients.matchAll({type:'window',includeUncontrolled:true}))
  .filter(c=>new URL(c.url).origin===SCOPE.origin&&new URL(c.url).pathname.startsWith(SCOPE.pathname));
async function valid(response,name){
 if(!response||response.status!==200)return false;
 try{
  const b=await response.clone().arrayBuffer();
  if(b.byteLength!==RELEASE.assets[name].bytes)return false;
  const hex=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
  return hex===RELEASE.assets[name].sha256;
 }catch{return false}
}
async function download(name){
 const response=await fetch(pathFor(name),{cache:'no-store',redirect:'error',credentials:'same-origin',referrerPolicy:'no-referrer'});
 if(!await valid(response,name))throw new Error('asset integrity failure');
 return response;
}
async function verify(cache,repair=false){
 const missing=[];
 for(const name of assets){
  if(await valid(await cache.match(pathFor(name)),name))continue;
  if(repair){
   try{await cache.put(pathFor(name),await download(name));continue}catch{}
  }
  missing.push(name);
 }
 return missing;
}
self.addEventListener('install',event=>event.waitUntil((async()=>{
 // Cache identity changes for any content or worker-code change. Never delete another build.
 const cache=await caches.open(CACHE);
 try{
  for(const name of assets)await cache.put(pathFor(name),await download(name));
  if((await verify(cache)).length)throw new Error('incomplete shell');
 }catch(e){await caches.delete(CACHE);throw e}
 // No skipWaiting here. An existing exploration never receives an automatic page reload.
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
 const cache=await caches.open(CACHE);
 // Retain previous shell if this build is incomplete (e.g. user deleted data during installation).
 if(!(await verify(cache)).length){
  for(const key of await caches.keys())if(key.startsWith(PREFIX)&&key!==CACHE)await caches.delete(key);
 }
 await clients.claim();
})()));
const recovery=()=>new Response(`<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><title>キノコ探索ナビ｜起動準備不足</title><style>body{font:17px/1.6 sans-serif;max-width:38rem;padding:24px;margin:auto;color:#254735}a{display:inline-block;padding:12px;background:#28593f;color:white;border-radius:8px}</style><h1>オフライン起動準備不足</h1><p>必要なアプリファイルを確認できません。位置情報は取得していません。</p><p>初回導入時と同じPC・ADB転送・URLに再接続し、再確認してください。別版が待機中の場合は、探索を終了・破棄してすべてのアプリ画面を閉じてから起動してください。</p><a href="/kinoko-pwa/">再確認</a></html>`,{status:503,headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Referrer-Policy':'no-referrer'}});
self.addEventListener('fetch',event=>{
 const u=new URL(event.request.url);
 // Never relay or cache map, GPS data, query strings, uploads, or third-party resources.
 if(u.origin!==SCOPE.origin||!u.pathname.startsWith(SCOPE.pathname)||u.search||event.request.method!=='GET'){
  event.respondWith(Response.error());return;
 }
 const name=u.pathname===SCOPE.pathname?'index.html':u.pathname.slice(SCOPE.pathname.length);
 if(!assets.includes(name)){event.respondWith(new Response('',{status:404}));return}
 event.respondWith((async()=>{
  const cache=await caches.open(CACHE);
  if(event.request.mode==='navigate'){
   if((await verify(cache,true)).length)return recovery();
   return await cache.match(pathFor('index.html'));
  }
  const current=await cache.match(pathFor(name));
  if(await valid(current,name))return current;
  try{const response=await download(name);await cache.put(pathFor(name),response.clone());return response}
  catch{return new Response('',{status:503})}
 })().catch(()=>event.request.mode==='navigate'?recovery():new Response('',{status:503})));
});
self.addEventListener('message',event=>{
 const port=event.ports[0],source=event.source;
 if(!port||!source||!source.url||new URL(source.url).origin!==SCOPE.origin||!new URL(source.url).pathname.startsWith(SCOPE.pathname))return;
 const type=event.data?.type;
 event.waitUntil((async()=>{
  if(type==='STATUS'||type==='REPAIR'){
   const missing=await verify(await caches.open(CACHE),type==='REPAIR');
   port.postMessage({version:RELEASE.version,build:RELEASE.build,changes:RELEASE.changes,ready:!missing.length,missing});
  }else if(type==='ACTIVATE'){
   const windows=await scopeClients();
   if(windows.length!==1||windows[0].id!==source.id){port.postMessage({ok:false,reason:'ほかのアプリ画面を閉じてください。'});return}
   if((await verify(await caches.open(CACHE))).length){port.postMessage({ok:false,reason:'更新ファイルが不足しています。'});return}
   port.postMessage({ok:true});
   await self.skipWaiting();
  }
 })().catch(()=>port.postMessage({ok:false,ready:false,reason:'アプリファイルの確認に失敗しました。'})));
});
