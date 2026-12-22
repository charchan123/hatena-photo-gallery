'use strict';
const $=id=>document.getElementById(id), R=6371008.8, rad=Math.PI/180;
const bearingNames=['北','北東','東','南東','南','南西','西','北西'];
// Synthetic local east/south metres around a fictional origin. No device sensors.
function point(x,y){
  return {x,y,lat:-y/R/rad,lon:x/R/rad};
}
function vector(a,b){
  const u=a.lat*rad,v=b.lat*rad,l=(b.lon-a.lon)*rad;
  const h=Math.sin((v-u)/2)**2+Math.cos(u)*Math.cos(v)*Math.sin(l/2)**2;
  const d=2*R*Math.asin(Math.sqrt(Math.min(1,h)));
  const deg=(Math.atan2(Math.sin(l)*Math.cos(v),Math.cos(u)*Math.sin(v)-Math.sin(u)*Math.cos(v)*Math.cos(l))/rad+360)%360;
  return {d,deg,name:bearingNames[Math.round(deg/45)%8]};
}
const waypoints=[[0,0],[33,-35],[41,-56],[20,-95],[27,-110],[100,-146],[92,-192],[95,-208],[154,-247],[141,-300],[151,-315],[209,-342],[235,-295],[219,-231],[244,-195],[302,-184],[346,-215],[361,-271],[401,-307],[416,-357],[389,-410],[312,-435],[269,-404],[218,-429],[183,-471],[113,-454],[65,-418],[33,-356],[-18,-332],[-53,-273],[-41,-224],[-75,-182],[-91,-133],[-66,-105],[-76,-61],[-55,-29],[0,0]];
// Interpolate the sample trail once, then travel by arc length.
const course=[];
for(let i=0;i<waypoints.length-1;i++){
 const p=waypoints[Math.max(0,i-1)],a=waypoints[i],b=waypoints[i+1],q=waypoints[Math.min(i+2,waypoints.length-1)];
 for(let j=0;j<16;j++){
  const t=j/16;
  course.push(a.map((v,k)=>v+0.5*t*(b[k]-p[k]+t*(2*p[k]-5*v+4*b[k]-q[k]+t*(3*v-p[k]-3*b[k]+q[k])))));
 }
}
course.push([0,0]);
let lengthM=0;
course.forEach(([x,y],i)=>{if(i)lengthM+=Math.hypot(x-course[i-1][0],y-course[i-1][1]);course[i].push(lengthM)});
function position(s){
 const i=course.findIndex(v=>v[2]>=s);
 if(i<=0)return point(0,0);
 const a=course[i-1],b=course[i],k=(s-a[2])/(b[2]-a[2]);
 return point(a[0]+k*(b[0]-a[0]),a[1]+k*(b[1]-a[1]));
}
function level(x,y){return 786+x*.104-y*.122+12*Math.sin((x+1.2*y)/135)+9*Math.cos((y-.6*x)/82)}
const source=Object.freeze({
 sample(s,t,mode){
  const p=position(s);
  if(mode==='lost')return null;
  const jitter=mode==='still'?point(p.x+1.2*Math.cos(t),p.y+1.2*Math.sin(t)):p;
  return {...(mode==='jump'?point(p.x+1350,p.y-800):jitter),time:t,
   alt:mode==='noalt'?null:Math.round(level(p.x,p.y)),accuracy:mode==='bad'?85:Math.round(9+3*Math.sin(t/19)+Math.cos(t/7))};
 }
});
let elevations,alertMode,phase,mode,speed,elapsed,metres,walked,fix,start,segments,gap,problem,lastSample,cam,view;
let followAnchor=null,simLimit=0,simStarted=0,savedNotice=false;
function reset(keepVault=false){
 window.Rescue?.detach();
 window.FieldUI?.clear();window.KinokoVoice?.clear();touches.clear();downAt=null;followAnchor=null;simLimit=0;simStarted=0;savedNotice=false;
 window.KinokoReplay?.clear();if(restoredRecord&&!keepVault)window.KinokoVault?.dropSession();
 const leavingReview=!!restoredRecord;
 demoEvidence.reset();restoredRecord=null;
 clearLive();resetExtras();resetHeading();
 elevations=[];alertMode='';phase='ready';mode='normal';speed=20;elapsed=metres=walked=lastSample=0;
 fix=live?null:source.sample(0,0,mode);start=null;segments=[];gap=false;problem='';view='auto';cam=null;
 if(leavingReview)window.KinokoMaps?.leaveReview();
 render();
}
function record(f,t){
 const prev=fix;
 if(!f||f.accuracy>35||!Number.isFinite(f.accuracy)||
   (!live&&prev&&vector(prev,f).d>Math.max(12,3*(t-prev.time)))){
   directionBreak();problem=!f?'信号消失':f.accuracy>35?'精度低下':'位置飛び';
   gap=true;return;
 }
 const discontinuity=gap||!start||!segments.length;
 const courseHeading=!live&&Number.isFinite(f.demoMetres)&&mode!=='still'?
  vector(position(Math.max(0,f.demoMetres-2)),position(Math.min(lengthM,f.demoMetres+2))).deg:null;
 observeDirection(f,discontinuity,courseHeading,f.motionSensor);
 delete f.motionSensor;
 problem='';fix=f;
 if(!start)start=f;
 if(gap||!segments.length){segments.push([f]);gap=false;return}
 const seg=segments.at(-1),d=vector(seg.at(-1),f).d;
 if(d>=(live?Math.max(4,0.85*Math.max(f.accuracy,seg.at(-1).accuracy)):Math.max(3,f.accuracy*.35))){metres+=d;seg.push(f)}
}
function sample(){
 const v=elevations.at(-1);
 if(!v||v[0]!==lastSample)elevations.push([lastSample,null]);
 else v[1]=null;
 const f=demoEvidence.syntheticSample(walked,lastSample,mode);
 // Keep rejecting a sustained artificial jump even after a long outage.
 if(mode==='jump'&&(!fix||vector(fix,f).d>1000)){directionBreak();problem='位置飛び';gap=true;return}
 record(f,lastSample);
 if(!problem){elevations.at(-1)[1]=f.alt;demoEvidence.accept(f)}
}
function advance(seconds){
 if(live||phase!=='running')return;
 elapsed+=seconds;
 while(lastSample+1<=elapsed){
  lastSample++;
  if(start&&mode!=='still')walked=simLimit?(walked+1.15)%lengthM:Math.min(lengthM,walked+1.15);
  sample();
  if((simLimit?lastSample>=simLimit:walked>=lengthM)||lastSample>=20000){elapsed=lastSample;finishDemo();view='auto';break}
 }
 render();
}
function clock(t){return [Math.floor(t/3600),Math.floor(t/60)%60,Math.floor(t)%60].map(n=>String(n).padStart(2,'0')).join(':')}
const icon=d=>'<svg viewBox="0 0 24 24" style="stroke:none;fill:currentColor"><path d="'+d+'"/></svg>';
function render(){
 const ready=phase==='ready',run=phase==='running',done=phase==='done',v=start&&fix?vector(fix,start):null;
 $('alt').innerHTML=problem||!fix||fix.alt==null?'未取得':fix.alt+' <small>m</small>';
 $('acc').textContent=problem?(problem==='精度低下'?'± '+(live?poor:85)+' m':'測位不可'):fix?'± '+Math.ceil(fix.accuracy)+' m':'未測位';
 $('distance').innerHTML=!v||problem?'—':Math.round(v.d)+' <small>m</small>';
 const direction=v&&!problem&&v.d>=1;
 $('dir').textContent=direction?v.name:problem?'測位待ち':ready?'開始前':'出発地点';
 $('degrees').textContent=direction?Math.round(v.deg)%360+'°・直線':'直線距離';
 $('arrow').classList.toggle('off',!direction);

 $('watch').textContent=clock(elapsed);
 $('total').innerHTML=metres<100?Math.round(metres)+' <small>m</small>':(metres/1000).toFixed(2)+' <small>km</small>';
 $('state').textContent=({ready:'開始前',paused:'一時停止中',done:'探索終了',running:problem||'GPS良好'})[phase];
 $('last').textContent='最終測位 '+(fix?fixTime(fix):'—');
 $('rate').textContent=live?'':'×'+speed;
 $('modeName').textContent=live?'実GPS':'合成GPS';
 $('heightLabel').textContent=live?'GPS高度':'合成GPS標高';
 $('sim').classList.toggle('live',live);

 $('warning').style.top=(topPad||165)+'px';
 renderExtras();
 document.documentElement.style.setProperty('--dot',problem?'#c6661a':run?'#288456':'#728477');
 $('acc').style.color=problem?'#963e0c':'';
 const notice=alertMode==='far'&&v?.d>=200?'直線で200 m以上（仮）':alertMode==='low'?'電池残量15%（仮）':alertMode==='sun'?'日没まで20分（仮）':'';
 const loss=['信号消失','測位待ち','時間切れ','測位不能'].includes(problem)&&lastSample-(fix?.time||0)>=60?'未測位1分以上':problem;
 $('warning').textContent=problem?loss+'｜'+(fix?'最終位置を表示':'測位待ち'):notice||(segments.length>1?'欠測区間あり・距離に含まず':'');
 $('toggle').className=ready||done?'primary':'';
 const key=phase+live+savedNotice;
 if(!live&&done)$('state').textContent=restoredRecord?day+'・履歴再生':'終了・未保存';
 if(ready&&savedNotice)$('state').textContent='保存済み';
 $('saveMain').hidden=!(done&&!live&&!restoredRecord&&demoEvidence.eligible());$('exploreActions').classList.toggle('unsaved',!$('saveMain').hidden);$('saveMain').disabled=!start||!fix;
 $('historyMain').hidden=live||!ready&&!done||!!restoredRecord;
 $('longStatus').hidden=live||!simLimit||ready||!!restoredRecord;
 if(simLimit&&simStarted)$('longStatus').textContent='長時間試験 '+clock(elapsed)+' / '+clock(simLimit)+'（実経過 '+clock((Date.now()-simStarted)/1000)+'）';
 if(live&&run&&!problem&&fix&&fix.accuracy>15){$('state').textContent='精度に注意';$('warning').textContent='GPS精度に注意 ±'+Math.ceil(fix.accuracy)+' m'}
 if($('toggle').dataset.state!==key){
  $('toggle').dataset.state=key;
  $('toggle').innerHTML=run?icon('M6 4h4v16H6zm8 0h4v16h-4z')+'一時停止':icon('M6 3 21 12 6 21Z')+(ready?(savedNotice?'新しい探索':'探索開始'):done?'新しい探索':'再開');
 }
 $('end').hidden=ready||done;

 if(live&&wakeWanted&&run&&wakeState)$('state').textContent+='・'+wakeState;
 if(live&&wakeWanted&&run&&wakeState&&wakeState!=='点灯中'&&!$('warning').textContent)$('warning').textContent=wakeState+'・消灯に注意';
 if(live&&run&&start&&!problem&&v.d>=200&&!$('warning').textContent)$('warning').textContent='出発から直線200 m以上（仮）';
 window.FieldUI?.sync();window.Rescue?.status();updateCompass();draw();requestTurn();
}
const terrain=$('terrain'),route=$('route'),bg=terrain.getContext('2d'),ctx=route.getContext('2d');
let W,H,dpr,topPad,compact;
function resize(){
 W=route.clientWidth;H=route.clientHeight;dpr=Math.min(devicePixelRatio||1,2);
 for(const c of [terrain,route]){c.width=Math.round(W*dpr);c.height=Math.round(H*dpr);c.getContext('2d').setTransform(dpr,0,0,dpr,0,0)}
 compact=H<370;
 $('map').classList.toggle('tight',compact);
 $('map').classList.toggle('tiny',H<290);
 topPad=document.querySelector('.cards').getBoundingClientRect().bottom-route.getBoundingClientRect().top+7;
 $('map').style.setProperty('--north-top',topPad+'px');$('warning').style.top=topPad+'px';
 if(cam)cam.mapAngle=null;draw();
}
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
function mapWindow(){
 const edge=compact?66:80;
 const left=edge,right=W-edge;
 const upper=topPad+($('warning').offsetHeight||0)+(H<290?14:20),lower=Math.max(upper+8,H-($('mapStatus').hidden?42:Math.max(66,H+route.getBoundingClientRect().top-$('mapStatus').getBoundingClientRect().top+20)));
 return {left,right,upper,lower}
}
function frame(){
 const current=fix||point(0,0);
 if(view==='follow'&&fix&&!problem&&(!followAnchor||restoredRecord||vector(followAnchor,fix).d>=Math.max(2,Math.min(8,fix.accuracy*.35))))followAnchor=fix;
 const p=view==='follow'?(followAnchor||current):current;
 let [x,y]=rotateXY(p.x,p.y),z=cam?.z||1;
 const box=mapWindow(),{left,right,upper,lower}=box;
 if(view==='auto'){
  // Avoid flattening the entire track or spreading a long recording as arguments.
  let l=Infinity,r=-Infinity,t=Infinity,b=-Infinity;
  const include=q=>{const [u,v]=rotateXY(q.x,q.y);l=Math.min(l,u);r=Math.max(r,u);t=Math.min(t,v);b=Math.max(b,v)};
  for(const seg of segments)for(const q of seg)include(q);
  for(const pin of pins)include(pin.p);
  if(fix)include(p);
  z=Math.min(1.85,Math.max(live?.0001:.12,(right-left)/Math.max(1,r-l)),Math.max(live?.0001:.025,(lower-upper)/Math.max(1,b-t)));
  if(!start){const [ax,ay]=inverseXY(0,(H-upper-lower)/2/1.1);return {x:ax,y:ay,z:1.1}}
  x=(l+r)/2;y=(t+b)/2;
 }
 const offsetX=view==='follow'?0:(W-left-right)/2/z;
 const [cx,cy]=inverseXY(x+offsetX,y+(H-upper-lower)/2/z);
 return {x:cx,y:cy,z};
}
function projection(x,y){
 const [a,b]=rotateXY(x-cam.x,y-cam.y);
 return [a*cam.z+W/2,b*cam.z+H/2];
}
function unproject(x,y){
 const [a,b]=inverseXY((x-W/2)/cam.z,(y-H/2)/cam.z);
 return [cam.x+a,cam.y+b];
}
function viewBounds(){
 const corners=[[0,0],[W,0],[W,H],[0,H]].map(p=>unproject(...p));
 return [Math.min(...corners.map(p=>p[0])),Math.max(...corners.map(p=>p[0])),
  Math.min(...corners.map(p=>p[1])),Math.max(...corners.map(p=>p[1]))]
}
function path(c,points,color,width,dash=[]){
 if(!points.length)return;
 c.beginPath();for(const a of points)c.lineTo(...a);
 c.lineCap=c.lineJoin='round';c.strokeStyle=color;c.lineWidth=width;c.setLineDash(dash);c.stroke();c.setLineDash([]);
}
function disc(c,x,y,r,fill,stroke,width=1){
 c.beginPath();c.arc(x,y,r,0,2*Math.PI);c.fillStyle=fill;c.fill();
 if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke()}
}
function label(c,str,x,y,size,color,halo='#ebf3e3'){
 c.font='bold '+size+'px sans-serif';c.textAlign='center';c.textBaseline='middle';c.strokeStyle=halo;c.lineWidth=3;c.strokeText(str,x,y);c.fillStyle=color;c.fillText(str,x,y)
}
function paintLand(){
 if(!live&&window.MapRender?.matchesMode(true)){drawGrid();$('mapStatus').hidden=false;$('credit').hidden=true;$('mapStatus').textContent='合成GPS・実地形は非表示';return}
 if(restoredRecord&&window.KinokoMaps?.gridReview()){
  drawGrid();$('mapStatus').hidden=false;$('mapStatus').setAttribute('data-alert','');$('mapStatus').textContent=KinokoMaps.reviewNotice();$('credit').hidden=true;return
 }
 if(live||window.MapRender?.matchesMode(false)){if(window.MapRender)MapRender.paint();else drawGrid();return}
 $('mapStatus').hidden=false;$('credit').hidden=true;
 $('mapStatus').removeAttribute('data-alert');
 $('mapStatus').textContent=restoredRecord?'記録：内蔵架空地図・合成GPS':window.MapRender?.selected()?'架空地図・選択地域は実GPS用':'架空地図・合成GPS';
 const c=bg,z=cam.z,[west,east,north,south]=viewBounds();
 c.fillStyle='#dbe9d2';c.fillRect(0,0,W,H);
 // Irregular stands of deciduous trees and conifers.
 const hash=(a,b)=>{const n=Math.sin(a*17.11+b*23.327)*13493;return n-Math.floor(n)};
 const tile=2**Math.round(Math.log2(210/z));
 for(let i=Math.floor(west/tile)-1;i<=east/tile+1;i++)for(let j=Math.floor(north/tile)-1;j<=south/tile+1;j++){
  const [x,y]=projection((i+.4*hash(i,j))*tile,(j+.6*hash(j,i))*tile);
  c.fillStyle=hash(i,j)>.45?'#92bb8e36':'#f4f5d549';c.beginPath();
  for(let k=0;k<56;k++){let a=k*Math.PI/28,r=tile*z*(.39+.06*Math.sin(a*3+i)+.04*Math.cos(a*5+j));c.lineTo(x+r*Math.cos(a),y+1.25*r*Math.sin(a))}c.closePath();c.fill();
 }
 // Contours from the same synthetic elevation field as the receiver.
 const step=10/z,interval=z<.35?20:z<.8?10:5;
 c.lineWidth=1;
 for(let i=0;i<W+10;i+=10)for(let j=0;j<H+10;j+=10){
  const pts=[[i,j],[i+10,j],[i+10,j+10],[i,j+10]];
  const h=pts.map(p=>level(...unproject(...p)));
  for(let k=Math.ceil(Math.min(...h)/interval)*interval;k<=Math.max(...h);k+=interval){
   const edge=[];
   for(let n=0;n<4;n++){const m=(n+1)%4;
    if((h[n]<k)!==(h[m]<k))edge.push(pts[n].map((v,a)=>v+(pts[m][a]-v)*(k-h[n])/(h[m]-h[n])));
   }
   if(edge.length>=2)path(c,edge,k%(5*interval)?'#8e9c7061':'#879469a6',k%(5*interval)?.9:1.35)
  }
 }
 const cell=2**Math.round(Math.log2(44/z));
 for(let i=Math.floor(west/cell)-1;i<=east/cell+1;i++)for(let j=Math.floor(north/cell)-1;j<=south/cell+1;j++){
  const ran=hash(i,j);if(ran<.23)continue;
  const [x,y]=projection((i+ran*.65)*cell,(j+hash(j,i)*.7)*cell);
  c.save();c.translate(x,y);const k=.68+ran*.48;c.scale(k,k);
  c.fillStyle='#739b754f';c.fill(new Path2D('M0 -10L-5 0H-3L-8 7H-1V10H1V7H8L3 0H5Z'));
  if(ran>.76){c.translate(12,5);c.scale(.67,.67);c.fill(new Path2D('M0 -10L-7 6H7Z'))}c.restore()
 }
 const creek=[],trail=[],fork=[];
 for(let ix=-10;ix<=(east-west)*z+10;ix+=5){
  const x=west+ix/z;
  creek.push(projection(x,154-x*.59+19*Math.sin(x/41)+7*Math.cos(x/13)));
  trail.push(projection(x,-x*.91+24*Math.sin(x/59)-12*Math.sin(x/105)));
  fork.push(projection(x,-365+.44*x+26*Math.sin(x/75)));
 }
 path(c,creek,'#9fc9ca',6);path(c,creek,'#c7e4e1',3);
 path(c,fork,'#f8f5df',5);path(c,fork,'#aeaa8c',1.3,[4,6]);
 path(c,trail,'#c5c7ac',14);path(c,trail,'#fffbed',12);path(c,trail,'#c1b99c',1.4,[6,7]);
 for(const [x,y,name] of [[-83,-82,'こならの森'],[300,-80,'沢の小径'],[35,-282,'苔の丘'],[348,-351,'白樺峠'],[-186,164,'あおば沢'],[195,58,'みずき沢'],[-280,-266,'ひぐらし林']]){
  if(z<.39&&x<100&&y>-200)continue;
  const [u,v]=projection(x,y);
  if(u<40||u>W-42||v<10||v>H-10||(u>W-148&&v>H-110)||(u>W-101&&v>H-226))continue;
  label(c,name,u,v,13,name.endsWith('沢')?'#467f89':'#53734e');
 }
 const m=[5,10,20,50,100,200,500,1000].filter(n=>n*z<=85).pop()||5;
 $('scale').style.width=m*z+'px';$('scale').textContent=m+' m';
}
function draw(){
 if(!W)return;
 const browse=live&&window.MapRender?.matchesMode(true);
 $('center').disabled=live&&!fix;
 $('fit').title=browse&&!fix?'選択地図の全体':'経路全体';
 $('fit').setAttribute('aria-label',$('fit').title);
 $('mOverview').hidden=!browse;
 const next=view==='manual'&&cam?cam:browse&&(view==='region'||!fix)?MapRender.overview():frame();
 if(!cam||cam.mapAngle!==angle||live&&!!origin!==cam.hasOrigin||next.x!==cam.x||next.y!==cam.y||next.z!==cam.z||view==='manual'){cam=next;paintLand()}else if(live&&(cam.realPhase!==phase||cam.sample!==fix)){paintLand()}
 cam.mapAngle=angle;
 if(live){cam.realPhase=phase;cam.hasOrigin=!!origin;cam.sample=fix}
 updateCompass();
 $('center').setAttribute('aria-pressed',String(view==='follow'));$('followLabel').textContent=view==='follow'?'追従ON':'追従OFF';
 ctx.clearRect(0,0,W,H);
 const pos=p=>projection(p.x,p.y);
 for(const seg of segments){
  const line=seg.map(pos);
  if(window.KinokoReplay?.active()){
   path(ctx,line,'#fff',6);path(ctx,line,'#8b9d8a',3);
   let end=0;while(end<seg.length&&seg[end].time<=elapsed)end++;
   const passed=end===seg.length?line:line.slice(0,end);path(ctx,passed,'#fff',9);path(ctx,passed,'#28744e',5);
   if(passed.length===1)disc(ctx,...passed[0],3,'#28744e')
  }else{path(ctx,line,'#fffeff',9);path(ctx,line,'#28744e',5)}
  if(segments.length>1)for(const end of [line[0],line.at(-1)])disc(ctx,...end,4,'#fff','#267149',2)
 }
 if(!fix){drawPins();if(restoredRecord&&start){const [a,b]=pos(start);disc(ctx,a,b,11,'white','#28593f',3);label(ctx,'出発',a,b+22,13,'#28593f')}return}
 const [x,y]=pos(fix),[a,b]=pos(start||fix),sep=Math.hypot(x-a,y-b);
 if(start&&sep>10&&!problem)path(ctx,[[x,y],[a,b]],'#a66220',2.6,[7,7]);
 const r=fix.accuracy*cam.z;
 if(!problem&&Number.isFinite(r)&&r>0){
  disc(ctx,x,y,r,'#2984ef30','#2574c577');
 }
 if(sep>29&&start){
  disc(ctx,a,b,15,'white','#355c3c',3);
  ctx.fillStyle='#365d3e';ctx.fill(new Path2D('M'+(a-7)+' '+(b-1)+'l7 -6 7 6v8h-5v-5h-4v5h-5z'));
 }
 if(start||phase==='ready'){
  const text=start?'出発地点':'出発予定地',width=start?78:94;
  const base=route.getBoundingClientRect(),obstacles=['.cards','#north','#mapManagerOpen','#mapStatus','#credit','#scale','#tools','#warning'].map(k=>document.querySelector(k)).filter(n=>n.getClientRects().length).map(n=>{const q=n.getBoundingClientRect();return [q.left-base.left,q.top-base.top,q.right-base.left,q.bottom-base.top]});
  const fits=(lx,ly)=>lx-width/2>=4&&lx+width/2<=W-4&&ly>=13&&ly<=H-13&&Math.hypot(lx-x,ly-y)>26&&!obstacles.some(([l,t,r,b])=>lx+width/2+3>l&&lx-width/2-3<r&&ly+16>t&&ly-16<b);
  const candidate=[[a,b+34],[a,b-34],[a+width/2+22,b],[a-width/2-22,b]].find(([lx,ly])=>fits(lx,ly)&&!pins.some(pin=>{const [px,py]=pos(pin.p);return Math.abs(lx-px)<width/2+16&&Math.abs(ly-py)<31}));
  if(candidate){const [lx,ly]=candidate;ctx.beginPath();ctx.roundRect(lx-width/2,ly-13,width,26,7);ctx.fillStyle='#ffffffef';ctx.fill();label(ctx,text,lx,ly,14,'#234e35','white')}

 }
 ctx.shadowColor='#21372e55';ctx.shadowBlur=5;
 if(heading!==null&&!problem){
  ctx.save();ctx.translate(x,y);ctx.rotate((heading-angle)*rad);
  const arrow=new Path2D('M0 -16 L10 10 L0 5 L-10 10 Z');
  ctx.fillStyle=problem||heldDirection()?'#57778d':'#287eee';ctx.fill(arrow);
  ctx.strokeStyle='white';ctx.lineWidth=3;ctx.lineJoin='round';ctx.stroke(arrow);ctx.restore()
 }else disc(ctx,x,y,11,problem?'#697970':'#287eee','white',4);
 ctx.shadowBlur=0;
 drawPins();
 // One geographic radius, including under a pin/arrow. The text stays readable below one pixel.
 if(!problem&&Number.isFinite(r)&&r>0){
  ctx.save();ctx.lineWidth=r<2?.7:1.5;
  ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);
  ctx.strokeStyle=r<14?'#fff':'#095ab5';ctx.stroke();
  if(r<14){ctx.setLineDash([2,2]);ctx.strokeStyle='#073f83';ctx.stroke()}
  ctx.restore()
 }
}
let stamp=performance.now();
function tick(){
 if(live){liveClock();return}
 const now=performance.now();
 if(phase==='running'&&!document.querySelector('dialog[open]:not(#drawer)')&&!document.hidden){
  const delta=(now-stamp)*speed/1000;
  if(Math.floor(elapsed+delta)>lastSample)advance(delta);
  else elapsed+=delta;
 }
 stamp=now;
}
const timer=setInterval(tick,100);
document.addEventListener('visibilitychange',()=>{stamp=performance.now()});
function begin(){
 if(window.kinokoPwaUpdateLock||window.kinokoMapBusy||window.kinokoVaultBusy)return;
 if(live){requestStart();return}
 if(phase==='ready'){demoEvidence.begin();dirty=true;savedNotice=false;simStarted=Date.now();followAnchor=null;view='follow'}else if(phase==='paused')demoEvidence.resume();
 phase='running';stamp=performance.now();
 if(!start){fix=null;if(!lastSample)elevations=[];if(!live)day=new Date().toLocaleDateString('ja-JP')}
 if(gap&&start){elevations.push([elapsed,null]);directionBreak()}else sample();
 render();window.Rescue?.save()
}
$('toggle').onclick=()=>{
 tick();
 if(phase==='done'&&live){requestStart();return}
 if(phase==='done'){
  const go=()=>Rescue.discardActive(()=>{const keep=speed,duration=simLimit;reset();speed=keep;simLimit=duration;Rescue.start()});
  if(dirty)confirmAction('記録を破棄しますか？','先に「探索を保存」で暗号化保存できます。','新しく開始',go);else go();
  return
 }
 if(phase==='ready'&&!live){Rescue.start();return}
 if(phase==='running'){directionBreak();if(live)pauseLive();else{demoEvidence.pause();phase='paused';render();Rescue.save()}}else begin()
};
function confirmAction(title,hint,ok,action){
 $('question').textContent=title;$('hint').textContent=hint;$('ok').textContent=ok;
 $('ok').onclick=()=>{$('confirm').close();action()};$('confirm').showModal()
}
function ask(ending){
 confirmAction(ending?'探索を終了しますか？':'初期状態に戻しますか？',
 ending?(live?'測位と地図通信を停止します。記録はこの画面でのみ確認できます。':'終了後も記録した経路を確認できます。'):'今回の記録を破棄し、合成GPSに戻ります。',
 ending?'終了する':'リセット',()=>{
 if(ending){directionBreak();if(live){pauseLive();phase='done'}else finishDemo();view='auto';render()}
 else Rescue.discardActive(()=>{live=false;reset()})
 })
}
$('end').onclick=()=>{tick();ask(true)};
 $('saveMain').onclick=()=>window.KinokoVault?.openSave();
 $('historyMain').onclick=()=>$('pastTab').click();
$('cancel').onclick=()=>$('confirm').close();
$('settingsOpen').onclick=()=>{
 tick();updateCompass();showSettings();window.KinokoVoice?.reloadPreference();$('alertMode').value=alertMode;$('speed').value=String(speed);$('scenario').value=mode;
 $('scenario').disabled=$('speed').disabled=phase==='done';$('durationChoice').value=String(simLimit);$('durationChoice').disabled=phase!=='ready';
 $('panel').showModal()
};
$('close').onclick=()=>$('panel').close();
$('apply').onclick=()=>{
 window.KinokoVoice?.applyPreference();
 if(applySettings())return;
 if(phase==='ready')simLimit=Number($('durationChoice').value)||0;
 const previousMode=mode;alertMode=$('alertMode').value;speed=Number($('speed').value);mode=$('scenario').value;$('panel').close();
 if(!live&&phase==='running'&&mode!==previousMode)sample();
 if(!live&&phase!=='ready')window.Rescue?.save();
 if(phase==='ready'){
  fix=null;elevations=[];problem='';gap=false;
  if(['lost','jump','bad'].includes(mode))sample();
  else fix=source.sample(0,0,mode)
 }
 render()
};
$('reset').onclick=()=>{$('panel').close();ask(false)};
for(const modal of document.querySelectorAll('dialog:not(#drawer)'))modal.onclose=()=>{stamp=performance.now()};
$('center').onclick=()=>{if(live&&!fix)return;view='follow';followAnchor=null;draw()};
$('fit').onclick=()=>{view=live&&!fix?'region':'auto';draw()};
$('mOverview').onclick=()=>{if(live&&MapRender.matchesMode(true)&&!window.kinokoMapBusy){$('mapManager').close();view='region';draw()}};
function zoom(f,x=W/2,y=H/2){
 const z=clamp(cam.z*f,live?.0004:.08,9);
 if(view==='follow'){cam.z=z;draw();return}
 const [dx,dy]=inverseXY(x-W/2,y-H/2);
 cam.x+=dx*(1/cam.z-1/z);cam.y+=dy*(1/cam.z-1/z);
 cam.z=z;view='manual';draw()
}
$('in').onclick=()=>zoom(1.45,W/2,(topPad+H)/2);
$('out').onclick=()=>zoom(1/1.45,W/2,(topPad+H)/2);
route.onwheel=e=>{e.preventDefault();zoom(e.deltaY<0?1.2:1/1.2,e.offsetX,e.offsetY)};
const touches=new Map();
route.onpointerdown=e=>{route.setPointerCapture(e.pointerId);touches.set(e.pointerId,[e.offsetX,e.offsetY])};
route.onpointermove=e=>{
 if(!touches.has(e.pointerId))return;
 const old=touches.get(e.pointerId),cur=[e.offsetX,e.offsetY];
 touches.set(e.pointerId,cur);
 if(touches.size===2){
  const other=[...touches.values()].find(p=>p!==cur);
  const distance=p=>Math.hypot(other[0]-p[0],other[1]-p[1]);
  if(distance(old)>2){
   const prev=[(old[0]+other[0])/2,(old[1]+other[1])/2];
   const next=[(cur[0]+other[0])/2,(cur[1]+other[1])/2];
   const anchor=unproject(...prev);
   cam.z=clamp(cam.z*distance(cur)/distance(old),live?.0004:.08,9);
   const [dx,dy]=inverseXY((next[0]-W/2)/cam.z,(next[1]-H/2)/cam.z);
   if(view!=='follow'){cam.x=anchor[0]-dx;cam.y=anchor[1]-dy;view='manual'}draw()
  }
 }else{
  if(view!=='manual'&&downAt&&Math.hypot(cur[0]-downAt[0],cur[1]-downAt[1])<6)return;
  view='manual';const [dx,dy]=inverseXY(cur[0]-old[0],cur[1]-old[1]);cam.x-=dx/cam.z;cam.y-=dy/cam.z;draw()
 }
};
route.onlostpointercapture=route.onpointercancel=route.onpointerup=e=>touches.delete(e.pointerId);
// Detail sheets pause simulated time. Never bridge missing elevations or track gaps.
const chart=$('chart'),plot=chart.getContext('2d');
function trace(){
 plot.clearRect(0,0,720,360);
 const list=segments.flat().reverse();
 $('summary').textContent='出発地点までの直線 '+$('distance').innerText+'　記録距離 '+$('total').innerText+
 (segments.length>1?'　中断・欠測あり':'');
 $('note').textContent='緑が記録経路、橙が選択点です。欠測部分は飛ばします。直線の方角や安全に通れる帰路を示すものではありません。';
 $('scrub').disabled=list.length<2;
 $('scrub').max=Math.max(0,list.length-1);
 if(!list.length){label(plot,'探索開始後に確認できます',360,180,29,'#496353');$('moment').textContent='';return}
 const rp=list.map(p=>rotateXY(p.x,p.y));
 const xs=rp.map(p=>p[0]),ys=rp.map(p=>p[1]);
 const l=Math.min(...xs),r=Math.max(...xs),t=Math.min(...ys),b=Math.max(...ys);
 const z=Math.min(550/Math.max(1,r-l),262/Math.max(1,b-t));
 const xy=p=>{const [x,y]=rotateXY(p.x,p.y);return [360+(x-(l+r)/2)*z,176+(y-(t+b)/2)*z]};
 for(const seg of segments){path(plot,seg.map(xy),'#347653',7);disc(plot,...xy(seg[0]),5,'#347653')}
 const p=list[Number($('scrub').value)];
 const [x,y]=xy(start);
 const [nx,ny]=rotateXY(0,-24);path(plot,[[650,45],[650+nx,45+ny]],'#ad4a37',4);
 label(plot,'N',650+nx*1.5,45+ny*1.5,20,'#ad4a37');
 disc(plot,x,y,16,'#245238','white',4);label(plot,'出発',x,y+30,22,'#245238');
 disc(plot,...xy(p),13,'#dd6d16','white',4);
 $('moment').textContent='記録時刻　'+fixTime(p)+'　'+(p.alt==null?'標高未取得':p.alt+' m');
}
$('scrub').oninput=trace;
$('dismiss').onclick=()=>$('detail').close();
for(const id of ['heights','review']){
 const card=$(id),alt=id==='heights';
 card.onclick=()=>{
  if(alt){window.FieldUI.show(2);return}
  if(restoredRecord)window.KinokoReplay?.pause();
  tick();$('title').textContent=alt?'標高の推移':'来た道を確認';
  $('back').hidden=alt;$('numbers').hidden=!alt;$('scrub').value=0;
  $('detail').dataset.kind=id;
  trace();
  $('detail').showModal()
 };
 card.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();card.click()}}
}
// Only a confirmed session can own a geolocation subscription.
let live=false,watchId=null,generation=0,received=0,poor=null,origin=null,epoch=0,
    wakeWanted=false,wake=null,latestTimestamp=0,monitorStart=0,wakeState='';
function fixTime(p){return live?new Date(p.utc).toLocaleTimeString('ja-JP',{hour12:false,hour:'2-digit',minute:'2-digit',second:'2-digit'}):clock(28800+p.time)}
function clearLive(){
 for(const k of ['summary','moment','deviceInfo','numbers','note'])$(k).textContent='';
 plot.clearRect(0,0,720,360);
 stopSensors();origin=null;poor=null;latestTimestamp=0;wakeWanted=false;wakeState='';clearMap();
}
function stopSensors(){
 generation++;
 if(watchId!==null){navigator.geolocation.clearWatch(watchId);watchId=null}
 if(wake){wake.release().catch(()=>{});wake=null}
 suspendMap()
}
async function stayAwake(){
 if(!wakeWanted||!live||phase!=='running'||wake)return;
 const g=generation;
 try{
  const w=await navigator.wakeLock.request('screen');
  if(g!==generation||!wakeWanted||wake){await w.release();return}
  wake=w;wakeState='点灯中';w.addEventListener('release',()=>{if(wake===w){wake=null;wakeState='点灯解除'}})
 }catch{if(g===generation)wakeState='点灯不可'}
}
function pauseLive(){
 if(phase==='running')syncTime();
 directionBreak();stopSensors();phase='paused';gap=true;elevations.push([elapsed,null]);render()
}
function syncTime(){
 elapsed=(performance.now()-epoch)/1000;lastSample=Math.floor(elapsed)
}
function liveClock(){
 if(phase!=='running')return;
 const before=lastSample;syncTime();
 if(lastSample===before)return;
 if(performance.now()-received>20000&&!problem)missing('信号消失');
 else render()
}
function missing(msg){
 directionBreak();problem=msg;gap=true;
 if(elevations.at(-1)?.[1]!=null)elevations.push([elapsed,null]);
 render()
}
function requestStart(){
 if(!isSecureContext||!navigator.geolocation){
  confirmAction('この環境では測位できません','AndroidのChromeで同梱手順のlocalhostをお試しください。','閉じる',()=>{});return
 }
 confirmAction(phase==='paused'?'実測を再開しますか？':'実GPSを開始しますか？',
 (phase==='done'?'前の実測は破棄します。':'')+'現在地・標高・経路を表示します。記録はメモリ内のみ。端末の測位サービスが通信する場合があります。'+mapDisclosure()+'外部標高通信なし。一時停止・終了・非表示で測位を止めます。山での帰路判断には使用できません。','許可して開始',activate)
}
function activate(){
 if(window.kinokoPwaUpdateLock||window.kinokoMapBusy||window.kinokoVaultBusy)return;
 if(!live||document.hidden||phase==='running')return;
 demoEvidence.reset();
 if(phase==='done'){const k=wakeWanted;reset();wakeWanted=k}
 if(phase==='ready'){if(!['manual','region'].includes(view))view='follow';followAnchor=null}
 phase='running';epoch=performance.now()-elapsed*1000;
 received=performance.now();monitorStart=Date.now();problem='測位待ち';gap=!!start;
 const g=++generation;
 const valid=()=>g===generation&&live&&phase==='running'&&!document.hidden;
 const fail=err=>{
  if(!valid())return;
  syncTime();
  if(err.code===1){pauseLive();missing('許可拒否')}
  else missing(err.code===3?'時間切れ':'測位不能')
 };
 try{
  watchId=navigator.geolocation.watchPosition(p=>{if(valid())acceptPosition(p)},fail,
    {enableHighAccuracy:true,timeout:15000,maximumAge:0});
  stayAwake();render()
 }catch{pauseLive();missing('測位不可')}
}
function acceptPosition({coords:c,timestamp:ts}){
 if(!live||phase!=='running'||document.hidden)return;
 syncTime();
 if(!c||!Number.isFinite(ts)||ts<monitorStart-1000||ts>Date.now()+2000||Date.now()-ts>20000||ts<latestTimestamp){
  missing('測位時刻異常');return
 }
 if(ts===latestTimestamp)return;
 latestTimestamp=ts;
 const {latitude:lat,longitude:lon,accuracy:a}=c;
 if(!Number.isFinite(lat)||!Number.isFinite(lon)||Math.abs(lat)>85.05112878||Math.abs(lon)>180||!Number.isFinite(a)||a<=0){missing('測位不能');return}
 if(a>35){poor=Math.ceil(a);missing('精度低下');return}
 const p={lat,lon,utc:ts,time:elapsed,accuracy:a,alt:Number.isFinite(c.altitude)?Math.round(c.altitude):null,
  vertical:Number.isFinite(c.altitudeAccuracy)&&c.altitudeAccuracy>=0?c.altitudeAccuracy:null, motionSensor:{heading:c.heading,speed:c.speed}};
 if(fix){
  const dt=(ts-fix.utc)/1000;
  if(dt>20)missing('信号消失');
  if(vector(fix,p).d>Math.max(15,dt*3.5+Math.max(a,fix.accuracy))){missing('位置飛び');return}
 }
 projectReal(p);received=performance.now();record(p,elapsed);elevations.push([elapsed,p.alt,p.vertical,p.utc]);render()
}
function showSettings(){
 $('choice').value=live?'live':'demo';$('keep').checked=wakeWanted;choose();
 $('deviceInfo').textContent=live&&fix?'最終有効点（非公開） '+fix.lat.toFixed(6)+' / '+fix.lon.toFixed(6)+'　'+fixTime(fix):'';
}
function choose(){
 const real=$('choice').value==='live';
 $('realSettings').hidden=!real;$('demoSettings').hidden=real
}
$('choice').onchange=choose;
function applySettings(){
 const next=$('choice').value==='live';
 if(!next&&!live)return false;
 const keep=$('keep').checked;
 $('panel').close();
 function change(){
  if(live!==next){live=next;reset()}
  if(live){
   wakeWanted=keep;
   if(!keep&&wake){wake.release().catch(()=>{});wake=null}
   if(!keep)wakeState='';
   stayAwake()
  }
  render()
 }
 if(next!==live&&phase!=='ready')confirmAction('モードを切り替えますか？','今回の探索を終了して画面内の記録を破棄します。','破棄して変更',()=>Rescue.discardActive(change));
 else change();
 return true
}
function interrupt(){if(live&&phase==='running')pauseLive()}
document.addEventListener('visibilitychange',()=>{if(document.hidden)interrupt()});
window.addEventListener('pagehide',interrupt);
window.addEventListener('pageshow',()=>{if(live&&phase==='paused')render()});
document.addEventListener('resume',()=>{if(live&&phase==='paused')render()});
document.addEventListener('freeze',interrupt);
window.addEventListener('freeze',interrupt);
// Normalized Mercator projection, kept from Preview 4.1. No external map fetch code.
const merc=(lat,lon)=>[(lon+180)/360,(1-Math.asinh(Math.tan(lat*rad))/Math.PI)/2];
function projectReal(p){
 const [u,v]=merc(p.lat,p.lon);
 if(!origin){
  const old=MapRender.browseOrigin();
  origin={u,v,size:2*Math.PI*R*Math.cos(p.lat*rad)};
  if(view==='manual'&&cam&&old){
   cam.x=(old.u+cam.x/old.size-u)*origin.size;
   cam.y=(old.v+cam.y/old.size-v)*origin.size;
   cam.z*=old.size/origin.size
  }
 }
 const du=u-origin.u;
 p.x=(du-Math.round(du))*origin.size;
 p.y=(v-origin.v)*origin.size
}
function suspendMap(){window.MapRender?.release()}
function clearMap(){suspendMap();$('credit').hidden=true;$('mapStatus').hidden=true}
function mapDisclosure(){return '外部地図通信なし。保存済み地図または相対表示を使用します。'}
function refreshMap(){if(W&&cam){paintLand();draw()}}
function permitted(){return false}
function drawGrid(){
 bg.fillStyle='#eaf1e7';bg.fillRect(0,0,W,H);
 if(!cam)return;
 const step=10**Math.ceil(Math.log10(38/cam.z));
 const size=step/(step*cam.z>155?2:1);
 const [w,e,n,s]=viewBounds();
 for(let x=Math.ceil(w/size)*size;x<=e;x+=size)path(bg,[projection(x,n),projection(x,s)],'#d1dfd1',1);
 for(let y=Math.ceil(n/size)*size;y<=s;y+=size)path(bg,[projection(w,y),projection(e,y)],'#d1dfd1',1);
 const m=[5,10,20,50,100,200,500,1000,2000,5000,10000,20000,50000].filter(d=>d*cam.z<=90).pop()||5;
 $('scale').style.width=m*cam.z+'px';$('scale').textContent=m>=1000?m/1000+' km':m+' m'
}
window.addEventListener('offline',()=>{if(W&&cam)refreshMap()});
window.addEventListener('online',()=>{if(W&&cam)refreshMap()});
// Link only verified master identifiers to exact existing public page names.
const guide=new Map([["kaentake","カエンタケ"],["dokutsurutake","ドクツルタケ"],["chichiawatake","チチアワタケ"],["hiratake","ヒラタケ"],["yanagimatsutake","ヤナギマツタケ"],["chaamigasatake","チャアミガサタケ"],["ooshirokarakasatake","オオシロカラカサタケ"],["aitake","アイタケ"],["matsuouji","マツオウジ"],["usuhiratake","ウスヒラタケ"],["kiirosuppontake","キイロスッポンタケ"],["akayamadori","アカヤマドリ"],["hiromenotogariamigasatake","ヒロメノトガリアミガサタケ"],["amigasatake","アミガサタケ"],["kikurage","キクラゲ"],["hebikinokomodoki","ヘビキノコモドキ"],["hanaiguchi","ハナイグチ"],["karakasatake","カラカサタケ"],["yamaiguchi","ヤマイグチ"],["kikubanaiguchi","キクバナイグチ"],["kurokawa","クロカワ"],["oowaraitake","オオワライタケ"],["aorouji","アオロウジ"],["urabenigasa","ウラベニガサ"],["togariamigasatake","トガリアミガサタケ"],["noutake","ノウタケ"],["ukonhatsu","ウコンハツ"],["enokitake","エノキタケ"],["kinigaiguchi","キニガイグチ"],["kotengutakemodoki","コテングタケモドキ"],["tamagotake","タマゴタケ"],["aragekikurage","アラゲキクラゲ"],["uraguronigaiguchi","ウラグロニガイグチ"],["ookitunetake","オオキツネタケ"],["kiamiashiiguchi","キアミアシイグチ"],["seitakaiguchi","セイタカイグチ"],["tamachoreitake","タマチョレイタケ"],["tsubaaburashimeji","ツバアブラシメジ"],["hoteishimeji","ホテイシメジ"],["midorinigaiguchi","ミドリニガイグチ"],["miyamatamagotake","ミヤマタマゴタケ"],["akajikou","アカジコウ"],["akamomitake","アカモミタケ"],["amitake","アミタケ"],["anzutake","アンズタケ"],["usutake","ウスタケ"],["urabenihoteisimeji","ウラベニホテイシメジ"],["oniigutimodoki","オニイグチモドキ"],["kakisimeji","カキシメジ"],["kaninotume","カニノツメ"],["kabairoturutake","カバイロツルタケ"],["kawarihatu","カワリハツ"],["gantake","ガンタケ"],["kitunetake","キツネタケ"],["kiraratake","キララタケ"],["kusaurabenitake","クサウラベニタケ"],["kutibenitake","クチベニタケ"],["kuritake","クリタケ"],["kurohatu","クロハツ"],["kotamagotengutake","コタマゴテングタケ"],["kotubutake","コツブタケ"],["syougenji","ショウゲンジ"],["siroonitake","シロオニタケ"],["tititake","チチタケ"],["cyanamemututake","チャナメツムタケ"],["tutiguri","ツチグリ"],["turutake","ツルタケ"],["tengutake","テングタケ"],["naratake","ナラタケ"],["nigakuritake","ニガクリタケ"],["numeriiguti","ヌメリイグチ"],["numerisugitake","ヌメリスギタケ"],["hatakesimeji","ハタケシメジ"],["hatinosutake","ハチノスタケ"],["hatutake","ハツタケ"],["haratake","ハラタケ"],["hokoritake","ホコリタケ"],["matutake","マツタケ"],["mannentake","マンネンタケ"],["mukitake","ムキタケ"],["yamadoritakemodoki","ヤマドリタケモドキ"],["rurihatutake","ルリハツタケ"],["benitengutake","ベニテングタケ"],["dokuyamadori","ドクヤマドリ"],["shiitake","シイタケ"]]);
const keyText=s=>s.trim().normalize('NFKC').replace(/[ぁ-ゖ]/g,c=>String.fromCharCode(c.charCodeAt(0)+96));
const uid=()=>Array.from(crypto.getRandomValues(new Uint8Array(12)),v=>v.toString(16).padStart(2,'0')).join('');
let pins,selected,draft,activeSession,day,dirty,markers=[],focusGuide=null;
function resetExtras(){
 $('ok').onclick=null;
 for(const id of ['title','question','hint'])$(id).replaceChildren();
 const chart=$('chart');chart.getContext('2d').clearRect(0,0,chart.width,chart.height);
 pins=[];markers=[];selected=draft=focusGuide=null;activeSession=uid();day='';dirty=false;
 $('pinForm').reset();$('pinNotice').textContent='';$('headingStatus').textContent='';
 for(const id of ['entries','related','suggestions','pinInfo','pinTitle','pinMemo','pinFacts','guideStatus','storageInfo','bookStatus'])$(id).replaceChildren()
}
function renderExtras(){
 $('pinAdd').hidden=phase!=='running'&&phase!=='paused';
 $('pinAdd').disabled=false;
 $('journalLabel').textContent='発見一覧 '+pins.length;
 $('sim').hidden=!!restoredRecord;$('exploreActions').hidden=!!restoredRecord;
}
function drawPins(){
 markers=[];
 for(const [i,pin] of pins.entries()){
  const [ax,ay]=projection(pin.p.x,pin.p.y);
  if(ax<0||ay<0||ax>W||ay>H)continue;
  const x=ax,y=ay;
  const found=markers.find(m=>Math.hypot(m.x-x,m.y-y)<18);
  if(found){found.ids.push(i);continue}
  markers.push({x,y,ax,ay,ids:[i]})
 }
 for(const m of markers){
  const {x,y,ax,ay,ids}=m;
  if(!problem&&fix&&Math.hypot(...projection(fix.x,fix.y).map((v,i)=>v-[x,y][i]))<20)disc(ctx,x,y,20,'#dceeff','#287eee',3);
  const active=window.KinokoReplay?.active()&&ids.some(i=>window.KinokoReplay.highlight(pins[i].p.time));
  const visited=!window.KinokoReplay?.active()||ids.some(i=>pins[i].p.time<=elapsed);
  if(active)disc(ctx,x,y,23,'#ffe5a9','#de951b',3);
  disc(ctx,x,y,14,visited?'#ad501a':'#647968','#fff',2.6);
  label(ctx,ids.length>1?'×'+ids.length:String(ids[0]+1),x,y,13,'#fff',visited?'#ad501a':'#647968')
 }
}
let downAt=null;
route.addEventListener('pointerdown',e=>{downAt=touches.size===1?[e.offsetX,e.offsetY]:null});
route.addEventListener('click',e=>{
 if(!downAt||Math.hypot(e.offsetX-downAt[0],e.offsetY-downAt[1])>8)return;
 const hit=markers.find(m=>Math.hypot(e.offsetX-m.x,e.offsetY-m.y)<23);
 if(hit){if(hit.ids.length===1)details(pins[hit.ids[0]]);else book()}
});
document.querySelectorAll('[data-close]').forEach(btn=>btn.onclick=()=>$(btn.dataset.close).close());
function el(tag,txt,cls){
 const n=document.createElement(tag);n.textContent=txt;if(cls)n.className=cls;return n
}
function btn(txt,fn,cls){
 const b=el('button',txt,cls);b.type='button';b.onclick=fn;return b
}
function facts(p){
 return (live?new Date(p.utc).toLocaleDateString('ja-JP'):day)+' '+fixTime(p)+'　'+(p.alt==null?'高度未取得':p.alt+' m')+'　精度 ±'+Math.ceil(p.accuracy)+' m'
}
function lookup(){
 const input=$('mushroom'),q=keyText(input.value),cat=$('category').value;
 const list=$('suggestions');list.replaceChildren();focusGuide=null;
 if(cat!=='目印'&&cat!=='不明・候補名'){
  const alias=window.KinokoVoice?.candidate(input.value);
  const matches=[...guide].filter(([id,name])=>q?name.includes(q):['マツタケ','タマゴタケ','シイタケ'].includes(name));
  if(alias&&!matches.some(([,n])=>n===alias))matches.unshift([...guide].find(([,n])=>n===alias));
  focusGuide=matches.find(([id,name])=>name===q)?.[0]||null;
  for(const [id,name] of matches.slice(0,5)){
   list.append(btn(alias===name?'候補　'+name:name,()=>{if(alias===name)window.KinokoVoice.remember(input.value);input.value=name;lookup()}))
  }
 }
 $('guideStatus').textContent=focusGuide?'図鑑と連携　'+guide.get(focusGuide):q?'仮名・目印として登録できます。':'ひらがな・カタカナで図鑑を検索'
}
$('mushroom').oninput=$('category').onchange=lookup;
function edit(pin=null){
 if(restoredRecord||(!pin&&phase!=='running'))return;
 if(!pin&&(!fix||problem)){window.alert('有効な測位がありません。発見地点は記録しません。測位復帰後に再試行してください。');return}
 draft=pin||{id:uid(),session:activeSession,p:live?{...fix}:demoEvidence.copy(fix),synthetic:!live,foundAt:Date.now()};
 $('editTitle').textContent=pin?'発見を編集':'発見を記録';
 $('pinInfo').textContent=facts(draft.p)+(draft.p.accuracy>15?'　位置の誤差に注意':'');
 $('pinNotice').textContent=live?'実測中。メモリだけに記録します。機密情報は入力しないでください。':'合成用です。実在の場所や個人情報は入力しないでください。';
 $('category').value=pin?.kind||'キノコ';$('mushroom').value=pin?.name||'';$('memo').value=pin?.memo||'';
 $('writePin').textContent=pin?'変更する':'登録';lookup();$('editor').showModal();window.KinokoVoice?.open(!pin)
}
$('pinAdd').onclick=()=>{
 if(phase==='paused'){window.alert('一時停止中です。再開して有効な測位を確認してから発見を登録してください。');return}
 edit()
};
$('pinForm').onsubmit=e=>{
 e.preventDefault();
 if(restoredRecord||!draft||draft.session!==activeSession||draft.synthetic===live)return;
 if(window.KinokoVoice&&!KinokoVoice.confirmUnapplied())return;window.KinokoVoice?.cancel();
 lookup();
 const name=$('mushroom').value.trim(),category=$('category').value;
 const item={...draft,name:guide.get(focusGuide)||name||(category==='目印'?'目印':'不明キノコ'),
  kind:!name&&category!=='目印'?'不明・候補名':category,guideId:focusGuide,memo:$('memo').value.trim()};
 const i=pins.findIndex(p=>p.id===item.id);
 if(i<0)pins.push(item);else pins[i]=item;
 dirty=true;Rescue.save();$('editor').close();render();if($('book').open)listPins();details(item)
};
function details(item){
 selected=item;
 $('pinTitle').textContent=item.name;
 $('pinFacts').textContent=item.kind+'　'+facts(item.p)+(item.p.accuracy>15?'　位置精度に注意':'')+(restoredRecord?'　図鑑ID: '+(item.guideId||'未登録'):'');
 if(restoredRecord)window.KinokoReplay?.pause();
 $('pinMemo').textContent=item.memo||'メモなし';
 const box=$('related');box.replaceChildren();
 $('editPin').hidden=$('dropPin').hidden=!!restoredRecord;
 if(!live&&!restoredRecord&&guide.has(item.guideId)){
  const a=el('a','図鑑で見る ↗');
  a.href='https://charchan123.github.io/hatena-photo-gallery/'+encodeURIComponent(guide.get(item.guideId))+'.html#guide-view';
  a.target='_blank';a.rel='noopener noreferrer';a.referrerPolicy='no-referrer';
  a.onclick=e=>{if(!window.confirm('公開図鑑を別タブで開きます。IPと閲覧種名が外部に伝わります。'))e.preventDefault()};
  box.append(a)
 }
 if(!live&&!restoredRecord)box.append(btn('関連する模擬記事を読む',()=>$('story').showModal(),'wide'));
 else box.append(el('p','端末内でのみ表示します。外部リンクは使用しません。'));
 $('pinDetail').showModal()
}
$('editPin').onclick=()=>{$('pinDetail').close();edit(selected)};
$('dropPin').onclick=()=>!restoredRecord&&confirmAction('この発見を削除しますか？','現在表示している探索から外します。','削除',()=>{
 pins=pins.filter(p=>p.id!==selected.id);dirty=true;Rescue.save();$('pinDetail').close();
 if($('book').open)listPins();render()
});
function book(){if(restoredRecord)window.KinokoReplay?.pause();listPins();$('book').showModal()}
$('journal').onclick=book;
$('currentTab').onclick=()=>listPins();
$('article').onclick=()=>$('story').showModal();
function listPins(){
 $('currentTab').classList.add('active');$('pastTab').classList.remove('active');
 $('pastTab').hidden=live||phase==='running'||phase==='paused';$('article').hidden=live||!start||!!restoredRecord;
 $('archive').hidden=live||!!restoredRecord||phase!=='done'||!start||!demoEvidence.eligible();
 $('vaultLock').hidden=!restoredRecord;
 $('storageInfo').textContent=live?'実測はメモリ内のみ。永続保存はできません。':restoredRecord?'復元済み・閲覧専用。ロックすると画面から消えます。':
  phase==='done'?'合成探索を暗号化して保存できます。':'探索終了後に暗号化保存できます。';
 $('bookStatus').textContent=(live?'実GPS・一時記録':'合成・こならの森')+'　'+clock(elapsed)+'　'+pins.length+'件';
 const list=$('entries');list.replaceChildren();
 if(!pins.length)list.append(el('p','有効な測位中に「発見」を押すと、その時点の位置を記録できます。'));
 pins.forEach((p,i)=>{
  const item=btn('',()=>{if(restoredRecord)window.KinokoReplay?.visit(p.p.time);details(p)}),title=el('span',p.name);
  title.append(el('small',facts(p.p)));item.append(el('span',i+1,'pinNo'),title);list.append(item)
 })
}
// Provenance is bound to the internal simulation session and object identity, not a UI label.
let restoredRecord=null;
const demoEvidence=(()=>{
 let session=null,known=new WeakMap();
 const fields=['x','y','lat','lon','time','alt','accuracy','demoMetres'];
 const snapshot=p=>Object.fromEntries(fields.map(k=>[k,p[k]]));
 function pack(p){
  const saved=known.get(p);
  if(!session||live||!saved||saved.token!==session.token||'utc' in p||fields.some(k=>p[k]!==saved.value[k]))throw Error('source');
  return {...saved.value};
 }
 return Object.freeze({
  reset(){session=null;known=new WeakMap()},
  begin(){if(live)return;session={token:{},startedAt:Date.now(),endedAt:null,pauses:[],samples:[],mapStart:window.MapStore?.reference(window.MapRender?.selected())??null};known=new WeakMap()},
  mapStart(){if(!this.eligible())throw Error('source');return structuredClone(session.mapStart)},
  syntheticSample(s,t,m){const p=source.sample(s,t,m);if(p){p.demoMetres=s;if(session&&!live&&!session.endedAt)known.set(p,{token:session.token,value:Object.freeze(snapshot(p))})}return p},
  accept(p){if(session&&!live&&!session.endedAt){if(session.samples.length>=22000){session.invalid=true;return}session.samples.push(pack(p))}},
  copy(p){const a=pack(p),q={...a};known.set(q,{token:session.token,value:Object.freeze(a)});return q},
  pause(){if(session&&!live&&!session.pauses.at(-1)?.open)session.pauses.push({pausedAt:Date.now(),resumedAt:null,elapsed,open:true})},
  resume(){const p=session?.pauses.at(-1);if(p?.open){p.resumedAt=Math.max(p.pausedAt,Date.now());p.open=false}},
  finish(){if(session&&!live){this.resume();session.endedAt=Math.max(session.startedAt,Date.now())}},
  eligible(){return !!session&&!session.invalid&&!live&&!!session.endedAt&&!restoredRecord},
  checkpoint(){
   if(!session||session.invalid||live||restoredRecord||!['running','paused','done'].includes(phase)||
      elevations.some(a=>a.length!==2)||pins.some(p=>p.session!==activeSession||p.synthetic!==true))throw Error('source');
   // Only trusted built-in samples can enter this array. Store samples once and refer to them by index.
   const ids=new Map(),samples=session.samples.map((p,i)=>{
    ids.set(JSON.stringify(p),i);
    return [p.demoMetres,p.time,p.x,p.y,p.alt,p.accuracy];
   });
   const idx=p=>{if(!p)return null;const i=ids.get(JSON.stringify(pack(p)));if(i===undefined)throw Error('source');return i};
   return {schema:1,source:'built-in-simulation-v1',id:activeSession,day,phase,mode,speed,simLimit,elapsed,metres,walked,lastSample,
    startedAt:session.startedAt,endedAt:session.endedAt,savedAt:Date.now(),pauses:session.pauses,
    mapStart:session.mapStart,mapChoice:MapStore.reference(MapRender.selected()),
    // A real-only pack may already be selected when returning to simulation. Identity only, never a fix.
    localChoice:MapRender.matchesMode(true)?[MapRender.selected().id,MapRender.selected().active.source.id]:null,
    problem,gap,samples,start:idx(start),end:idx(fix),track:segments.map(s=>s.map(idx)),
    altitudes:elevations.map(([t,h])=>[t,h]),
    discoveries:pins.map(p=>({id:p.id,point:idx(p.p),kind:p.kind,name:p.name,guideId:p.guideId,memo:p.memo,foundAt:p.foundAt}))}
  },
  recover(r,region){
   if(live||phase!=='ready'||restoredRecord||r.source!=='built-in-simulation-v1')throw Error('source');
   // Never admit a GPS object as evidence, even through the restoration path.
   const samples=r.samples.map(([s,t,x,y,alt,accuracy])=>{
    if(!Number.isFinite(s)||s<0||s>lengthM||!Number.isInteger(t)||t<0||t>r.elapsed)throw Error('source');
    for(const m of ['normal','still','noalt']){
     const p=source.sample(s,t,m);
     if(Math.abs(p.x-x)<1e-7&&Math.abs(p.y-y)<1e-7&&p.alt===alt&&p.accuracy===accuracy)return {...p,demoMetres:s}
    }
    throw Error('source')
   });
   const ref=i=>{if(!Number.isInteger(i)||!samples[i])throw Error('format');return samples[i]};
   const lines=r.track.map(s=>s.map(ref)),first=r.start===null?null:ref(r.start),last=r.end===null?null:ref(r.end);
   const discoveries=r.discoveries.map(d=>({id:d.id,name:d.name,guideId:d.guideId,memo:d.memo,kind:d.kind,foundAt:d.foundAt,session:r.id,synthetic:true,p:ref(d.point)}));
   reset();
   session={token:{},startedAt:r.startedAt,endedAt:r.endedAt,pauses:r.pauses,samples,mapStart:r.mapStart};
   for(const p of samples)known.set(p,{token:session.token,value:Object.freeze(snapshot(p))});
   activeSession=r.id;day=r.day;simStarted=r.startedAt;simLimit=r.simLimit;mode=r.mode;speed=r.speed;
   elapsed=r.elapsed;metres=r.metres;walked=r.walked;lastSample=r.lastSample;problem=r.problem;
   segments=lines;fix=last;start=first;elevations=r.altitudes;pins=discoveries;dirty=true;
   phase=r.phase==='done'?'done':'paused';gap=phase==='paused'||r.gap;
   if(r.phase==='running')session.pauses.push({pausedAt:r.savedAt,elapsed,open:true,resumedAt:null});
   view='auto';MapRender.install(region);render()
  },
  capture(){
   if(!this.eligible()||phase!=='done'||!start||!fix||pins.some(p=>p.session!==activeSession||!p.synthetic))throw Error('source');
   const now=Math.max(session.endedAt,Date.now());
   return {schema:2,source:'built-in-simulation-v1',id:activeSession,day,startedAt:session.startedAt,endedAt:session.endedAt,
    elapsed,metres,walked,problem,pauses:session.pauses.map(({pausedAt,resumedAt,elapsed})=>({pausedAt,resumedAt,elapsed})),
    samples:session.samples.map(p=>({...p})),start:pack(start),end:pack(fix),track:segments.map(seg=>seg.map(pack)),
    altitudes:elevations.map(a=>a.slice()),discoveries:pins.map(p=>({id:p.id,point:pack(p.p),name:p.name,kind:p.kind,guideId:p.guideId,memo:p.memo,foundAt:p.foundAt??null})),
    savedAt:now,updatedAt:now,state:'complete'};
  }
 });
})();
function finishDemo(){demoEvidence.finish();phase='done';window.Rescue?.save()}
function restoreVaultRecord(r,mapReview){
 if(live||phase!=='ready')throw Error('source');
 reset();restoredRecord=r;phase='done';day=r.day;elapsed=r.elapsed;walked=r.walked;
 activeSession=r.id;metres=r.metres;lastSample=Math.floor(elapsed);problem=r.problem;
 segments=r.track;fix=r.end;start=r.start;elevations=r.altitudes;
 pins=r.discoveries.map(d=>({id:d.id,session:r.id,synthetic:true,name:d.name,kind:d.kind,memo:d.memo,guideId:d.guideId,p:d.point,foundAt:d.foundAt}));
 const last=segments.at(-1);
 if(last.length>=2){const v=vector(last.at(-2),last.at(-1));if(v.d>=3){heading=v.deg;headingKind='記録末尾の移動方向';headingStamp=null}}
 dirty=false;window.KinokoMaps?.enterReview(mapReview);render();
}
function lockVaultRecord(keepVault=false){
 window.KinokoReplay?.clear();
 if(!restoredRecord)return;
 for(const d of document.querySelectorAll('dialog[open]'))d.close();
 for(const id of ['title','summary','numbers','moment','note','question','hint','deviceInfo','pinNotice','headingStatus'])$(id).replaceChildren();
 const chart=$('chart');chart.getContext('2d').clearRect(0,0,chart.width,chart.height);
 $('scrub').value='0';$('scrub').max='0';downAt=null;
 reset(keepVault);
}
$('archive').onclick=()=>window.KinokoVault?.openSave();
$('pastTab').onclick=()=>{
 if(live||phase==='running'||phase==='paused')return;
 if(restoredRecord){window.KinokoVault?.returnList();return}
 if(phase!=='ready'){
  $('book').close();confirmAction('保存済み記録を開きますか？','画面の未保存記録を破棄します。','開く',()=>Rescue.discardActive(()=>{reset();window.KinokoVault?.openRestore()}));
 }else window.KinokoVault?.openRestore();
};
$('vaultLock').onclick=()=>window.KinokoVault?.lock();

// Direction is independent of geographic coordinates, path data and storage.
// Bearings: true north=0°, clockwise positive. Map rotates in the opposite direction.
let headUp=false,heading=null,headingKind='',headingAnchor=null,headingStamp=null,angle=0,turnFrame=0,turnAt=0;
const normDeg=v=>(v%360+360)%360;
const shortTurn=(a,b)=>((b-a+540)%360+360)%360-180;
function rotateXY(x,y,a=angle){
 const c=Math.cos(a*rad),s=Math.sin(a*rad);
 return [c*x+s*y,-s*x+c*y];
}
function inverseXY(x,y,a=angle){return rotateXY(x,y,-a)}
function resetHeading(){
 cancelAnimationFrame(turnFrame);turnFrame=0;turnAt=0;
 heading=headingAnchor=headingStamp=null;headingKind='';angle=0;headUp=false
}
function directionBreak(){headingAnchor=null;headingStamp=null}
function observeDirection(p,broken,courseHeading,sensor){
 if(broken){directionBreak()}
 const t=live?p.utc/1000:p.time;
 if(!Number.isFinite(t)||!Number.isFinite(p.accuracy)||p.accuracy>15||
   (!live&&mode==='still')||(live&&Number.isFinite(sensor?.speed)&&sensor.speed>=0&&sensor.speed<.35)){directionBreak();return}
 if(!headingAnchor){headingAnchor=p;return}
 const dt=t-(live?headingAnchor.utc/1000:headingAnchor.time);
 if(dt<=0)return;
 if(dt>45){directionBreak();headingAnchor=p;return}
 const motion=vector(headingAnchor,p);
 const minimum=live?Math.max(5,1.2*Math.max(headingAnchor.accuracy,p.accuracy)):3;
 if(motion.d<minimum)return;
 const velocity=motion.d/dt;
 if(velocity<.35||velocity>4.5){directionBreak();headingAnchor=p;return}
 let estimate=motion.deg,kind=live?'GPS移動方向（測位点）':'合成GPS移動方向';
 // Use reported true-north heading only when motion independently supports it.
 if(live&&sensor&&Number.isFinite(sensor.heading)&&sensor.heading>=0&&sensor.heading<360&&
    Number.isFinite(sensor.speed)&&sensor.speed>=.7&&sensor.speed<=4.5&&
    Math.abs(shortTurn(motion.deg,sensor.heading))<=60){
  estimate=sensor.heading;kind='GPS移動方向（端末heading）'
 }
 if(!live&&Number.isFinite(courseHeading))estimate=courseHeading;
 if(heading===null){heading=estimate}
 else{
  const delta=shortTurn(heading,estimate);
  if(Math.abs(delta)>=6)heading=normDeg(heading+delta*(Math.abs(delta)>50?.85:.65))
 }
 headingKind=kind;headingStamp=t;headingAnchor=p;
}
function heldDirection(){
 const now=live?Date.now()/1000:lastSample;
 return heading!==null&&(headingStamp===null||phase!=='running'||!!problem||
     (!live&&mode==='still')||now-headingStamp>(live?12:8))
}
function directionStatus(){
 return heading===null?'方角取得待ち':heldDirection()?'最後の有効な方角':headingKind
}
function updateCompass(){
 const button=$('north'),pending=headUp&&heading===null,held=headUp&&heldDirection();
 button.classList.toggle('heading-up',headUp);
 button.setAttribute('aria-pressed',String(headUp));
 $('northMode').textContent=headUp?(pending?'取得待ち':held?'方角維持':'進行方向'):'北固定';
 $('northNeedle').style.transform='rotate('+(-angle)+'deg)';
 button.title=(headUp?'進行方向固定':'北固定')+' / '+directionStatus()+'（タップで切替）';
 button.setAttribute('aria-label',button.title);
 $('headingStatus').textContent=(headUp?'進行方向固定':'北固定')+'・'+directionStatus()+
  (heading===null?'':' '+Math.round(heading)%360+'°');
 $('map').setAttribute('aria-label',(live?'実GPS':'架空の森')+'・'+(headUp?'進行方向固定':'北固定'));
 const v=fix&&start?vector(fix,start):null;
 $('arrow').style.transform='rotate('+((v?.deg||0)-angle)+'deg)';
}
function targetAngle(){return headUp&&heading!==null?heading:0}
function animateTurn(now){
 turnFrame=0;
 if(document.hidden||!cam){turnAt=0;return}
 const dt=turnAt?Math.min(80,now-turnAt):16;turnAt=now;
 const delta=shortTurn(angle,targetAngle());
 // Avoid map motion under a dragging/pinching finger. Finish promptly on release.
 if(touches.size){turnFrame=requestAnimationFrame(animateTurn);return}
 const next=Math.abs(delta)<.25?targetAngle():normDeg(angle+Math.sign(delta)*Math.min(Math.abs(delta),dt*.18));
 if(next!==angle){
  // Preserve the current position's screen coordinates in manual view.
  const anchor=fix||point(cam.x,cam.y),offset=rotateXY(anchor.x-cam.x,anchor.y-cam.y);
  angle=next;
  if(view==='manual'){
   const [dx,dy]=inverseXY(...offset);cam.x=anchor.x-dx;cam.y=anchor.y-dy
  }
  draw();
  if($('detail').open&&$('detail').dataset.kind==='review')trace()
 }
 if(angle!==targetAngle())turnFrame=requestAnimationFrame(animateTurn);
 else turnAt=0
}
function requestTurn(){
 if(!turnFrame&&angle!==targetAngle())
  turnFrame=requestAnimationFrame(animateTurn)
}
$('north').onclick=()=>{
 headUp=!headUp;
 // In a running exploration, switching from fit to heading-up enters follow.
 // Manual pan/zoom and explicit full-track fit remain available.
 // Respect manual and full-track views on orientation change.
 updateCompass();draw();requestTurn()
};
document.addEventListener('visibilitychange',()=>{
 if(document.hidden){cancelAnimationFrame(turnFrame);turnFrame=0;turnAt=0}
 else requestTurn()
});

reset();resize();new ResizeObserver(resize).observe($('map'));
