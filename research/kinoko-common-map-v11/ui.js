'use strict';
let closedSession=false,started=false,privateOnly=true,deadline=0;
const $=id=>document.getElementById(id),val=id=>$(id).value,num=id=>Number(val(id)),set=(id,t)=>$(id).textContent=t;
const size=n=>(n/1e6).toFixed(2)+' MB',map=$('map'),ctx=map.getContext('2d');
let M,B,P,active,cache,creating=true,lock=false,cancelled=false,drawing=false,origin,move,focus,scale=1,vx=0,vy=0,box,epoch=0;
const library=[],example={
 '静岡県':[['富士山・県境',138.7274,35.36],['朝霧高原',138.588,35.38],['静岡市',138.383,34.975],['浜松市',137.726,34.71],['掛川市',138.014,34.77],['三島市',138.918,35.12],['下田市',138.944,34.68],['清水海岸',138.51,35.003]],
 '山梨県':[['本栖湖',138.584,35.46],['河口湖',138.755,35.52],['甲府市',138.569,35.663],['北岳',138.238,35.674],['富士吉田市',138.807,35.488],['山中湖',138.875,35.416]],
 '京都府':[['京都市北部',135.76,35.07]],'香川県':[['高松市',134.06,34.32]]
};
function status(t='',err=false){if(closedSession)return;set('status',t);$('status').className=err?'error':''}
function guard(fn){return async(...args)=>{if(lock||closedSession)return;try{await fn(...args)}catch(e){status(e.message||'この操作は完了しませんでした',true)}}}
function button(id,fn){$(id).onclick=guard(fn)}
function opts(id,items){$(id).replaceChildren(...items.map(s=>new Option(s,s)))}
const currentExamples=()=>example[val('pref')]?.filter(([,x,y])=>inside(M.bounds,x,y))||[];
function refit(){scale=1;vx=vy=0;focus=null;paint()}
function reshape(){
 const r=map.getBoundingClientRect();map.width=Math.round(r.width);map.height=Math.round(r.height);paint()
}
new ResizeObserver(reshape).observe($('stage'));
function center(x,y,label){
 $('lon').value=x.toFixed(6);$('lat').value=y.toFixed(6);
 if(label)$('name').value=label;
 choose();
}
function choose(){
 let w=num('width');$('custom').hidden=w!==0;
 B=square(num('lon'),num('lat'),w||num('wide'),w||num('high'));
 update();
}
function update(){
 P=null;$('build').disabled=true;$('plan').className='';
 try{
  let p=plan(M,B,$('quality').selectedIndex),r=p.levels.at(-1);
  let bytes=180000+p.count*[18000,27000,34000][p.q],secs=1+.09*p.count+.15*p.keys.length;
  set('plan',p.w.toFixed(1)+' × '+p.h.toFixed(1)+' km　'+(p.w*p.h).toFixed(1)+' km²　Z'+p.levels.map(a=>a.z).join('・')+'　'+r.w*256+'×'+r.h*256+'px\n等高線 '+p.interval*(val('style')==='route'?2:1)+'m・道路・水系・地名など\n推定 '+size(bytes)+' ／ 約'+Math.ceil(secs)+'秒　端末内で生成可');
  P=p;$('build').disabled=false
 }catch(e){set('plan',e.message);$('plan').className='error'}
 paint()
}
function selectCity(){
 let item=currentExamples()[$('city').selectedIndex];
 if(item){center(item[1],item[2],item[0]);focus=null;vx=vy=0;scale=1;paint()}
}
function pref(){opts('city',currentExamples().map(e=>e[0]));selectCity()}
async function setBase(file){
 let m=await baseRead(file);live();
 M?.img.close();M=m;
 set('baseName',M.title);set('date','固定原本と一致 ／ '+M.date+' 作成　'+M.names.length.toLocaleString()+' 地名等 ／ '+size(file.size)+'　県境付近は地方別データの欠落に注意');
 $('matches').replaceChildren();$('search').value='';
 opts('pref',Object.keys(example).filter(k=>example[k].some(([,x,y])=>inside(m.bounds,x,y))));
 $('width').value='8';pref();
 if(!currentExamples().length){let [a,b,c,d]=M.bounds;center((a+c)/2,(b+d)/2,M.title)}
 refit();
}
function normalize(t){return t.normalize('NFKC').toLowerCase().replace(/[ァ-ヶ]/g,c=>String.fromCharCode(c.charCodeAt(0)-96)).trim()}
$('search').oninput=()=>{
 let word=normalize(val('search')),ul=$('matches');ul.replaceChildren();if(!word||!M)return;
 const items=M.names.filter(n=>normalize(n[0]).includes(word));ul.textContent=items.length+'件　先頭12件まで';
 for(let [t,k,x,y] of items.slice(0,12)){
  let el=document.createElement('button');el.textContent=(k==='peak'?'▲ ':'')+t+'　'+(y/1e5).toFixed(3)+'°';
  el.onclick=()=>{center(x/1e5,y/1e5,t);ul.replaceChildren();$('search').value='';refit()};ul.append(el)
 }
};
for(let id of ['lon','lat','width','wide','high','quality','style'])$(id).oninput=choose;
$('city').onchange=selectCity;$('pref').onchange=pref;
button('guide',()=>$('help').showModal());
button('replace',()=>$('source').click());
function busy(on){if(closedSession)return;origin=null;
 lock=on;for(let id of ['editor','manager','create','view','mode','plus','minus','reset','follow'])$(id).disabled=on;
 if(!on){$('progress').hidden=$('cancel').hidden=true}
}
$('source').onchange=async()=>{
 const f=$('source').files[0];$('source').value='';if(!f||lock)return;
 busy(true);status('広域データを照合中…');
 try{await setBase(f);status('整合性を確認しました')}catch{status('広域ファイルを読み込めません。元の地図を維持します。',true)}finally{busy(false)}
};
function project(x,y){
 let [i,j]=creating?[(x-M.bounds[0])/(M.bounds[2]-M.bounds[0]),(M.bounds[3]-y)/(M.bounds[3]-M.bounds[1])]:geo(active.B).xy(x,y);
 return [box.x+box.w*i,box.y+box.h*j]
}
function position(x,y){
 let i=(x-box.x)/box.w,j=(y-box.y)/box.h;
 return creating?[M.bounds[0]+i*(M.bounds[2]-M.bounds[0]),M.bounds[3]-j*(M.bounds[3]-M.bounds[1])]:geo(active.B).ll(i,j)
}
function label(t,x,y,color='#234036',font=13){
 ctx.font='bold '+font+'px "Yu Gothic",sans-serif';ctx.lineWidth=4;ctx.strokeStyle='#fffffaf0';ctx.strokeText(t,x,y);ctx.fillStyle=color;ctx.fillText(t,x,y)
}
function dot(x,y,col='#c05327',r=5){ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=col;ctx.fill();ctx.strokeStyle='white';ctx.lineWidth=2;ctx.stroke()}
function outline(b){
 let [x,y]=project(b[0],b[3]),[a,d]=project(b[2],b[1]);
 ctx.fillStyle='#0d604a26';ctx.fillRect(x,y,a-x,d-y);
 for(let [color,width] of [['white',5],[P?'#075e50':'#ba4726',2.6]]){ctx.strokeStyle=color;ctx.lineWidth=width;ctx.strokeRect(x,y,a-x,d-y)}
 dot((a+x)/2,(d+y)/2);
}
function demo(){
 let mode=$('mode').selectedIndex;if(!mode)return;
 const xy=(i,j)=>[box.x+i*box.w,box.y+j*box.h],pt=(i,j)=>ctx.lineTo(...xy(i,j));
 ctx.lineWidth=3;ctx.strokeStyle='#97367d';ctx.fillStyle='#b33d792d';
 if(mode===2){
  ctx.beginPath();for(let i=0;i<=60;i++)pt(.24+i*.008,.7-i*.006+.06*Math.sin(i/7));
  for(let [w,col] of [[7,'white'],[4,'#5441a0']]){ctx.lineWidth=w;ctx.strokeStyle=col;ctx.stroke()}
  dot(...xy(.72,.34+.06*Math.sin(60/7)),'#2a65d0',8);label('現在地の例',...xy(.73,.31));dot(...xy(.408,.574),'#c55927');label('発見',...xy(.42,.56))
 }else{
  ctx.beginPath();pt(.27,.31);pt(.53,.34);pt(.45,.61);pt(.31,.59);ctx.closePath();ctx.fill();ctx.stroke();
  ctx.beginPath();ctx.arc(...xy(.6,.51),Math.min(box.w,box.h)*.11,0,Math.PI*2);ctx.fill();ctx.stroke();
  dot(...xy(.42,.45));label(mode===1?'写真 A':'観察 1',...xy(.43,.44));label(mode===1?'探索範囲':'発生候補',...xy(.53,.5));
  if(mode===1){
   let [x,y]=xy(.42,.45);ctx.fillStyle='#fff';ctx.fillRect(x-26,y+9,52,43);ctx.fillStyle='#bbd2b1';ctx.fillRect(x-23,y+12,46,37);ctx.fillStyle='#fff5d7';ctx.fillRect(x-4,y+27,8,18);ctx.fillStyle='#a54b27';ctx.beginPath();ctx.arc(x,y+31,14,Math.PI,2*Math.PI);ctx.fill()
  }
 }
}
function paint(){if(closedSession)return;
 const w=map.width,h=map.height;ctx.fillStyle='#e7eee8';ctx.fillRect(0,0,w,h);
 if(!w||!h||(!creating&&!active)||(creating&&!M)){set('note',creating?'体験版を読み込み中':'地図ファイルを開いてください');set('where','');return}
 const b=creating?M.bounds:active.B,[dx,dy]=dims(b),k=Math.min((w-16)/dx,(h-16)/dy)*scale;
 box={x:(w-k*dx)/2+vx,y:(h-k*dy)/2+vy,w:k*dx,h:k*dy};
 let {x,y}=box;
 ctx.save();ctx.beginPath();ctx.rect(x,y,box.w,box.h);ctx.clip();
 if(creating){
  ctx.drawImage(M.img,x,y,box.w,box.h);
  let used=[];
  for(let [t,k,a,d] of M.names){
   if(k==='place'&&scale<2.5)break;
   let [u,v]=project(a/1e5,d/1e5);
   if(u<5||v<25||u>w-55||v>h-8||used.some(([m,n])=>Math.abs(m-u)<93&&Math.abs(n-v)<35))continue;
   used.push([u,v]);label((k==='peak'?'▲ ':'')+t,u,v,k==='peak'?'#6c5131':'#173d37',k==='town'?16:12)
  }
  if(valid(B))outline(B)
 }else if(cache){
  let {s,out}=cache,{l,t,r,u}=geo(b);
  ctx.drawImage(out,(l*s.n-s.x)*256,(t*s.n-s.y)*256,(r-l)*s.n*256,(u-t)*s.n*256,x,y,box.w,box.h);demo();
 }
 if(focus&&!creating)dot(...project(...focus),'#117366');
 ctx.restore();
 let len=[.05,.1,.2,.5,1,2,5,10,20,50].filter(n=>n*k<125).pop()||.01;
 ctx.fillStyle='#17352f';ctx.fillRect(w-18-len*k,h-17,len*k,3);label(len<1?Math.round(len*1000)+' m':len+' km',w-18-len*k,h-23);
 const mode=$('mode').selectedIndex;
 set('note',creating?(drawing?'対角の2点をドラッグで指定':'概略図　クリックで中心を移動'):(mode?'合成表示・実際の位置ではありません':'地図を押して標高を確認'));
 set('where',creating?(valid(B)?'中心 '+num('lat').toFixed(4)+'° N　'+num('lon').toFixed(4)+'° E':'範囲未指定'):(focus?readPoint(focus):'北が上　Z'+(cache?.s.z||'—')+'　'+scale.toFixed(1)+'倍'));
}
function readPoint([x,y]){
 let [i,j]=geo(active.B).xy(x,y),cell=(v,n)=>Math.max(0,Math.min(n-1,active.legacy?Math.floor(v*n):Math.round(v*(n-1))));
 let z=active.grid[cell(j,active.dy)*active.dx+cell(i,active.dx)];
 return y.toFixed(5)+'°　'+x.toFixed(5)+'°　'+(z==null||z<0?'標高対象外':'推定 '+z+' m')
}
function drawMode(on){drawing=on;$('rect').classList.toggle('on',on);paint()}
button('rect',()=>drawMode(!drawing));
map.onpointerdown=e=>{
 if(lock||!box||!creating&&!active)return;
 origin=[e.offsetX,e.offsetY,vx,vy];map.setPointerCapture(e.pointerId);move=false
};
map.onpointermove=e=>{
 if(!origin||lock||closedSession)return;let [x,y,i,j]=origin,dx=e.offsetX-x,dy=e.offsetY-y;
 if(Math.hypot(dx,dy)>3)move=true;
 if(!move)return;
 if(!drawing){vx=i+dx;vy=j+dy;paint()}
 else{paint();ctx.strokeStyle='#bb4e20';ctx.lineWidth=2;ctx.strokeRect(x,y,dx,dy)}
};
map.onpointercancel=()=>{origin=null;paint()};
map.onpointerup=e=>{
 if(!origin||lock||closedSession)return;
 let a=position(...origin),b=position(e.offsetX,e.offsetY);origin=null;
 if(drawing&&move&&creating){
  let x=(a[0]+b[0])/2,y=(a[1]+b[1])/2,[i,j]=dims([Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.max(a[0],b[0]),Math.max(a[1],b[1])]);
  $('width').value='0';$('wide').value=i.toFixed(3);$('high').value=j.toFixed(3);drawing=false;$('rect').classList.remove('on');center(x,y)
 }else if(!move&&inside(creating?M.bounds:active.B,...b)){if(creating)center(...b);else{focus=b;paint()}}
};
let pendingZoom=false;
async function refresh(){
 const id=epoch;
 if(active&&!creating){
  let z=scale>=1.45?active.s.max:active.s.min;
  if(cache?.s.z!==z){
   if(pendingZoom===id)return;
   pendingZoom=id;
   try{
    const next=await mosaic(active,z);
    if(id!==epoch||closedSession){next.out.width=0;return}
    if(cache)cache.out.width=0;cache=next
   }catch{status('表示を更新できません。全体表示に戻してください。',true);return}
   finally{if(pendingZoom===id)pendingZoom=false}
  }
 }paint()
}
function zoom(f,x=map.width/2,y=map.height/2){
 let v=Math.min(20,Math.max(1,scale*f)),r=v/scale;
 vx=v===1?0:vx*r+(x-map.width/2)*(1-r);vy=v===1?0:vy*r+(y-map.height/2)*(1-r);scale=v;paint();return refresh()
}
map.onwheel=e=>{e.preventDefault();if(!lock&&box&&(creating||active))zoom(e.deltaY>0?.8:1.25,e.offsetX,e.offsetY)};
button('plus',()=>zoom(1.6));button('minus',()=>zoom(1/1.6));button('reset',()=>{refit();return refresh()});
$('mode').onchange=()=>{$('follow').hidden=$('mode').selectedIndex!==2;paint()};
button('follow',()=>{refit();zoom(2.5);vx=-box.w*.22;vy=box.h*(.16-.06*Math.sin(60/7));paint()});
