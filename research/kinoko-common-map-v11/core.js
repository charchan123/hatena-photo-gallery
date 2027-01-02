'use strict';
// Public sources only. No network calls, telemetry, persistent browser state or geolocation.
const enc=new TextEncoder(),dec=new TextDecoder('utf-8',{fatal:true}),rad=Math.PI/180;
const must=(b,msg='形式または整合性を確認できません')=>{if(!b)throw Object.assign(Error(msg),{safe:true})};
const hex=b=>Array.from(b,x=>x.toString(16).padStart(2,'0')).join('');
function b64(u){let s='';for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode(...u.subarray(i,i+8192));return btoa(s)}
const un64=s=>Uint8Array.from(atob(s),a=>a.charCodeAt(0));
const square=(x,y,w,h=w)=>[x-w/(222.64*Math.cos(y*rad)),y-h/222.64,x+w/(222.64*Math.cos(y*rad)),y+h/222.64];
function dims([a,b,c,d]){return [(c-a)*111.32*Math.cos((b+d)*rad/2),(d-b)*111.32]}
function valid(B){return Array.isArray(B)&&B.length===4&&B.every(Number.isFinite)&&B[0]>=120&&B[2]<=155&&B[1]>=20&&B[3]<=48&&B[0]<B[2]&&B[1]<B[3]}
const inside=(B,x,y)=>x>=B[0]&&x<=B[2]&&y>=B[1]&&y<=B[3];
const canvas=(w,h)=>Object.assign(document.createElement('canvas'),{width:w,height:h});
function geo(B){
 let [a,b,c,d]=B,[l,t]=KN.merc(d,a),[r,u]=KN.merc(b,c);
 return {l,t,r,u,xy(x,y){let [i,j]=KN.merc(y,x);return [(i-l)/(r-l),(j-t)/(u-t)]},ll(i,j){return KN.latlon(l+i*(r-l),t+j*(u-t)).reverse()}};
}
function span(B,z){
 const {l,t,r,u}=geo(B),n=2**z,x=Math.floor(n*l),y=Math.floor(n*t),w=Math.ceil(n*r)-x,h=Math.ceil(n*u)-y;
 return {x,y,w,h,n,z,count:w*h};
}
function plan(m,B,q,layoutOnly=false){
 must(valid(B)&&[0,1,2].includes(q),'範囲と詳細度を確認してください');
 let [w,h]=dims(B);must(Math.min(w,h)>=.5-1e-7&&Math.max(w,h)<=32+1e-7,'縦横は 0.5 〜 32 km を指定してください');
 must(m&&inside(m.bounds,B[0],B[1])&&inside(m.bounds,B[2],B[3]),'元データの範囲外です。中心を移すか範囲を小さくしてください');
 let z=13+q,s=span(B,z);
 while(Math.max(s.w,s.h)>[7,12,20][q]&&z>12)s=span(B,--z);
 let levels=z>12&&q?[span(B,z-1),s]:[s];
 const count=levels.reduce((a,b)=>a+b.count,0);
 const keys=[];
 for(let i=Math.floor(B[0]*20);i<Math.ceil(B[2]*20);i++)for(let j=Math.floor(B[1]*20);j<Math.ceil(B[3]*20);j++){let key=i+'_'+j;must(layoutOnly||m.entries[key],'元データに欠落があります');keys.push(key)}
 return {B,q,w,h,levels,count,keys,z,interval:[100,50,25][q]};
}
async function baseRead(file){
 must(Object.values(sources).some(v=>file.size===v.length),'広域ファイルの容量が不正です');
 let prefix=await file.slice(0,12).arrayBuffer(),n=new DataView(prefix).getUint32(8,true);
 must(dec.decode(prefix.slice(0,8))==='KBASE01\n'&&n<8e6&&n+44<file.size);
 let digest=await KN.sha(await file.slice(0,-32).arrayBuffer());must(digest===hex(new Uint8Array(await file.slice(-32).arrayBuffer())),'元データが破損しています');
 const pin=sources[digest];
 must(pin&&pin.length===file.size,'広域データが固定4原本と一致しません');
 let m=JSON.parse(dec.decode(await file.slice(12,12+n).arrayBuffer()));
 must(m.version===1&&valid(m.bounds)&&typeof m.title==='string'&&m.title.length<=64&&Array.isArray(m.names)&&m.names.length<=80000&&typeof m.preview==='string'&&m.preview.length<2200000&&/^[a-f0-9]{64}$/.test(m.osmHash));
 must(typeof m.date==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(m.date)&&m.edition==='261228'&&typeof m.region==='string'&&m.region.length<50);
 must(m.osmHash===pin.osmHash&&m.region===pin.region&&m.date===pin.date&&same(m.bounds,pin.bounds));
 let expanded=0;
 let [x,y,r,u]=m.bounds.map(v=>Math.round(v*20));
 must(Object.keys(m.entries).length===(r-x)*(u-y));
 for(let i=x;i<r;i++)for(let j=y;j<u;j++)must(Object.hasOwn(m.entries,i+'_'+j));
 let off=0;
 for(let [key,a] of Object.entries(m.entries)){
  must(/^\d{4}_\d{3}$/.test(key)&&Array.isArray(a)&&a.length===4&&a[0]===off&&Number.isInteger(a[1])&&a[1]>0&&a[1]<12e6&&Number.isInteger(a[2])&&a[2]>=16562&&a[2]<=12e6&&/^[a-f0-9]{64}$/.test(a[3]));off+=a[1];expanded+=a[2];must(expanded<=250e6);
 }
 must(off+n+44===file.size);
 for(let a of m.names)must(Array.isArray(a)&&a.length===4&&typeof a[0]==='string'&&a[0].length<=60&&typeof a[1]==='string'&&inside(m.bounds,a[2]/1e5,a[3]/1e5));
 const jpg=un64(m.preview);must(jpg[0]===255&&jpg[1]===216);
 let k=2,ok=false;
 while(k+8<jpg.length&&jpg[k]===255){
  let size=jpg[k+2]*256+jpg[k+3];if(jpg[k+1]===192){ok=Math.max(jpg[k+5]*256+jpg[k+6],jpg[k+7]*256+jpg[k+8])<=1500;break}
  must(size>=2);k+=size+2
 }
 must(ok);m.img=await createImageBitmap(new Blob([jpg],{type:'image/jpeg'}));
 return {...m,digest,file,start:12+n};
}
async function block(m,key){
 let [i,size,n,sha]=m.entries[key],blob=m.file.slice(m.start+i,m.start+i+size);
 must(await KN.sha(await blob.arrayBuffer())===sha);
 const out=new Uint8Array(n),reader=blob.stream().pipeThrough(new DecompressionStream('gzip')).getReader();let at=0;
 while(true){const {done,value}=await reader.read();if(done)break;if(at+value.length>n){await reader.cancel();throw Error('展開容量が上限を超えました')}out.set(value,at);at+=value.length}
 must(at===n);
 return [new Int16Array(out.buffer,0,8281),dec.decode(out.slice(16562))];
}
const types='lake wood grass urban coast river stream rail main road trail track town place peak parking shelter alpine_hut wilderness_hut toilets viewpoint trailhead'.split(' ');
// Extrema of the published 91x91 source cells. Interpolation is convex.
// Legacy tiles use independent data and are restricted by whole-file pins.
function heightOK(grid,source){
 const v=sources[source];
 const [low,high]=!v?[-3000,4000]:v.region==='kansai'?[11,1193]:v.region==='shikoku'?[-54,887]:v.length===8183238?[52,3752]:[-2759,3752];
 return grid.every(z=>z>=low&&z<=high)
}
async function localData(m,p,progress){
 let vertices=0,records=0,grids=new Map(),features=[],seen=new Set(),used=0;
 for(const [i,key] of p.keys.entries()){
  used+=m.entries[key][2];must(used<100e6,'範囲を小さくしてください');
  const [grid,lines]=await block(m,key);must(heightOK(grid,m.digest),'標高が対象外です');grids.set(key,grid);
  for(let line of lines.split('\n')){
   if(!line||seen.has(line))continue;seen.add(line);
   const rec=JSON.parse(line);must(Array.isArray(rec)&&rec.length===5&&++records<=800000);
   let [id,k,t,f,g]=rec;
   must(id>0&&f>=0&&f<=7);
   must(Number.isSafeInteger(id)&&types.includes(k)&&typeof t==='string'&&t.length<=60&&Number.isInteger(f)&&Array.isArray(g)&&g.length>0);
   let a=Infinity,b=Infinity,c=-Infinity,d=-Infinity;
   for(let path of g){
    must(Array.isArray(path)&&path.every(Number.isSafeInteger)&&path.length>0&&path.length%2===0&&path.length<=20000&&(vertices+=path.length/2)<=5500000);
    for(let r=0;r<path.length;r+=2){
     let x=path[r]/1e5,y=path[r+1]/1e5;must(x>=115&&x<=160&&y>=15&&y<=55);
     a=Math.min(a,x);b=Math.min(b,y);c=Math.max(c,x);d=Math.max(d,y);
    }
   }
   if(c>=p.B[0]&&a<=p.B[2]&&d>=p.B[1]&&b<=p.B[3])features.push({id,k,t,f,g,a,b,c,d});
  }
  await progress(.22*(i+1)/p.keys.length,'道路・地名・標高を抽出')
 }
 function elevation(x,y){
  x=Math.max(p.B[0]+1e-9,Math.min(p.B[2]-1e-9,x))*20;y=Math.max(p.B[1]+1e-9,Math.min(p.B[3]-1e-9,y))*20;
  let i=Math.floor(x),j=Math.floor(y),g=grids.get(i+'_'+j);
  must(g,'標高格子が不足しています');
  let u=(x-i)*90,v=(j+1-y)*90,r=Math.min(89,Math.floor(u)),s=Math.min(89,Math.floor(v)),h=s*91+r;
  u-=r;v-=s;return (g[h]*(1-u)+g[h+1]*u)*(1-v)+(g[h+91]*(1-u)+g[h+92]*u)*v;
 }
 const grid=new Int16Array(256*256),G=geo(p.B);
 for(let y=0;y<256;y++)for(let x=0;x<256;x++)grid[y*256+x]=Math.round(elevation(...G.ll(x/255,y/255)));
 return {grid,features,elevation};
}
const sleep=()=>new Promise(r=>setTimeout(r,0));
const credits='© OpenStreetMap contributors · ODbL 1.0 / Geofabrik  |  Mapzen Skadi · USGS SRTM/GMTED2010 · NOAA ETOPO1';
const prefix='KNMAP43\n';
function binary(head,tiles){
 let a=enc.encode(JSON.stringify(head)),v=new Uint8Array(12);v.set(enc.encode(head.common?.version===2?prefix:'KNMAP42\n'));new DataView(v.buffer).setUint32(8,a.length,true);
 return new Blob([v,a,...tiles],{type:'application/octet-stream'})
}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const record=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
function keys(x,list){
 must(record(x)&&same(Object.keys(x).sort(),list.split(' ').sort()),'必須項目の不足・未対応項目があります')
}
const hex64=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
const safeName=x=>typeof x==='string'&&x===x.trim()&&x.length>0&&x.length<=60&&
 !/[<>\\/\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069\ud800-\udfff]|(?:https?|data|javascript|file):|\.\./iu.test(x);
function originRecord(source,id,mode){
 const pin=sources[source];must(pin,'対応する素材がありません');
 return {id,mode,tool:'1.1',build:'skadi-osm-01',base:pin.fileHash,osm:pin.osmHash,
  layers:'terrain/contours/hydro/land/routes/labels',rights:'ODbL-1.0 + Skadi',method:'local-unsigned'}
}
function strictHeader(raw){
 const s=dec.decode(raw);let level=0,quoted=false;
 must(new Uint8Array(raw)[0]===123);
 for(let i=0;i<s.length;i++){
  const ch=s[i];
  if(quoted&&ch==='\\'){i++;continue}
  if(ch==='"')quoted=!quoted;
  else if(!quoted){
   if(ch==='['||ch==='{')must(++level<=8,'索引が深すぎます');
   if(ch===']'||ch==='}')must(--level>=0)
  }
 }
 // Only the exact JSON representation produced by the writer is supported.
 const h=JSON.parse(s);must(record(h)&&JSON.stringify(h)===s,'索引の重複・数値・書式を確認してください');return h
}
function semantics(h,modern){
 keys(h,'schema kind style title attribution revision tiles dem16 common integrity');
 const c=h.common;
 keys(c,'version bounds crs levels style interval quality generated sourceDate edition source counts license dem'+(modern?' origin':''));
 must(c.version===(modern?2:1)&&h.style==='topo'&&h.kind==='local'&&h.schema===1&&safeName(h.title)&&h.attribution===credits,'名称または形式が対象外です');
 must(hex64(h.integrity)&&hex64(c.source)&&Object.hasOwn(sources,c.source),'素材の識別情報を確認できません');
 const pin=sources[c.source];
 must(h.revision===(modern?'K11-':'K1-')+c.source.slice(0,12)&&c.edition===pin.edition&&c.sourceDate===pin.date);
 must(typeof c.generated==='string'&&/^\d{4}-/.test(c.generated)&&Number.isFinite(Date.parse(c.generated))&&new Date(c.generated).toISOString()===c.generated);
 must(c.crs==='EPSG:3857'&&c.license==='https://www.openstreetmap.org/copyright'&&c.dem==='Mapzen Skadi / 256 × 256 m values, NW first, linear Mercator grid');
 if(modern){
  const o=c.origin;
  must(record(o)&&typeof o.id==='string'&&/^[a-f\d]{8}-[a-f\d]{4}-4[a-f\d]{3}-[89ab][a-f\d]{3}-[a-f\d]{12}$/.test(o.id));
  must(['protected','public'].includes(o.mode)&&same(o,originRecord(c.source,o.id,o.mode)),'生成情報と固定素材の版が一致しません')
 }
 must(valid(c.bounds)&&[0,1,2].includes(c.quality)&&['normal','relief','route','land'].includes(c.style));
 const p=plan(pin,c.bounds,c.quality,true);
 must(same(c.levels,p.levels.map(x=>x.z))&&c.interval===p.interval*(c.style==='route'?2:1)&&h.tiles.length===p.count,'範囲・縮尺・間隔が矛盾しています');
 must(record(c.counts)&&Object.entries(c.counts).every(([k,n])=>types.includes(k)&&Number.isSafeInteger(n)&&n>0));
 const total=Object.values(c.counts).reduce((a,b)=>a+b,0);must(total>0&&total<=800000);
 let idx=0;
 for(let s of p.levels){
  must(s.w<=20&&s.h<=20);
  for(let j=0;j<s.h;j++)for(let i=0;i<s.w;i++){
   const e=h.tiles[idx++];keys(e,'z x y offset length mime sha256');
   must(e.z===s.z&&e.x===s.x+i&&e.y===s.y+j&&e.mime==='image/jpeg'&&hex64(e.sha256),'タイルの位置または種別が不正です')
  }
 }
}
async function checkPack(file,progress=async()=>{}){
 const start=performance.now();
 must(file.size>12&&file.size<128*1024*1024-52,'地図の容量が対象外です');
 const first=await file.slice(0,12).arrayBuffer(),magic=dec.decode(first.slice(0,8)),n=new DataView(first).getUint32(8,true);
 must([prefix,'KNMAP42\n'].includes(magic)&&n>10&&n<2*1024*1024&&12+n<file.size,'対応する地図形式ではありません');
 const modern=magic===prefix,hash=await KN.sha(await file.arrayBuffer());
 const fixed=["981f7ad2accede29cef164ccd63b61ff91d719c30d9a7ec9f6b39196c8d71c33", "b28620d805f99c0750f3202b95c84199d424bb61cff3181f02ad63427612563c", "7df7c51070205f02e07b59c03a2fda1884d45f3cfadfcec8cbb21fcda9b309a6", "d231d23c72318f32ef05a63aefa3ff23c8abee8e61ad972dc50fa16a59ef8a3d", "2dec01bed8c1ceac49fc8a9dfd39f4f6a5b70d493e89935db290b423c3f0dca3", "d0296e0fc0d050cd378c9aa2ae66a9df583e3cbcc83e764d3130140be0533aa8"].includes(hash);
 const raw=await file.slice(12,12+n).arrayBuffer();
 const h=fixed?JSON.parse(dec.decode(raw)):strictHeader(raw);
 must(Array.isArray(h.tiles)&&h.tiles.length>0&&h.tiles.length<=600);
 const s=await KN.parsePack(file),legacy=fixed,t1=performance.now();
 must(s.kind==='local');
 if(!fixed){
  must(h.common,'旧形式は固定6図のみ対応します');
  semantics(h,modern);
  let copy={...h};delete copy.integrity;
  must(await KN.sha(enc.encode(JSON.stringify(copy)))===h.integrity,'地図索引が一致しません')
 }else must(!modern&&s.min===s.max&&s.index.size<=24&&!h.common);
 const [l,t,r,u]=s.bounds,B=fixed?[...KN.latlon(l,u).reverse(),...KN.latlon(r,t).reverse()]:h.common.bounds;
 const dx=fixed?Math.round((r-l)*2**20):256,dy=fixed?Math.round((u-t)*2**20):256;
 must(typeof h.dem16==='string'&&h.dem16.length===4*Math.ceil(dx*dy*2/3));
 const bytes=un64(h.dem16);must(bytes.length===dx*dy*2&&b64(bytes)===h.dem16);
 const grid=new Int16Array(bytes.buffer);
 must(heightOK(grid,h.common?.source),'標高が出典の範囲外です。欠測値は使用できません');
 const t2=performance.now();
 let i=0;
 for(let e of s.index.values()){
  must(performance.now()-start<120000,'検査時間を超えました');
  const blob=await KN.packBlob(s,e);
  if(!fixed){
   const b=new Uint8Array(await blob.arrayBuffer());
   must(b.indexOf(255)===0&&b.at(-2)===255&&b.at(-1)===217);
   let j=2;
   for(;j<b.length-1;j++)if(b[j]===255&&b[j+1]===217)break;
   must(j===b.length-2,'画像の末尾を確認してください')
  }
  await KN.validateBlob(blob,e.sha256);
  if(++i%12===0)await progress(.9+.1*i/s.index.size,'画像・索引を検査')
 }
 return {s,h,B,legacy,grid,dx,dy,hash,file,timing:{structure:t1-start,meaning:t2-t1,images:performance.now()-t2}}
}
async function crypt(file,pass,seal){
 must(file.size>(seal?16:68)&&file.size<128*1024*1024-(seal?52:0)&&pass.trim().length>=12&&pass.length<=256,'12〜256文字の試験用パスワードを指定してください');
 let a=seal?crypto.getRandomValues(new Uint8Array(36)):new Uint8Array(await file.slice(0,36).arrayBuffer());
 if(seal)a.set(enc.encode('KMAPENC1'));must(dec.decode(a.slice(0,8))==='KMAPENC1');
 let api=crypto.subtle,k=await api.importKey('raw',enc.encode(pass),'PBKDF2',false,['deriveKey']);
 let key=await api.deriveKey({name:'PBKDF2',salt:a.slice(8,24),iterations:600000,hash:'SHA-256'},k,{name:'AES-GCM',length:256},false,[seal?'encrypt':'decrypt']);
 let out=await api[seal?'encrypt':'decrypt']({name:'AES-GCM',iv:a.slice(24),additionalData:a,tagLength:128},key,await file.slice(seal?0:36).arrayBuffer());
 return new Blob(seal?[a,out]:[out]);
}
