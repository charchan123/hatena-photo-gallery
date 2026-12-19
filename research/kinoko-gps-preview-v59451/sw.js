'use strict';
// Generated release metadata from build-release.mjs. No GPS or user data enters this worker.
const RELEASE={"version":"5.9 Preview 4.5.1","build":"0b4ed80bf2b6f3686619e499","changes":"固定ヘッダー、一括・個別音声、容量管理と上限拡張。実GPS保存は禁止。","assets":{"index.html":{"bytes":39825,"sha256":"9d53083b4850f0eac9e01b2f5d4db90afc8d8822ab1892757d5351a5daeebced"},"navigation.js":{"bytes":54661,"sha256":"576ffbbd0bc92747ac7ba85131f070df9b977c3f3cc3c4ce382fafd76d4ada95"},"pwa.css":{"bytes":1393,"sha256":"cd849dd49011ba5804beeb0170785a294498fc8a44a3de23fba2d81acb4f3126"},"pwa.js":{"bytes":9049,"sha256":"d3027f2084721ac991e34bc3d3e6b91dcee755164f8b4935165dda7ff9a48a3e"},"maps.css":{"bytes":3924,"sha256":"07d7b00aa99f115aa025b8be33c22c25dddccc69f29e3d438d7f52295a27eb61"},"map-store.js":{"bytes":15671,"sha256":"c9632d9c9136d81a95ddb8f4d91c37bf5ee0d93b743d2ef274b015d10c8ae630"},"map-render.js":{"bytes":9641,"sha256":"b37eaa19bc215b325236f9d9cfd74537468ddd0cf49509a88698f7824998be87"},"map-ui.js":{"bytes":22077,"sha256":"68b684a18b496857711dfdd33364ce9346d4ece673151f5c16a9c210a3935678"},"replay.js":{"bytes":7144,"sha256":"e262c337538e6e435024af8df54f173e0eab8d1b077b195ae384f86be8cfb0a4"},"history.css":{"bytes":2828,"sha256":"ca2bb5b252bb5a1b3d9d98c8ab11a1d07738275724088528768eae5c84d8574b"},"vault.js":{"bytes":30751,"sha256":"4749b70f6d67e9d5afb0c06470f8274c6dfff9e9f4208fa4bc9628115e65e186"},"search.js":{"bytes":2412,"sha256":"cb360f6737a37634b6b79abc1f6f2b04515f723aa4565e4e0f36633392330426"},"voice.js":{"bytes":10683,"sha256":"ac933c451700e331c9e2e6aa001c2e4602655ef547fdac0e1d37c7cc4f9a5324"},"ui451.js":{"bytes":1966,"sha256":"ac116574a46138813e7d69a43fa85b241f256ad49d7eb27fca8f0e349a7c10b2"},"improvements.css":{"bytes":5965,"sha256":"ffd6d67a282319c62d509b9d1c4ceeb830f85dee470b59169171d5df2e5242f9"},"manifest.webmanifest":{"bytes":760,"sha256":"aebb553ce4ed41cf04e9223a04c48155963fcb64600d7337c32663ae1e3ed5ab"},"icon-192.png":{"bytes":9524,"sha256":"ef2708cbb0e2f04929a0d0be54b6913cc85927e7c716617ee1804823758949a5"},"icon-512.png":{"bytes":22504,"sha256":"3a42a225e11f7531b22ef382415378a8debcf4f34172046c46d20f1490fc0d3d"},"icon-maskable.png":{"bytes":22504,"sha256":"3a42a225e11f7531b22ef382415378a8debcf4f34172046c46d20f1490fc0d3d"}}};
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
