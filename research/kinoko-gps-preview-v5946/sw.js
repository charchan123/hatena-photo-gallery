'use strict';
// Generated release metadata from build-release.mjs. No GPS or user data enters this worker.
const RELEASE={"version":"5.9 Preview 4.6.1","build":"6fa6ba48696af45670f51d79","changes":"表示領域に合わせて探索・再生の主要操作を確保。地図・暗号化履歴互換。実GPSは一時表示のみ。","assets":{"index.html":{"bytes":42113,"sha256":"607045383493e8b7b751b1124667c92f3f72d758e394998570336a6810ebad14"},"navigation.js":{"bytes":54349,"sha256":"c31e5e107ccb5d339ea6317803c159ab47f59688478886ec20201b29d929c7b6"},"pwa.css":{"bytes":1393,"sha256":"cd849dd49011ba5804beeb0170785a294498fc8a44a3de23fba2d81acb4f3126"},"pwa.js":{"bytes":9089,"sha256":"7f71eeba3e8a59d23f36f17ee8007cd20c24c03b1ee29a16f46835d1ffd82234"},"maps.css":{"bytes":3924,"sha256":"07d7b00aa99f115aa025b8be33c22c25dddccc69f29e3d438d7f52295a27eb61"},"map-store.js":{"bytes":16218,"sha256":"04d4b34978952bcddc7009e8fc98872aeed1c3cc74083833d5e75163cad7a4ed"},"map-render.js":{"bytes":9757,"sha256":"17445a13fb7be219bf5315693cb6caf351d3416a5e1fbfdf9e1b468f4cd9ae63"},"map-ui.js":{"bytes":22294,"sha256":"f8cd0845eb209c8ed9bacc23b104126a9198452de08cc1d37bc3d46a0417586c"},"replay.js":{"bytes":7568,"sha256":"95ebce48840f42ef362f3f9c4bd5172a258a7f8fcee9818170899af9e4d4d267"},"history.css":{"bytes":2828,"sha256":"ca2bb5b252bb5a1b3d9d98c8ab11a1d07738275724088528768eae5c84d8574b"},"vault.js":{"bytes":31029,"sha256":"6e50402851e8471e87be4b7abd7d530cd5679efb68f52c847a77e6489930a171"},"search.js":{"bytes":2412,"sha256":"cb360f6737a37634b6b79abc1f6f2b04515f723aa4565e4e0f36633392330426"},"voice.js":{"bytes":12510,"sha256":"dd086c127a1434fc59bf4ec22311a6882b1d90fd22831089ed5d5c9a79814004"},"ui451.js":{"bytes":3487,"sha256":"3daf6ccd103f2cd5afa69d7594f4ca3b09111569c5cef61eee7230e005a68179"},"improvements.css":{"bytes":6587,"sha256":"15b365079b55cc4f094579fa0fdb37ec422378b2785531ddc76f079c0c3357c8"},"field.js":{"bytes":5244,"sha256":"48bd575563803f236893ee38a9f5ed186b3ded41bbc9b4adbfb37fb49f9b47f2"},"field.css":{"bytes":16601,"sha256":"26347871ee3f6beba0938d65ad0193951fdabeb6a4d0de15917405544aab8d12"},"manifest.webmanifest":{"bytes":760,"sha256":"aebb553ce4ed41cf04e9223a04c48155963fcb64600d7337c32663ae1e3ed5ab"},"icon-192.png":{"bytes":9524,"sha256":"ef2708cbb0e2f04929a0d0be54b6913cc85927e7c716617ee1804823758949a5"},"icon-512.png":{"bytes":22504,"sha256":"3a42a225e11f7531b22ef382415378a8debcf4f34172046c46d20f1490fc0d3d"},"icon-maskable.png":{"bytes":22504,"sha256":"3a42a225e11f7531b22ef382415378a8debcf4f34172046c46d20f1490fc0d3d"}}};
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
