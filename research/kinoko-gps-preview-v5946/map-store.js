'use strict';
// Local-only bounded map repository. Separate from Service Worker and GPS logs.
// The only geographic metadata is a user-selected plan or imported file's manifest.
(() => {
 const DB='kinoko-offline-maps-v1', VERSION=1, MiB=1024*1024;
 const LIMIT={regions:32,tiles:320,regionBytes:24*MiB,totalBytes:256*MiB,reserve:16*MiB,sourceBytes:128*MiB,sourceTiles:4096,tileBytes:256*1024,minZoom:12,maxZoom:18};
 const R=6371008.8, WORLD=2*Math.PI*R;
 const fail=code=>{throw Object.assign(new Error(code),{code})};
 const request=r=>new Promise((res,rej)=>{r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)});
 let opening=null;
 function db(){
  if(opening)return opening;
  opening=new Promise((resolve,reject)=>{
   const req=indexedDB.open(DB,VERSION);
   req.onupgradeneeded=()=>{const d=req.result;d.createObjectStore('regions',{keyPath:'id'});d.createObjectStore('tiles',{keyPath:'key'});d.createObjectStore('prefs')};
   req.onsuccess=()=>{req.result.onversionchange=()=>{req.result.close();opening=null};resolve(req.result)};
   req.onerror=()=>{opening=null;reject(req.error)};req.onblocked=()=>{opening=null;reject(Error('DB_BLOCKED'))};
  });return opening;
 }
 async function tx(stores,mode,work){
  const d=await db(),t=d.transaction(stores,mode);
  const done=new Promise((resolve,reject)=>{t.oncomplete=resolve;t.onabort=()=>reject(t.error||Error('DB_ABORT'));t.onerror=()=>{}});
  try{const result=await work(t);await done;return result}catch(e){try{t.abort()}catch{}await done.catch(()=>{});throw e}
 }
 const list=()=>tx(['regions'],'readonly',t=>request(t.objectStore('regions').getAll()));
 const region=id=>tx(['regions'],'readonly',t=>request(t.objectStore('regions').get(id)));
 const tile=key=>tx(['tiles'],'readonly',t=>request(t.objectStore('tiles').get(key)));
 const putRegion=r=>tx(['regions'],'readwrite',t=>request(t.objectStore('regions').put(r)));
 const pref=key=>tx(['prefs'],'readonly',t=>request(t.objectStore('prefs').get(key)));
 const setPref=(key,v)=>tx(['prefs'],'readwrite',t=>request(t.objectStore('prefs').put(v,key)));
 const sha=async data=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),v=>v.toString(16).padStart(2,'0')).join('');
 const key=(source,z,x,y)=>source.id+'/'+z+'/'+x+'/'+y;
 const coord=(z,x,y)=>z+'/'+x+'/'+y;
 const merc=(lat,lon)=>[(lon+180)/360,(1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2];
 const latlon=(u,v)=>[Math.atan(Math.sinh(Math.PI*(1-2*v)))*180/Math.PI,u*360-180];
 const uid=()=>Array.from(crypto.getRandomValues(new Uint8Array(12)),v=>v.toString(16).padStart(2,'0')).join('');
 const clean=(s,max=80)=>typeof s==='string'?s.trim().slice(0,max):'';
 const num=(x,a,b)=>typeof x==='number'&&Number.isFinite(x)&&x>=a&&x<=b;
 const int=(x,a,b)=>Number.isInteger(x)&&x>=a&&x<=b;
 const sample=style=>({id:'sample-v1-'+style,kind:'sample',style,title:style==='pale'?'架空の森・淡色':'架空の森・等高線',attribution:'架空地形（実地形ではありません）',revision:'合成 v1',min:12,max:18,bounds:[.5-8000/WORLD,.5-8000/WORLD,.5+8000/WORLD,.5+8000/WORLD]});
 function plan(source,center,radius,min,max){
  if(!source||!Array.isArray(center)||!num(center[0],0,1)||!num(center[1],0,1)||!num(radius,100,5000)||!int(min,LIMIT.minZoom,LIMIT.maxZoom)||!int(max,min,LIMIT.maxZoom)||min<source.min||max>source.max)fail('PLAN');
  const scale=WORLD*Math.cos(latlon(...center)[0]*Math.PI/180),d=radius/scale;
  const bounds=[center[0]-d,center[1]-d,center[0]+d,center[1]+d];
  if(bounds[0]<0||bounds[1]<0||bounds[2]>=1||bounds[3]>=1||bounds.some((v,i)=>i<2?v<source.bounds[i]-1e-12:v>source.bounds[i]+1e-12))fail('BOUNDS');
  const items=[];let count=0,missing=0,estimate=0;
  for(let z=min;z<=max;z++){
   const n=2**z,l=Math.floor(bounds[0]*n),t=Math.floor(bounds[1]*n),r=Math.ceil(bounds[2]*n)-1,b=Math.ceil(bounds[3]*n)-1;
   const countZ=(r-l+1)*(b-t+1);count+=countZ;
   if(count>LIMIT.tiles)return {count,over:true,missing:0,estimate:null,bounds,items:[]};
   for(let x=l;x<=r;x++)for(let y=t;y<=b;y++){
    const entry=source.kind==='sample'?null:source.index.get(coord(z,x,y));
    if(source.kind!=='sample'&&!entry){missing++;continue}
    const bytes=entry?entry.length:72*1024;
    items.push({z,x,y,key:key(source,z,x,y),limit:bytes,expected:entry?.sha256||null});estimate+=bytes;
   }
  }
  return {count,missing,estimate,bounds,items,over:estimate>LIMIT.regionBytes};
 }
 function metadata(s){return {id:s.id,kind:s.kind,style:s.style,title:s.title,attribution:s.attribution,revision:s.revision,min:s.min,max:s.max,bounds:s.bounds,...(s.demoAnchor?{demoAnchor:s.demoAnchor,demoRadius:s.demoRadius}:{})}}
 async function parsePack(file){
  if(!file||file.size<16||file.size>LIMIT.sourceBytes)fail('FILE_SIZE');
  const first=await file.slice(0,12).arrayBuffer();if(new TextDecoder().decode(first.slice(0,8))!=='KNMAP42\n')fail('FILE_FORMAT');
  const len=new DataView(first).getUint32(8,true);if(!int(len,10,2*MiB)||12+len>=file.size)fail('FILE_INDEX');
  const raw=await file.slice(12,12+len).arrayBuffer(),h=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
  if(h.schema!==1||!['local','synthetic'].includes(h.kind)||!['topo','pale','aerial','other'].includes(h.style)||!clean(h.title)||!clean(h.attribution,200)||!clean(h.revision)||!Array.isArray(h.tiles)||h.tiles.length<1||h.tiles.length>LIMIT.sourceTiles)fail('FILE_INDEX');
  const index=new Map();let end=0,min=19,max=0;
  const bounds=[1,1,0,0];
  for(const e of h.tiles){
   if(!int(e.z,LIMIT.minZoom,LIMIT.maxZoom)||!int(e.x,0,2**e.z-1)||!int(e.y,0,2**e.z-1)||!int(e.offset,0,file.size)||!int(e.length,16,LIMIT.tileBytes)||e.offset!==end||12+len+e.offset+e.length>file.size||!/^[0-9a-f]{64}$/.test(e.sha256)||!['image/png','image/jpeg','image/webp'].includes(e.mime))fail('FILE_INDEX');
   const k=coord(e.z,e.x,e.y);if(index.has(k))fail('FILE_DUP');index.set(k,e);
   end+=e.length;min=Math.min(min,e.z);max=Math.max(max,e.z);
   const n=2**e.z;bounds[0]=Math.min(bounds[0],e.x/n);bounds[1]=Math.min(bounds[1],e.y/n);bounds[2]=Math.max(bounds[2],(e.x+1)/n);bounds[3]=Math.max(bounds[3],(e.y+1)/n);
  }
  if(12+len+end!==file.size)fail('FILE_SIZE');
  let demoAnchor=null,demoRadius=null;
  if(h.demoAnchor!==undefined||h.demoRadius!==undefined){
   if(h.kind!=='local'||!Array.isArray(h.demoAnchor)||h.demoAnchor.length!==2||!num(h.demoAnchor[0],-80,80)||!num(h.demoAnchor[1],-179,179)||!int(h.demoRadius,100,5000))fail('FILE_INDEX');
   demoAnchor=merc(...h.demoAnchor);demoRadius=h.demoRadius;
   if(demoAnchor.some((v,i)=>v<bounds[i]||v>bounds[i+2]))fail('FILE_INDEX');
  }
  // PC export hints are for the import planner only. They never enable synthetic overlay.
  let hint={};
  if(h.planCenter!==undefined||h.planRadius!==undefined){
   if(h.kind!=='local'||demoAnchor||!Array.isArray(h.planCenter)||h.planCenter.length!==2||
     !num(h.planCenter[0],-80,80)||!num(h.planCenter[1],-179,179)||!int(h.planRadius,100,5000))fail('FILE_INDEX');
   const center=merc(...h.planCenter);
   if(center.some((v,i)=>v<bounds[i]||v>bounds[i+2]))fail('FILE_INDEX');
   hint={planCenter:center,planRadius:h.planRadius}
  }
  return {...hint,id:'pack-'+await sha(raw),kind:h.kind==='synthetic'?'pack-synthetic':'local',style:h.style,title:clean(h.title),attribution:clean(h.attribution,200),revision:clean(h.revision),min,max,bounds,index,file,base:12+len,...(demoAnchor?{demoAnchor,demoRadius}:{})};
 }
 async function packBlob(s,item){
  const e=s.index.get(coord(item.z,item.x,item.y));if(!e)fail('SOURCE_MISSING');
  return s.file.slice(s.base+e.offset,s.base+e.offset+e.length,e.mime);
 }
 async function validateBlob(blob,expected,limit=LIMIT.tileBytes,decode=true){
  if(!(blob instanceof Blob)||blob.size<16||blob.size>limit||!['image/png','image/jpeg','image/webp'].includes(blob.type))fail('BAD_TILE');
  // Header sniff before decode; prevent arbitrarily large images/HTML. PNG/JPEG/WebP dimensions checked after decode.
  const b=new Uint8Array(await blob.arrayBuffer());
  const png=b[0]===137&&b[1]===80&&b[2]===78&&b[3]===71&&b[4]===13&&b[5]===10&&b[6]===26&&b[7]===10;
  const jpg=b[0]===255&&b[1]===216&&b[2]===255;
  const webp=b[0]===82&&b[1]===73&&b[2]===70&&b[3]===70&&b[8]===87&&b[9]===69&&b[10]===66&&b[11]===80;
  if(png!== (blob.type==='image/png')||jpg!==(blob.type==='image/jpeg')||webp!==(blob.type==='image/webp'))fail('BAD_TILE');
  const dv=new DataView(b.buffer);
  let w=0,h=0;
  if(png){if(b.length<24)fail('BAD_TILE');w=dv.getUint32(16);h=dv.getUint32(20)}
  else if(jpg){
   let n=2;
   while(n+4<=b.length&&b[n]===255){
    while(b[n]===255)n++;const m=b[n++];
    if(m===0xd9||m===0xda||n+2>b.length)break;
    const length=dv.getUint16(n);if(length<2||n+length>b.length)break;
    if([0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf].includes(m)&&length>=7){h=dv.getUint16(n+3);w=dv.getUint16(n+5);break}
    n+=length;
   }
  }else if(webp&&b.length>=30){
   const tag=String.fromCharCode(...b.slice(12,16));
   if(tag==='VP8X'){w=1+b[24]+(b[25]<<8)+(b[26]<<16);h=1+b[27]+(b[28]<<8)+(b[29]<<16)}
   else if(tag==='VP8L'&&b[20]===0x2f){const v=dv.getUint32(21,true);w=(v&0x3fff)+1;h=((v>>>14)&0x3fff)+1}
   else if(tag==='VP8 '&&b[23]===0x9d&&b[24]===1&&b[25]===0x2a){w=dv.getUint16(26,true)&0x3fff;h=dv.getUint16(28,true)&0x3fff}
  }
  if(w!==256||h!==256)fail('BAD_TILE');
  const hash=await sha(b);if(expected&&hash!==expected)fail('HASH');
  if(decode){
   const bitmap=await createImageBitmap(blob);
   const good=bitmap.width===256&&bitmap.height===256;
   bitmap.close();if(!good)fail('BAD_TILE');
  }
  return hash;
 }
 async function validRecord(rec,item,decode=false){
  if(!rec||rec.key!==item.key||rec.bytes!==rec.blob?.size||rec.bytes>item.limit||rec.hash!== (item.expected||rec.hash))return false;
  try{return await validateBlob(rec.blob,item.expected||rec.hash,item.limit,decode)===rec.hash}catch{return false}
 }
 // Use a cursor for bytes/reference accounting; never materialize all image Blobs simultaneously.
 async function inventory(){
  const d=await db(),t=d.transaction('tiles','readonly'),s=t.objectStore('tiles');
  return new Promise((resolve,reject)=>{const entries=new Map();let bytes=0;const req=s.openCursor();req.onsuccess=()=>{const c=req.result;if(!c)return;const v=c.value;entries.set(v.key,{bytes:v.bytes,hash:v.hash});bytes+=v.bytes;c.continue()};t.oncomplete=()=>resolve({bytes,entries});t.onabort=()=>reject(t.error);req.onerror=()=>reject(req.error)});
 }
 async function capacity(items){
  const inv=await inventory();
  const required=items.reduce((n,i)=>{const e=inv.entries.get(i.key);return n+(!e?i.limit:(i.expected&&i.expected!==e.hash?Math.max(0,i.limit-e.bytes):0))},0);
  let available=null;
  try{const v=await navigator.storage.estimate();if(Number.isFinite(v.quota)&&Number.isFinite(v.usage))available=Math.max(0,v.quota-v.usage)}catch{}
  return {used:inv.bytes,required,available,total:inv.bytes+required,ok:inv.bytes+required<=LIMIT.totalBytes&&(available==null||required+LIMIT.reserve<=available)}
 }
 function ids(rows){const used=new Set();for(const r of rows)for(const version of [r.active,r.job])if(version)for(const i of version.items)used.add(i.key);return used}
 async function collect(){
  const keep=ids(await list());
  await tx(['tiles'],'readwrite',t=>new Promise((resolve,reject)=>{const q=t.objectStore('tiles').openKeyCursor();q.onsuccess=()=>{const c=q.result;if(!c){resolve();return}if(!keep.has(c.primaryKey))t.objectStore('tiles').delete(c.primaryKey);c.continue()};q.onerror=()=>reject(q.error)}))
 }
 async function exclusive(work){
  if(!navigator.locks)fail('LOCK_UNSUPPORTED');
  return navigator.locks.request('kinoko-map-write-v1',{mode:'exclusive',ifAvailable:true},lock=>{if(!lock)fail('BUSY');return work()})
 }
 function makeJob(source,plan,draft){
  if(plan.over||plan.missing||plan.items.length!==plan.count||!plan.count)fail('PLAN');
  return {source:metadata(source),center:draft.center,radius:draft.radius,min:draft.min,max:draft.max,bounds:plan.bounds,items:plan.items,started:new Date().toISOString(),status:'pending',done:0,failed:0,bytes:0}
 }
 async function createOrStage({id,name,source,plan,draft}){
  return exclusive(async()=>{
   const rows=await list();let r=id?rows.find(r=>r.id===id):null;
   if(id&&!r)fail('REGION_MISSING');
   if(r?.job)fail('JOB_EXISTS');
   if(!r&&rows.length>=LIMIT.regions)fail('REGION_LIMIT');
   const job=makeJob(source,plan,draft),c=await capacity(job.items);if(!c.ok)fail('QUOTA');
   if(!r)r={id:uid(),name:clean(name,40)||source.title,created:new Date().toISOString(),active:null,job:null};
   r.job=job;await putRegion(r);return r
  })
 }
 async function verifyVersion(version,notify=()=>{}){
  let count=0,bytes=0,failed=0;
  for(const i of version.items){
   const rec=await tile(i.key);
   if(await validRecord(rec,i)){count++;bytes+=rec.bytes}else failed++;
   notify({done:count,failed,bytes,total:version.items.length})
  }
  return {done:count,failed,bytes}
 }
 async function run(id,source,read,onProgress=()=>{},shouldStop=()=>false){
  return exclusive(async()=>{
   const r=await region(id);if(!r?.job)fail('JOB_MISSING');const j=r.job;
   if(j.source.id!==source.id)fail('SOURCE_MISMATCH');
   const c=await capacity(j.items);if(!c.ok)fail('QUOTA');let storedBytes=c.used;
   j.status='saving';j.done=0;j.failed=0;j.bytes=0;await putRegion(r);
   const update=()=>onProgress({...j,total:j.items.length,items:undefined});
   let stopped=false,err='';
   try{
    for(const i of j.items){
     if(shouldStop()){stopped=true;break}
     let rec=await tile(i.key);
     if(!await validRecord(rec,i)){
      const b=await read(source,i);
      if(shouldStop()){stopped=true;break}
      const hash=await validateBlob(b,i.expected,i.limit,true);
      const nextBytes=storedBytes-(rec?.bytes||0)+b.size;if(nextBytes>LIMIT.totalBytes)fail('QUOTA');
      rec={key:i.key,bytes:b.size,hash,blob:b};
      // Under the exclusive writer lock, also account for repaired tiles that grow.
      await tx(['tiles'],'readwrite',t=>request(t.objectStore('tiles').put(rec)));storedBytes=nextBytes;
     }
     i.expected=rec.hash;j.done++;j.bytes+=rec.bytes;await putRegion(r);update();
     await new Promise(res=>setTimeout(res,0));
    }
   }catch(e){j.failed++;err=e.code|| (e.name==='QuotaExceededError'?'QUOTA':'READ_FAILED')}
   if(stopped||err){j.status=stopped?'paused':'failed';j.error=err;await putRegion(r);update();return r}
   const check=await verifyVersion(j,onProgress);
   if(check.failed){Object.assign(j,check,{status:'failed',error:'HASH'});await putRegion(r);update();return r}
   const now=new Date().toISOString();
   r.active={...j,...check,status:'complete',saved:r.active?.saved||now,updated:now};delete r.active.error;r.job=null;
   await putRegion(r);await collect();return r
  })
 }
 async function audit(id,notify){
  return exclusive(async()=>{const r=await region(id);if(!r?.active)fail('REGION_MISSING');const check=await verifyVersion(r.active,notify);Object.assign(r.active,check,{status:check.failed?'damaged':'complete',checked:new Date().toISOString()});await putRegion(r);return r})
 }
 async function repair(id){
  return exclusive(async()=>{const r=await region(id);if(!r?.active||r.job)fail('JOB_EXISTS');r.job={...structuredClone(r.active),status:'pending',done:0,failed:0,bytes:0,started:new Date().toISOString()};await putRegion(r);return r})
 }
 async function rename(id,name){return exclusive(async()=>{const r=await region(id);if(!r)fail('REGION_MISSING');r.name=clean(name,40)||r.name;await putRegion(r);return r})}
 async function cancelJob(id){return exclusive(async()=>{const r=await region(id);if(!r)return;if(r.active){r.job=null;await putRegion(r)}else await tx(['regions'],'readwrite',t=>request(t.objectStore('regions').delete(id)));await collect()})}
 async function remove(id){return exclusive(async()=>{await tx(['regions'],'readwrite',t=>request(t.objectStore('regions').delete(id)));await collect()})}
 // Reference only the authenticated catalog's selected synthetic-compatible map.
 // Pack id hashes its entire validated header (including image checksums).
 // No map name, coordinate or hash is written outside the encrypted vault by this feature.
 const refKeys=['regionId','sourceId','center','radius','min','max','anchor','name'];
 const referenceOK=r=>r===null||!!(r&&typeof r==='object'&&Object.keys(r).length===refKeys.length&&refKeys.every(k=>Object.hasOwn(r,k))&&
   /^[a-f0-9]{24}$/.test(r.regionId)&&typeof r.regionId==='string'&&typeof r.sourceId==='string'&&
   /^(sample-v1-(topo|pale)|pack-[a-f0-9]{64})$/.test(r.sourceId)&&Array.isArray(r.center)&&r.center.length===2&&r.center.every(n=>num(n,0,1))&&
   num(r.radius,100,5000)&&int(r.min,12,18)&&int(r.max,r.min,18)&&
   (r.anchor===null||Array.isArray(r.anchor)&&r.anchor.length===2&&r.anchor.every(n=>num(n,0,1)))&&
   typeof r.name==='string'&&r.name.length<=80);
 function reference(region){
  const a=region?.active,s=a?.source;
  if(!s||!(s.kind==='sample'||s.kind==='pack-synthetic'||s.kind==='local'&&s.demoAnchor))return null;
  const r={regionId:region.id,sourceId:s.id,center:[...a.center],radius:a.radius,min:a.min,max:a.max,anchor:s.demoAnchor?[...s.demoAnchor]:null,name:region.name};
  if(!referenceOK(r))throw Error('map-reference');return r
 }
 const samePlan=(a,b)=>!!a&&!!b&&a.sourceId===b.sourceId&&a.radius===b.radius&&a.min===b.min&&a.max===b.max&&
  JSON.stringify(a.center)===JSON.stringify(b.center)&&JSON.stringify(a.anchor)===JSON.stringify(b.anchor);
 function resolveReference(ref,rows){
  if(ref===undefined)return {kind:'unknown',region:null};
  if(ref===null)return {kind:'builtin',region:null};
  const matches=rows.filter(r=>r.active?.status==='complete'&&samePlan(ref,reference(r)));
  const exact=matches.find(r=>r.id===ref.regionId);
  if(exact)return {kind:'recorded',region:exact};
  if(matches.length===1)return {kind:'reacquired',region:matches[0]};
  return {kind:matches.length?'ambiguous':'missing',region:null}
 }
 window.MapStore=Object.freeze({reference,referenceOK,samePlan,resolveReference,LIMIT,WORLD,DB,coord,key,merc,latlon,sample,plan,parsePack,packBlob,validateBlob,validRecord,metadata,list,region,tile,pref,setPref,inventory,capacity,createOrStage,run,audit,repair,rename,cancelJob,remove});
})();
