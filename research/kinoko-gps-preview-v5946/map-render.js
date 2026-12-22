'use strict';
// Generated fictitious map and visible-tile rendering. No fetch / real position storage.
(() => {
 const S=MapStore,WORLD=S.WORLD;
 const local=(z,x,y,px,py)=>[((x+px/256)/2**z-.5)*WORLD,((y+py/256)/2**z-.5)*WORLD];
 function height(x,y){return 786+x*.104-y*.122+12*Math.sin((x+1.2*y)/135)+9*Math.cos((y-.6*x)/82)}
 function sampleCanvas(z,x,y,style){
  const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d'),pale=style==='pale';
  const [west,north]=local(z,x,y,0,0),metres=WORLD/2**z/256;
  const pt=(a,b)=>[west+a*metres,north+b*metres];
  g.fillStyle=pale?'#f4f3e8':'#e6edde';g.fillRect(0,0,256,256);
  // Continuous synthetic elevation field and contours; no geographic data.
  for(let i=0;i<256;i+=16)for(let j=0;j<256;j+=16){
   const [a,b]=pt(i+8,j+8),h=height(a,b);
   const shade=Math.round(10*Math.sin(a/260+b/220)+8*Math.cos(b/400));
   g.fillStyle=pale?`rgba(123,151,111,${.04+Math.max(0,shade)/95})`:`rgba(94,146,90,${.07+Math.max(0,shade)/62})`;
   g.fillRect(i,j,16,16)
  }
  const interval=z<=13?100:z<=15?50:z===16?20:10,step=8;
  for(let i=0;i<256;i+=step)for(let j=0;j<256;j+=step){
   const p=[[i,j],[i+step,j],[i+step,j+step],[i,j+step]],h=p.map(v=>height(...pt(...v)));
   for(let l=Math.ceil(Math.min(...h)/interval)*interval;l<=Math.max(...h);l+=interval){
    const edge=[];for(let k=0;k<4;k++){const q=(k+1)%4;if((h[k]<l)!==(h[q]<l)){const f=(l-h[k])/(h[q]-h[k]);edge.push([p[k][0]+f*(p[q][0]-p[k][0]),p[k][1]+f*(p[q][1]-p[k][1])])}}
    if(edge.length>=2){g.beginPath();g.moveTo(...edge[0]);g.lineTo(...edge[1]);if(edge.length===4){g.moveTo(...edge[2]);g.lineTo(...edge[3])}g.lineWidth=l%(interval*5)===0?1.45:.7;g.strokeStyle=l%(interval*5)===0?'#a07847bc':'#ad916b93';g.stroke()}
   }
  }
  const stroke=(fn,colour,width,dash=[])=>{
   g.beginPath();for(let i=-4;i<=260;i+=3){const a=west+i*metres,b=(fn(a)-north)/metres;i===-4?g.moveTo(i,b):g.lineTo(i,b)}
   g.lineWidth=width;g.strokeStyle=colour;g.setLineDash(dash);g.stroke();g.setLineDash([])
  };
  const stream=a=>154-a*.59+19*Math.sin(a/41)+7*Math.cos(a/13);
  const trail=a=>-a*.91+24*Math.sin(a/59)-12*Math.sin(a/105);
  const fork=a=>-365+.44*a+26*Math.sin(a/75);
  stroke(stream,'#8cbbc6',z>=16?3:1.5);stroke(trail,'#b2a991',z>=16?5:2.8);stroke(trail,'#fff9e2',z>=16?3.5:1.8);stroke(fork,'#9c896c',1.4,[4,3]);
  if(z>=15){
   const names=[[-83,-82,'こならの森'],[300,-80,'沢の小径'],[35,-282,'苔の丘'],[348,-351,'白樺峠'],[-186,164,'あおば沢'],[195,58,'みずき沢'],[-280,-266,'ひぐらし林']];
   g.font='bold 11px sans-serif';g.textAlign='center';g.textBaseline='middle';g.strokeStyle='#fffdf0';g.lineWidth=3;g.fillStyle='#426447';
   for(const [a,b,name] of names){const px=(a-west)/metres,py=(b-north)/metres;if(px>-40&&px<296&&py>-15&&py<271){g.strokeText(name,px,py);g.fillText(name,px,py)}}
  }
  return c
 }
 async function sampleBlob(source,item){
  const c=sampleCanvas(item.z,item.x,item.y,source.style);
  return new Promise((resolve,reject)=>c.toBlob(b=>b?resolve(b):reject(Error('ENCODE')),'image/png'))
 }
 async function sourceBlob(source,item){return source.kind==='sample'?sampleBlob(source,item):S.packBlob(source,item)}
 let selected=null,index=new Map(),generation=0,cache=new Map(),pending=new Map(),failed=new Set(),visible=[],redraw=0;
 const MAX_BITMAPS=24,MAX_PENDING=3; // 24×256×256×4 ≈ 6 MiB decoded, plus at most 3 in flight.
 function release(){
  generation++;for(const rec of cache.values())rec.bitmap.close();cache.clear();pending.clear();failed.clear();visible=[];cancelAnimationFrame(redraw);redraw=0
 }
 function install(region){
  release();selected=region?.active?region:null;index=new Map((selected?.active.items||[]).map(i=>[S.coord(i.z,i.x,i.y),i]));
  if(typeof W!=='undefined'&&W&&cam){paintLand();draw()}
 }
 function matchesMode(real){
  if(!selected)return false;
  return real?selected.active.source.kind==='local':selected.active.source.kind==='sample'||selected.active.source.kind==='pack-synthetic'
 }
 function demoOrigin(){
  const a=selected?.active.source.demoAnchor;
  return a?{u:a[0],v:a[1],size:WORLD*Math.cos(S.latlon(...a)[0]*Math.PI/180)}:{u:.5,v:.5,size:WORLD}
 }
 function normalPoint(real,p){
  if(!p)return null;
  const o=demoOrigin();
  return real?S.merc(p.lat,p.lon):[o.u+p.x/o.size,o.v+p.y/o.size]
 }
 function within(version,p){return !!p&&p[0]>=version.bounds[0]&&p[0]<=version.bounds[2]&&p[1]>=version.bounds[1]&&p[1]<=version.bounds[3]}
 function visibleFor(o,min,max,version){
  const wanted=Math.round(Math.log2(o.size*cam.z/256)),zoom=Math.max(min,Math.min(max,wanted)),n=2**zoom,side=o.size*cam.z/n;
  if(!Number.isFinite(side)||side<0.1||side>8192)return {tiles:[],zoom,wanted,reason:'zoom'};
  const left=(o.u+cam.x/o.size)*n-W/2/side,top=(o.v+cam.y/o.size)*n-H/2/side;
  const [w,e,nn,ss]=viewBounds();
  const xmin=Math.floor((o.u+w/o.size)*n),xmax=Math.ceil((o.u+e/o.size)*n),ymin=Math.floor((o.v+nn/o.size)*n),ymax=Math.ceil((o.v+ss/o.size)*n);
  if(!version.items?.length)return {tiles:[],zoom,wanted,reason:'zoom'};
  const tiles=[];
  for(let x=Math.max(xmin,Math.floor(version.bounds[0]*n));x<Math.min(xmax,Math.ceil(version.bounds[2]*n));x++)for(let y=Math.max(ymin,Math.floor(version.bounds[1]*n));y<Math.min(ymax,Math.ceil(version.bounds[3]*n));y++){
   if(y<0||y>=n)continue;
   const xx=(x%n+n)%n,t=(x-left)*side,l=(y-top)*side;
   const [rx,ry]=rotateXY(t+side/2-W/2,l+side/2-H/2),half=side/2*(Math.abs(Math.cos(angle*rad))+Math.abs(Math.sin(angle*rad)));
   if(Math.abs(rx)>W/2+half||Math.abs(ry)>H/2+half)continue;
   const item=index.get(S.coord(zoom,xx,y));
   const clip=[Math.max(0,(version.bounds[0]*n-x)*side),Math.max(0,(version.bounds[1]*n-y)*side),Math.min(side,(version.bounds[2]*n-x)*side),Math.min(side,(version.bounds[3]*n-y)*side)];
   if(item&&clip[2]>clip[0]&&clip[3]>clip[1])tiles.push({item,x:t,y:l,side,clip,d:rx*rx+ry*ry})
  }
  tiles.sort((a,b)=>a.d-b.d);
  return {tiles:tiles.slice(0,MAX_BITMAPS),zoom,wanted,reason:tiles.length>MAX_BITMAPS?'limit':''}
 }
 function schedule(){if(!redraw)redraw=requestAnimationFrame(()=>{redraw=0;if(W&&cam&&(live||matchesMode(false)))paint()})}
 async function load(t,g){
  pending.set(t.item.key,g);
  let bitmap=null;
  try{
   const rec=await S.tile(t.item.key);
   if(!await S.validRecord(rec,t.item))throw Error('missing');
   bitmap=await createImageBitmap(rec.blob);
   if(bitmap.width!==256||bitmap.height!==256)throw Error('dimensions');
   if(g!==generation||!visible.some(v=>v.item.key===t.item.key)){bitmap.close();bitmap=null;return}
   cache.set(t.item.key,{bitmap});bitmap=null;
  }catch{if(g===generation)failed.add(t.item.key)}
  finally{
   bitmap?.close();
   if(g===generation){pending.delete(t.item.key);prune();schedule();pump()}
  }
 }
 function prune(){
  const keys=new Set(visible.map(t=>t.item.key));
  for(const [k,v] of cache)if(!keys.has(k)){v.bitmap.close();cache.delete(k)}
  for(const k of failed)if(!keys.has(k))failed.delete(k)
 }
 function pump(){
  for(const t of visible){
   if(pending.size>=MAX_PENDING||cache.size>=MAX_BITMAPS)return;
   const k=t.item.key;if(!cache.has(k)&&!pending.has(k)&&!failed.has(k))load(t,generation)
  }
 }
 function browseOrigin(){
  if(!matchesMode(true))return null;
  const [u,v]=selected.active.center;
  return {u,v,size:WORLD*Math.cos(S.latlon(u,v)[0]*rad)}
 }
 function overview(){
  const a=browseOrigin(),o=origin||a,box=mapWindow();
  const width=Math.max(40,W-36),height=Math.max(40,box.lower-box.upper);
  const extent=2*selected.active.radius*o.size/a.size*(Math.abs(Math.sin(angle*rad))+Math.abs(Math.cos(angle*rad)));
  const z=Math.min(width,height)/extent*.96;
  const [dx,dy]=inverseXY(0,(H-box.upper-box.lower)/2/z);
  return {x:(a.u-o.u)*o.size+dx,y:(a.v-o.v)*o.size+dy,z}
 }
 function paint(){
  drawGrid();const status=$('mapStatus'),credit=$('credit');status.hidden=false;credit.hidden=true;status.toggleAttribute('data-alert',live);
  if(!matchesMode(live)){
   visible=[];prune();status.textContent=selected?'選択地図は別モード・相対表示':'地図なし・相対表示';return
  }
  const v=selected.active,p=normalPoint(live,fix),o=live?(origin||browseOrigin()):demoOrigin();
  if(!o){visible=[];prune();status.textContent='保存地図選択済み・測位待ち';return}
  const result=visibleFor(o,v.min,v.max,v);visible=result.tiles;prune();
  let count=0;bg.save();bg.translate(W/2,H/2);bg.rotate(-angle*rad);bg.translate(-W/2,-H/2);
  for(const t of visible){
   const image=cache.get(t.item.key)?.bitmap;
   if(!image)continue;
   const [l,top,r,b]=t.clip;bg.save();bg.beginPath();bg.rect(t.x+l,t.y+top,r-l,b-top);bg.clip();
   bg.drawImage(image,t.x,t.y,t.side+.4,t.side+.4);bg.restore();count++
  }
  bg.restore();pump();
  const inside=within(v,p),problem=v.status==='damaged'||visible.some(t=>failed.has(t.item.key));
  status.textContent=!inside?'保存範囲外・相対表示':problem?'地図欠損・相対表示併用':!visible.length?'保存縮尺外・相対表示':count<visible.length?'保存地図 読込中':result.reason==='limit'?'表示上限・一部相対表示':'オフライン地図 · z'+result.zoom+(result.wanted!==result.zoom?'（拡縮）':'');
  if(!inside&&count)status.textContent='現在地は保存範囲外・地図閲覧中';
  if(live&&!p)status.textContent=problem?'地図欠損・未測位':!visible.length?'地図の表示範囲外・未測位':count?'保存地図 · 未測位 · z'+result.zoom:'保存地図 読込中・未測位';
  if(restoredRecord)status.textContent=(window.KinokoMaps?.reviewNotice()||'履歴地図')+'｜'+status.textContent;
  status.toggleAttribute('data-alert',!inside||problem||!visible.length);
  if(count){credit.hidden=false;credit.textContent=v.source.kind==='sample'||v.source.kind==='pack-synthetic'?'架空地図・実地図ではない':'出典：'+v.source.attribution;credit.removeAttribute('href');credit.title=v.source.attribution;if(v.source.demoAnchor){const interval=result.zoom<=14?100:result.zoom<=16?50:20;if(W<500&&v.source.attribution==='NASA/NGA SRTM・USGS EROS / GeoVista資料（加工）')credit.textContent=W<350?'SRTM · USGS':'SRTM · USGS/NASA/NGA';else credit.textContent+=' · 等高線 '+interval+'m';}credit.style.cursor='default'}
 }
 window.MapRender=Object.freeze({browseOrigin,overview,sampleCanvas,sampleBlob,sourceBlob,install,paint,matchesMode,selected:()=>selected,release,normalPoint,demoOrigin,stats:()=>({visible:visible.length,decoded:cache.size,pending:pending.size,failed:failed.size})});
})();
