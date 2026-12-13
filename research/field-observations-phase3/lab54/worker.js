"use strict";
// Only immutable application files. A failed install cannot take over an active worker.
const files=/*FILES*/;
const bucket="kinoko-shell-BUILD_ID";
self.addEventListener("install",e=>e.waitUntil((async()=>{
  const cache=await caches.open(bucket);
  for(const [url,expected] of Object.entries(files)){
    const r=await fetch(url,{cache:"no-store",credentials:"omit",redirect:"error"});
    const sum=await crypto.subtle.digest("SHA-256",await r.clone().arrayBuffer());
    if(!r.ok || Array.from(new Uint8Array(sum),n=>n.toString(16).padStart(2,"0")).join("")!==expected)
      throw Error("incomplete shell");
    await cache.put(url,r);
  }
})()));
self.addEventListener("activate",e=>e.waitUntil((async()=>{
  for(const name of await caches.keys())
    if(name.startsWith("kinoko-shell-") && name!==bucket)await caches.delete(name);
  await clients.claim();
})()));
self.addEventListener("fetch",e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=="GET"||u.origin!==location.origin||u.search)return;
  const path=u.pathname==="/"?"/index.html":u.pathname;
  if(Object.hasOwn(files,path))
    e.respondWith(caches.open(bucket).then(async c=>(await c.match(path))||Response.error()));
});
