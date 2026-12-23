'use strict';
const el=id=>document.getElementById(id);
const put=(id,v)=>{el(id).textContent=v};
let track=[],marks=[],s=null,area=null,z=18,version=0;
const tiles=new Map(),seek=el('seek');
function resetView(){
  track=[];marks=[];s=null;seek.hidden=true;z=area?area.max:18;render()
}
function receive(data){
  if(data.v!==1)return false;
  if(!data.from){track=[];marks=[]}
  if(data.from!==track.length)return false;
  track.push(...data.points);marks.push(...data.marks);
  s=data;
  seek.hidden=s.mode!=='history'||track.length<2;
  seek.max=Math.max(0,track.length-1);
  if(!data.from||data.points.length)seek.value=seek.max;
  if(!data.more)render();
  return true
}
async function loadArea(){
  try{
    const r=await fetch('area.kmap',{cache:'no-store'});
    const a=await parsePack(await r.blob());
    if(a.index.size>320)throw Error();
    for(const e of a.index.values()) await validateBlob(await packBlob(a,e),e.sha256);
    area=a;z=a.max;tiles.clear();render()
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
async function draw(points,f,valid){
  const epoch=++version,[g,w,h]=fit('map'),real=s&&s.real;
  const pack=area&&(!s||real)?area:null;
  const scale=2**z*256;
  const center=f?merc(f[0],f[1]):pack?pack.planCenter||pack.demoAnchor||[(pack.bounds[0]+pack.bounds[2])/2,(pack.bounds[1]+pack.bounds[3])/2]:[.5,.5];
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
      if(tiles.size>=32)tiles.delete(tiles.keys().next().value);
      tiles.set(k,t)
    }
    g.drawImage(t,Math.floor(x*256-left),Math.floor(y*256-top),257,257);shown++
  }
  put('source',pack?(shown?pack.attribution+' ・ z'+z:'地図範囲外・相対表示'):real?'地図なし・相対表示':area?'合成専用地図・実地図は非表示':'架空の森・合成地図');
  if(!f)return;
  line(g,points,xy,'white',6);line(g,points,xy,'#107159',3.5);
  dot(g,...xy(points[0]),6,'#164d39');
  if(valid)dot(g,w/2,h/2,f[2]*px,"#177ac62a","#177ac6");
  dot(g,w/2,h/2,4,valid?'#1075bf':'#778682');
  marks.forEach((i,j)=>{if(points[i])dot(g,...xy(points[i]),10,'#b54a24','white',j+1)})
}
function graph(points){
  const [g,w,h]=fit('graph'),vals=points.map(p=>p[3]).filter(Number.isFinite);
  if(!vals.length){g.fillStyle='#788d82';g.fillText('高度データなし',0,h/2);return}
  const lo=Math.min(...vals),hi=Math.max(...vals),t=Math.max(1,points[points.length-1][6]);
  const xy=p=>p[3]===null?null:[12+(w-24)*p[6]/t,h-13-(h-26)*(p[3]-lo)/Math.max(1,hi-lo)];
  line(g,points,xy,'#156d52',2.5);
  marks.forEach((i,j)=>{if(points[i]&&xy(points[i]))dot(g,...xy(points[i]),10,'#b54a24','white',j+1)})
}
function render(){
  const history=!seek.hidden,points=history?track.slice(0,+seek.value+1):track,f=points[points.length-1];
  const valid=s&&(s.valid||history);
  const n=Math.floor((history&&f?f[6]:s?s.ms:0)/1000);
  put('clock',[Math.floor(n/3600),Math.floor(n/60)%60,n%60].map(v=>String(v).padStart(2,'0')).join(':'));
  put('mode',s?((s.real?'実GPS':'合成')+' ・ '+({run:'探索中',paused:'一時停止',review:'復元',history:'振り返り'}[s.mode]||'準備中')):'待機中');
  put('state',s?s.status:'探索を開始してください');
  put('alt',f&&f[3]!==null?Math.round(f[3])+' m':'— m');
  put('accuracy',f?(valid?'':'最終 ')+'±'+Math.ceil(f[2])+' m':'未測位');
  put('time','最終測位　'+(f?new Date(f[4]).toTimeString().slice(0,8):'—'));
  const angle=s?Math.round(s.angle||0)%360:0;
  put('home',f&&!history?'出発地点　'+Math.round(s.home)+' m'+(s.home>=1?' ・ '+['北','北東','東','南東','南','南西','西','北西'][Math.round(angle/45)%8]+' '+angle+'°':'')+(valid?'':'（最終点）'):history?'振り返り ・ 合計値表示':'出発地点　—');
  put('distance',Math.round(s?s.distance:0)+' m');put('count',marks.length+' 件');
  graph(points);draw(points,f,valid).catch(()=>put('source','地図の描画に失敗'))
}
function zoom(d){
  const a=area&&(!s||s.real)?area:null;
  z=Math.min(a?a.max:18,Math.max(a?a.min:14,z+d));render()
}
el('plus').onclick=()=>zoom(1);el('minus').onclick=()=>zoom(-1);
seek.oninput=render;window.onresize=render;resetView();
