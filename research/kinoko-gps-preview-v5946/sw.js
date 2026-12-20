'use strict';
// Generated release metadata from build-release.mjs. No GPS or user data enters this worker.
const RELEASE={"version":"5.9 Preview 4.6.2","build":"4543e918c255d1d5c57aab68","changes":"履歴ごとの暗号化地図紐づけ・標高線上の発見番号・スマートフォン縦表示優先。実GPS保存禁止。","assets":{"index.html":{"bytes":42440,"sha256":"2abab67fa6daa80a0bcd30b576133697aa29534052bc62f589ad2c26066fd7f8"},"navigation.js":{"bytes":55003,"sha256":"0ca907f0408e112dc6a1dc372ba85bcac81597dbe9b5d0bdc48651ed3bcbf827"},"pwa.css":{"bytes":1393,"sha256":"cd849dd49011ba5804beeb0170785a294498fc8a44a3de23fba2d81acb4f3126"},"pwa.js":{"bytes":9089,"sha256":"9dca45d1acec451b32ab87349a06f4102fa937bfcae0233cefcea01c2e4d6b07"},"maps.css":{"bytes":3924,"sha256":"07d7b00aa99f115aa025b8be33c22c25dddccc69f29e3d438d7f52295a27eb61"},"map-store.js":{"bytes":18292,"sha256":"d57942e0f72971e790ea7edc41528cf2fe07f16ee6a9908962fb4dd9b01f21a9"},"map-render.js":{"bytes":9874,"sha256":"f8886ceebe9cad6c595b56cdb650e3c6037cf4a827832df174b53adb45c44f13"},"map-ui.js":{"bytes":26683,"sha256":"bd4bf08cc17ae042e8636d72e885691927a84b0b948188240a1fa4e7b707e9cc"},"replay.js":{"bytes":8020,"sha256":"421880f0108c9b578e6618577f7fa9a1da09febdced7b3b71f4e2e153c1448eb"},"history.css":{"bytes":2828,"sha256":"ca2bb5b252bb5a1b3d9d98c8ab11a1d07738275724088528768eae5c84d8574b"},"vault.js":{"bytes":32962,"sha256":"ce5173db0ade025c71575ecbe8e27f4f7f9b3e026fef0de4bc436b5db4b18817"},"search.js":{"bytes":2412,"sha256":"cb360f6737a37634b6b79abc1f6f2b04515f723aa4565e4e0f36633392330426"},"voice.js":{"bytes":12510,"sha256":"dd086c127a1434fc59bf4ec22311a6882b1d90fd22831089ed5d5c9a79814004"},"ui451.js":{"bytes":4835,"sha256":"bd5d574727e0abc2b909df04e80e82af12bede298ce7b7f730c2ca4672bf955b"},"improvements.css":{"bytes":6587,"sha256":"15b365079b55cc4f094579fa0fdb37ec422378b2785531ddc76f079c0c3357c8"},"field.js":{"bytes":5464,"sha256":"566a7c55f6b448fd40d79a5bd7b883dbf75fd3beeb6e12b239c6812bf950527c"},"field.css":{"bytes":17902,"sha256":"a45b51f3962633e6356c7535ee6fe9a36cac33fe24ea584c5e20104a70c73646"},"manifest.webmanifest":{"bytes":760,"sha256":"aebb553ce4ed41cf04e9223a04c48155963fcb64600d7337c32663ae1e3ed5ab"},"icon-192.png":{"bytes":9524,"sha256":"ef2708cbb0e2f04929a0d0be54b6913cc85927e7c716617ee1804823758949a5"},"icon-512.png":{"bytes":22504,"sha256":"3a42a225e11f7531b22ef382415378a8debcf4f34172046c46d20f1490fc0d3d"},"icon-maskable.png":{"bytes":22504,"sha256":"3a42a225e11f7531b22ef382415378a8debcf4f34172046c46d20f1490fc0d3d"}}};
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
