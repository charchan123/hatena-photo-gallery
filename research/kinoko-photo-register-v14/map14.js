'use strict';
const Terrain=(()=>{
 const cache=new Map(), supplied=new Map();
 const decode=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
 const available=k=>supplied.has(k)||!!globalThis.RASTERS?.[k];
 async function unpack(file){
  check(file&&file.size>12&&file.size<=1600000);
  const hash=await KN.sha(await file.arrayBuffer()),key=Object.keys(MAPS).find(i=>MAPS[i].sha===hash);
  check(key); // signed-off public samples only, before decoding any content
  const src=await KN.parsePack(file),m=MAPS[key],base=document.createElement('canvas');
  base.width=m.w*256;base.height=m.h*256;
  const ctx=base.getContext('2d');
  for(let t of src.index.values()){
   const blob=await KN.packBlob(src,t);await KN.validateBlob(blob,t.sha256);
   const im=await createImageBitmap(blob);ctx.drawImage(im,(t.x-m.x)*256,(t.y-m.y)*256);im.close()
  }
  const header=JSON.parse(await file.slice(12,src.base).text()),d=new DataView(decode(header.dem16).buffer);
  const step=2**(m.z-12),w=base.width/step,h=base.height/step;check(d.byteLength===w*h*2);
  const alt=(x,y)=>d.getInt16(2*(Math.max(0,Math.min(w-1,Math.floor(x/step)))+w*Math.max(0,Math.min(h-1,Math.floor(y/step)))),true);
  let relief=document.createElement('canvas');relief.width=base.width;relief.height=base.height;
  let c=relief.getContext('2d'),pixels=c.createImageData(base.width,base.height);
  for(let y=0,i=0;y<base.height;y++)for(let x=0;x<base.width;x++,i+=4){
   let v=alt(x,y),a=alt(x+step,y),b=alt(x,y+step),t=Math.min(1,Math.max(0,(v-1000)/2600));
   let edge=Math.floor(v/100)!==Math.floor(alt(x+1,y)/100)||Math.floor(v/100)!==Math.floor(alt(x,y+1)/100);
   const q=Math.min(38,Math.max(-68,(a+b-2*v)*.93))-(edge?39:0);
   pixels.data[i]=121+t*126+q;pixels.data[i+1]=173+t*58+q;pixels.data[i+2]=145+t*75+q;pixels.data[i+3]=255
  }
  c.putImageData(pixels,0,0);
  return {key,base,relief,alt}
 }
 async function load(k){
  if(!cache.has(k)){
   check(available(k));
   const result=await unpack(supplied.get(k)||new Blob([decode(RASTERS[k])]));check(result.key===k);
   cache.set(k,result)
  }
  return cache.get(k)
 }
 async function importFile(f){
  const result=await unpack(f);
  supplied.set(result.key,f);cache.set(result.key,result);return result.key
 }
 function board(root,key,{choose,markers,inspect}) {
  const m=MAPS[key],W=256*m.w,H=256*m.h;
  const ll=(x,y)=>KN.latlon((m.x+x/256)/2**m.z,(m.y+y/256)/2**m.z);
  const meters=y=>40075016.686*Math.cos(ll(0,y)[0]*Math.PI/180)/2**m.z/256;
  const px=([x,y])=>[x/1024*W,y/1024*H];
  let x=W/2,y=H/2,scale=1,s=1,img,layer='base',drag,hit=[],cursor=null;
  root.innerHTML='<div class="boardTools"><button data-z="in" aria-label="拡大">＋</button><button data-z="out" aria-label="縮小">−</button><button data-z="home">全体表示</button><select aria-label="地図の種類"><option value="base">'+(key==='fuji'?'山岳図':m.jp?'国内詳細図':'地形図')+'</option><option value="relief">陰影・等高線 100m</option></select><small>北 ↑</small></div><div class="surface"><canvas aria-label="試験地図"></canvas></div><div class="readout">地形図を確認中…</div><small>USGS / Mapzen　'+(key==='fuji'||m.jp?'SRTM':'3DEP')+' Z12 約'+Math.round(meters(H/2)*2**(m.z-12))+'m間隔の推定標高 ｜ 通行・登山判断には使えません</small>'+(m.jp?'<small>© OpenStreetMap contributors (ODbL) · www.openstreetmap.org/copyright　等高線 '+(key==='summit'?50:25)+'m（詳細図）</small>':'');
  const canvas=root.querySelector('canvas'),c=canvas.getContext('2d'),readout=root.querySelector('.readout');
  function xy(e){const box=canvas.getBoundingClientRect();return [(e.clientX-box.left-box.width/2)/s+x,(e.clientY-box.top-box.height/2)/s+y]}
  function draw(){
   const a=canvas.clientWidth,b=canvas.clientHeight;if(!a||!b||!img)return;
   const d=Math.min(devicePixelRatio||1,2);
   canvas.width=a*d;canvas.height=b*d;c.scale(d,d);
   s=scale*Math.min(a/W,b/H);hit=[];
   c.save();c.translate(a/2,b/2);c.scale(s,s);c.translate(-x,-y);
   c.drawImage(img[layer],0,0);c.strokeStyle='#466d61';c.lineWidth=1/s;c.strokeRect(0,0,W,H);
   const text=(t,u,v,color='#183d34')=>{c.font='bold '+(13/s)+'px sans-serif';c.strokeStyle='#fff';c.lineWidth=3/s;c.strokeText(t,u,v);c.fillStyle=color;c.fillText(t,u,v)};
   if(key==='fuji'){const [u,v]=KN.merc(35.3606,138.7274);text('▲ 富士山',(u*2**m.z-m.x)*256,(v*2**m.z-m.y)*256)}
   let badges=new Map();
   for(let p of markers()){
    if(p.map!==key||!p.points.length)continue;
    const vertices=p.points.map(px),[u,v]=vertices[0];
    let line=new Path2D(),point=p.kind==='point';
    if(point||p.kind==='circle')line.arc(u,v,point?7/s:p.radius/meters(v),0,Math.PI*2);
    else{vertices.forEach(([a,b],i)=>i?line.lineTo(a,b):line.moveTo(a,b));if(vertices.length>=3)line.closePath()}
    c.fillStyle=point?'#c24121':'#01827238';c.strokeStyle=point?'#fff':'#00604e';c.lineWidth=3/s;c.fill(line);c.stroke(line);
    if(p.draft)for(let [i,j] of vertices){c.beginPath();c.arc(i,j,5/s,0,2*Math.PI);c.fillStyle='#cf4b21';c.fill()}
    hit.push([line,p]);
    if(p.total){
     let k=Math.round(u*s/34)+','+Math.round(v*s/30);
     if(!badges.has(k))badges.set(k,{u,v,n:0,ids:[]});
     let badge=badges.get(k);badge.n+=p.total;badge.ids.push(p.id)
    }
   }
   for(let {u,v,n,ids} of badges.values()){
    let badge=new Path2D();badge.arc(u+8/s,v-10/s,15/s,0,Math.PI*2);
    c.fillStyle='#114839';c.fill(badge);c.strokeStyle='white';c.lineWidth=2/s;c.stroke(badge);c.fillStyle='white';c.font='bold '+12/s+'px sans-serif';c.textAlign='center';c.fillText(n,u+8/s,v-6/s);c.textAlign='left';hit.push([badge,{ids}])
   }
   if(cursor){let [u,v]=cursor;c.strokeStyle='#7b2840';c.lineWidth=2/s;c.strokeRect(u-6/s,v-6/s,12/s,12/s)}
   c.restore();
   let mpp=meters(y)/s,bar=[5000,2000,1000,500,200,100,50,20,10,5,1].find(v=>v<=mpp*106)||1;
   c.fillStyle='#ffffffed';c.fillRect(8,b-34,bar/mpp+22,28);c.fillStyle='#173d32';c.font='bold 12px sans-serif';c.fillText(bar+' m',17,b-17);c.fillRect(17,b-13,bar/mpp,2);
   const [u,v]=cursor||[x,y];readout.textContent=(cursor?'選択':'中心')+'　'+ll(u,v).map(i=>i.toFixed(5)).join(' / ')+'　'+(u<0||v<0||u>=W||v>=H?'収録範囲外':'推定 '+img.alt(u,v)+' m')+'　×'+scale.toFixed(1);
  }
  function change(v){scale=Math.max(.65,Math.min(10,scale*v));draw()}
  root.querySelectorAll('button').forEach(b=>b.onclick=()=>{if(b.dataset.z==='home'){x=W/2;y=H/2;scale=1;cursor=null;draw()}else change(b.dataset.z==='in'?1.4:1/1.4)});
  root.querySelector('select').onchange=e=>{layer=e.target.value;draw()};
  canvas.onwheel=e=>{e.preventDefault();change(e.deltaY>0?.82:1.22)};
  canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,x,y]};
  canvas.onpointermove=e=>{if(!drag)return;x=Math.max(-W,Math.min(2*W,drag[2]-(e.clientX-drag[0])/s));y=Math.max(-H,Math.min(2*H,drag[3]-(e.clientY-drag[1])/s));cursor=null;draw()};
  canvas.onpointercancel=()=>drag=null;
  canvas.onpointerup=e=>{
   if(!drag)return;const [a,b]=drag;drag=null;if(!img||Math.hypot(a-e.clientX,b-e.clientY)>4)return;
   const [u,v]=xy(e);cursor=[u,v];draw();
   if(u<0||v<0||u>=W||v>=H)return;
   if(inspect){let matches=hit.filter(([l])=>c.isPointInPath(l,u*(canvas.width/canvas.clientWidth),v*(canvas.height/canvas.clientHeight))).flatMap(([,p])=>p.ids||[p.id]);inspect([...new Set(matches)])}
   else choose?.([Math.round(u*1024/W),Math.round(v*1024/H)])
  };
  const ro=new ResizeObserver(()=>{if(!root.isConnected)ro.disconnect();else draw()});ro.observe(root);
  load(key).then(data=>{img=data;draw();canvas.dataset.ready=key}).catch(()=>{readout.textContent='地図がないか破損しています。地図管理から同じ版を読み込んでください。写真は保持しています。'});
  return draw
 }
 async function verify(k){
  const data=supplied.get(k)||new Blob([decode(RASTERS[k])]);
  check((await unpack(data)).key===k);return data
 }
 return {load,verify,importFile,board,available,unpack}
})();
