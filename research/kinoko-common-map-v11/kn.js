// #230 f64eaf9 / map-store.js: pure KNMAP42 reader, no storage or fetch
const KN=(()=>{
 const MiB=1024*1024;
 const LIMIT={regions:32,tiles:320,regionBytes:24*MiB,totalBytes:256*MiB,reserve:16*MiB,sourceBytes:128*MiB,sourceTiles:4096,tileBytes:256*1024,minZoom:12,maxZoom:18};
 const R=6371008.8, WORLD=2*Math.PI*R;
 const fail=code=>{throw Object.assign(new Error(code),{code})};
 const sha=async data=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),v=>v.toString(16).padStart(2,'0')).join('');
 const key=(source,z,x,y)=>source.id+'/'+z+'/'+x+'/'+y;
 const coord=(z,x,y)=>z+'/'+x+'/'+y;
 const merc=(lat,lon)=>[(lon+180)/360,(1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2];
 const latlon=(u,v)=>[Math.atan(Math.sinh(Math.PI*(1-2*v)))*180/Math.PI,u*360-180];
 const uid=()=>Array.from(crypto.getRandomValues(new Uint8Array(12)),v=>v.toString(16).padStart(2,'0')).join('');
 const clean=(s,max=80)=>typeof s==='string'?s.trim().slice(0,max):'';
 const num=(x,a,b)=>typeof x==='number'&&Number.isFinite(x)&&x>=a&&x<=b;
 const int=(x,a,b)=>Number.isInteger(x)&&x>=a&&x<=b;
 async function parsePack(file){
  if(!file||file.size<16||file.size>LIMIT.sourceBytes)fail('FILE_SIZE');
  const first=await file.slice(0,12).arrayBuffer();if(!['KNMAP42\n','KNMAP43\n'].includes(new TextDecoder().decode(first.slice(0,8))))fail('FILE_FORMAT');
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
return {parsePack,packBlob,validateBlob,sha,latlon,merc,coord}})();
