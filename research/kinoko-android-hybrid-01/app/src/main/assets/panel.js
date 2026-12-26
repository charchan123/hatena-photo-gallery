'use strict';
const el=id=>document.getElementById(id);
const put=(id,v)=>{el(id).textContent=v};
let center=null,view="follow",lastRender="",drawCount=0,loadId=0;
const fingers=new Map();
let track=[],marks=[],s=null,area=null,z=18,version=0;
const tiles=new Map(),seek=el('seek');
function resetView(){
  track=[];marks=[];s=null;view="follow";center=null;lastRender="";fingers.clear();seek.hidden=true;z=area?area.max:18;render()
}
function receive(data){
  if(data.v!==1)return false;
  if(!data.from){
    track=[];marks=[];lastRender="";
    if(!s||s.real!==data.real){view="follow";center=null;z=data.real&&area?area.max:18}
  }
  if(data.from!==track.length)return false;
  track.push(...data.points);marks.push(...data.marks);
  s=data;
  seek.hidden=s.mode!=='history'||track.length<2;
  seek.max=Math.max(0,track.length-1);
  if(!data.from||data.points.length)seek.value=seek.max;
  if(!data.more){
    if(data.accepted!=null&&track.length!==data.accepted)return false;
    render()
  }
  return data.ackCount?track.length:true
}
async function loadArea(){
  const job=++loadId;
  try{
    const r=await fetch('area.kmap',{cache:'no-store'});
    const a=await parsePack(await r.blob());
    if(a.index.size>320)throw Error();
    for(const e of a.index.values()) await validateBlob(await packBlob(a,e),e.sha256);
    if(job!==loadId)return;
    area=a;if(!s||s.real){z=a.max;view="follow";center=null}
    tiles.clear();lastRender="";render()
  }catch{put('source','地図を確認できません')}
}
function fit(id){
  const c=el(id),w=c.clientWidth,h=c.clientHeight,d=Math.min(2,devicePixelRatio);
  if(c.width!==Math.round(w*d)||c.height!==Math.round(h*d)){c.width=Math.round(w*d);c.height=Math.round(h*d)}
  const g=c.getContext('2d');g.setTransform(d,0,0,d,0,0);g.clearRect(0,0,w,h);
  return [g,w,h]
}
function dot(g,x,y,r,fill,line='#fff',num){
  g.fillStyle=fill;g.strokeStyle=line;g.lineWidth=2;g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fill();g.stroke();
  if(num){g.fillStyle='#fff';g.font='bold 10px sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText(num,x,y)}
}
function line(g,points,xy,color,width){
  let last=null;
  g.strokeStyle=color;g.lineWidth=width;g.lineJoin='round';g.beginPath();
  points.forEach(p=>{
    const a=xy(p);if(!a){last=null;return}
    if(last!==p[5])g.moveTo(...a);else g.lineTo(...a);
    last=p[5]
  });g.stroke()
}
function clusters(points,xy,paint){
  const bins=[];
  marks.forEach((i,j)=>{
    const p=points[i]&&xy(points[i]);if(!p)return;
    let b=bins.find(b=>Math.hypot(p[0]-b.x,p[1]-b.y)<23);
    if(b)b.n++;else bins.push({x:p[0],y:p[1],id:j+1,n:1});
  });
  bins.forEach(b=>paint(b.x,b.y,b.n===1?b.id:'×'+b.n))
}
async function draw(points,f,valid){
  const epoch=++version,[g,w,h]=fit('map'),real=s&&s.real;
  const pack=area&&(!s||real)?area:null;
  drawCount++;
  const focus=f?merc(f[0],f[1]):pack?pack.planCenter||pack.demoAnchor||[(pack.bounds[0]+pack.bounds[2])/2,(pack.bounds[1]+pack.bounds[3])/2]:[.5,.5];
  if(view==="all"&&points.length){
    let x0=1,y0=1,x1=0,y1=0;
    for(const p of points){
      const [x,y]=merc(p[0],p[1]);
      x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);
    }
    center=[(x0+x1)/2,(y0+y1)/2];
    z=Math.max(0,Math.min(pack?pack.max:18,Math.floor(Math.log2(Math.min(
      Math.max(40,w-140)/Math.max(1e-10,x1-x0),Math.max(40,h-184)/Math.max(1e-10,y1-y0))/256))));
  }else if(view==="follow"||!center)center=focus;
  const scale=2**z*256;
  const left=center[0]*scale-w/2,top=center[1]*scale-h/2;
  const xy=p=>{const v=merc(p[0],p[1]);return [v[0]*scale-left,v[1]*scale-top]};
  const px=scale/(WORLD*Math.cos((f?f[0]:0)*Math.PI/180));
  let shown=0;
  g.fillStyle='#e5ede9';g.fillRect(0,0,w,h);
  if(pack||!real)for(let x=Math.floor(left/256);x<=(left+w)/256;x++)for(let y=Math.floor(top/256);y<=(top+h)/256;y++){
    const name=coord(z,x,y);
    if(pack&&!pack.index.has(name))continue;
    const k=(pack?pack.id:'demo')+name;
    let t=tiles.get(k);
    if(!t){
      t=pack?await createImageBitmap(await packBlob(pack,{z,x,y})):sampleCanvas(z,x,y,'topo');
      if(epoch!==version)return;
      if(tiles.size>=32){const key=tiles.keys().next().value;tiles.get(key).close?.();tiles.delete(key)}
      tiles.set(k,t)
    }
    g.drawImage(t,Math.floor(x*256-left),Math.floor(y*256-top),257,257);shown++
  }
  const label=pack?(shown?pack.attribution:'地図範囲外・相対表示'):real?'地図なし・相対表示':area?'合成中のため実地図は非表示':'架空の森・合成地図';
  put('source',label+' ・ z'+z+' ・ '+({follow:f?'追従':'中央',free:'手動',all:'全体'}[view])+' ・ 幅約'+Math.round(w/px)+'m');
  if(!f)return;
  line(g,points,xy,'white',7);line(g,points,xy,'#107159',4);
  dot(g,...xy(points[0]),7,'#164d39','#fff','S');
  for(let i=1;i<points.length;i++)if(points[i][5]!==points[i-1][5])
    dot(g,...xy(points[i]),5,'#a35913');
  clusters(points,xy,(x,y,label)=>{
    g.beginPath();g.moveTo(x,y);g.lineTo(x,y-15);g.lineWidth=2;g.strokeStyle='#ac421e';g.stroke();
    dot(g,x,y-24,11,'#b54a24','white',label)
  });
  if(real&&!valid)return;
  const [x,y]=xy(f),r=f[2]*px;
  if(valid)dot(g,x,y,r,'#177ac62a','#0065bd');
  dot(g,x,y,valid?Math.min(4,Math.max(1,r*.4)):4,valid?'#1075bf':'#778682',valid&&r<5?'#1075bf':'#fff');
  if(valid&&r<5)put('accuracy','±'+Math.ceil(f[2])+' m（拡大推奨）')
}
function graph(points){
  const [g,w,h]=fit('graph'),vals=points.map(p=>p[3]).filter(Number.isFinite);
  if(!vals.length){g.fillStyle='#788d82';g.fillText('高度データなし',0,h/2);return}
  const lo=Math.min(...vals),hi=Math.max(...vals),t=Math.max(1,points[points.length-1][6]);
  const xy=p=>p[3]===null?null:[12+(w-24)*p[6]/t,h-13-(h-26)*(p[3]-lo)/Math.max(1,hi-lo)];
  line(g,points,xy,'#156d52',2.5);
  clusters(points,xy,(x,y,label)=>dot(g,x,y,11,'#b54a24','white',label))
}
function render(){
  const history=!seek.hidden,points=history?track.slice(0,+seek.value+1):track,f=points[points.length-1];
  const valid=s&&(s.valid||history);
  const n=Math.floor((history&&f?f[6]:s?s.ms:0)/1000);
  put('clock',[Math.floor(n/3600),Math.floor(n/60)%60,n%60].map(v=>String(v).padStart(2,'0')).join(':'));
  put('mode',s?((s.real?'実GPS':s.faults?'異常試験':'通常合成')+' ・ '+({run:'探索中',paused:'一時停止',review:'復元',history:'振り返り'}[s.mode]||'準備中')):'待機中');
  put('state',s?s.status:'下のボタンから探索を開始');
  put('fixes',s?'有効 '+track.length+'点 ・ '+(s.segments??f?.[5]??0)+'区間':'');
  put('plan',s?.faults&&s.mode==='run'?s.next:'');
  put('alt',f&&(!s?.real||valid)&&f[3]!==null?Math.round(f[3])+' m':'— m');
  put('accuracy',f?(valid?'':'最終 ')+'±'+Math.ceil(f[2])+' m'+(valid&&f[2]*256*2**z/(WORLD*Math.cos(f[0]*Math.PI/180))<5?'（拡大推奨）':''):'未測位');
  put('time','最終有効　'+(f?new Date(f[4]).toTimeString().slice(0,8):'—'));
  const angle=s?Math.round(s.angle||0)%360:0;
  put('home',f&&!history?'出発地点　'+Math.round(s.home)+' m'+(s.home>=1?' ・ '+['北','北東','東','南東','南','南西','西','北西'][Math.round(angle/45)%8]+' '+angle+'°':'')+(valid?'':'（最終点）'):history?'振り返り ・ 合計値表示':'出発地点　—');
  put('distance',Math.round(s?s.distance:0)+' m');put('count',marks.length+' 件');
  const key=[points.length,marks.length,valid,s?.real,z,view,center,innerWidth,innerHeight,el('map').clientHeight].join('|');
  if(key===lastRender)return;
  lastRender=key;
  graph(points);draw(points,f,valid).catch(()=>put('source','地図の描画に失敗'))
}
function zoom(d){
  const a=area&&(!s||s.real)?area:null;
  if(view==="all")view="free";
  z=Math.min(a?a.max:18,Math.max(a?a.min:1,z+d));render()
}
const canvas=el('map');
let baseline=null,frame=0;
function gesture(){
  const [a,b]=[...fingers.values()];
  if(!a||!center)return null;
  const rect=canvas.getBoundingClientRect();
  return {x:(a.x+(b||a).x)/2-rect.left-rect.width/2,y:(a.y+(b||a).y)/2-rect.top-rect.height/2,
    dist:b?Math.max(1,Math.hypot(a.x-b.x,a.y-b.y)):0,z,center}
}
canvas.onpointerdown=e=>{
  if(fingers.size>=2)return;
  canvas.setPointerCapture(e.pointerId);fingers.set(e.pointerId,e);baseline=gesture()
};
canvas.onpointermove=e=>{
  if(!fingers.has(e.pointerId)||!baseline)return;
  fingers.set(e.pointerId,e);
  const a=baseline,b=gesture(),pack=area&&(!s||s.real)?area:null;
  if(!b)return;
  if(a.dist)z=Math.max(pack?pack.min:1,Math.min(pack?pack.max:18,a.z+Math.round(Math.log2(b.dist/a.dist))));
  view='free';
  center=a.center.map((c,i)=>Math.min(1,Math.max(0,c+((i?a.y:a.x)/2**a.z-(i?b.y:b.x)/2**z)/256)));
  if(!frame)frame=requestAnimationFrame(()=>{frame=0;render()})
};
canvas.onlostpointercapture=canvas.onpointerup=canvas.onpointercancel=e=>{
  if(fingers.delete(e.pointerId))baseline=gesture()
};
el('follow').onclick=()=>{view='follow';z=area&&(!s||s.real)?area.max:18;render()};
el('all').onclick=()=>{if(track.length){view='all';render()}};
el('plus').onclick=()=>zoom(1);el('minus').onclick=()=>zoom(-1);
seek.oninput=render;window.onresize=render;resetView();
