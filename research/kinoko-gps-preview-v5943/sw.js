'use strict';
// Generated release metadata from build-release.mjs. No GPS or user data enters this worker.
const RELEASE={"version":"5.9 Preview 4.3","build":"835987850c70351928a2bd66","changes":"合成探索記録1件の端末内暗号化保存・復元。実GPS保存は引き続き禁止。","assets":{"index.html":{"bytes":31323,"sha256":"6002864fe3857021c551617a06f5144a94066d188566ae65e103713bf8aa95be"},"navigation.js":{"bytes":50936,"sha256":"89d70a1af7c09ce7b23f2c4ba9899ab1d137bff21ae0982d8ebb5ce51479784f"},"pwa.css":{"bytes":1393,"sha256":"cd849dd49011ba5804beeb0170785a294498fc8a44a3de23fba2d81acb4f3126"},"pwa.js":{"bytes":9014,"sha256":"1eec4c8c3ed6b23dd3ea5a89cf852318eae035e77a187faeb6553279e3b89ae0"},"maps.css":{"bytes":3924,"sha256":"07d7b00aa99f115aa025b8be33c22c25dddccc69f29e3d438d7f52295a27eb61"},"map-store.js":{"bytes":15501,"sha256":"fca0e5621ccd8eacb900ea696eb56494836bcfb4288042ce575901fa6faca9c0"},"map-render.js":{"bytes":9641,"sha256":"b37eaa19bc215b325236f9d9cfd74537468ddd0cf49509a88698f7824998be87"},"map-ui.js":{"bytes":21332,"sha256":"e5ee47e9d2f893bd611ea6e705e1ab299740a05e7d182173703b425ea54e5193"},"vault.js":{"bytes":14878,"sha256":"fb0b3280fae691a92252f67fb636e93dcd9f07447bd18bb1922a823cc52b492f"},"manifest.webmanifest":{"bytes":658,"sha256":"f4e50b1cbee1399298a2d18387cf67bfc8c50073e688a6d35cd1a5e33501fd1f"},"icon-192.png":{"bytes":9524,"sha256":"ef2708cbb0e2f04929a0d0be54b6913cc85927e7c716617ee1804823758949a5"},"icon-512.png":{"bytes":22504,"sha256":"3a42a225e11f7531b22ef382415378a8debcf4f34172046c46d20f1490fc0d3d"},"icon-maskable.png":{"bytes":22504,"sha256":"3a42a225e11f7531b22ef382415378a8debcf4f34172046c46d20f1490fc0d3d"}}};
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
