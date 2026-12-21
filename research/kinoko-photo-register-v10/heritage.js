'use strict';
// Preview 3 #220 history.js: preserve time evidence and paused/gap handling.
const corrections=Object.create(null);
const finite=x=>typeof x==='number'&&Number.isFinite(x),gps=p=>p&&finite(p.lat)&&finite(p.lon)&&Math.abs(p.lat)<=90&&Math.abs(p.lon)<=180;
function wall(p){if(!p.date)return null;let t=Date.parse(p.date+'Z');return Number.isFinite(t)?t+(corrections[p.camera]||0)*60000+(p.subsec?Number('0.'+p.subsec)*1000:0):null}
function instant(p){let w=wall(p);if(w===null||!p.offset)return null;let s=p.offset[0]==='-'?-1:1;return w-s*(Number(p.offset.slice(1,3))*60+Number(p.offset.slice(4,6)))*60000}
const localDay=p=>wall(p)===null?'日時不明':new Date(wall(p)).toISOString().slice(0,10);
function dist(a,b){let r=Math.PI/180, dlat=(b.lat-a.lat)*r,dlon=(b.lon-a.lon)*r,u=Math.sin(dlat/2)**2+Math.cos(a.lat*r)*Math.cos(b.lat*r)*Math.sin(dlon/2)**2;return 12742000*Math.asin(Math.sqrt(Math.min(1,u)))}
function timeDiff(a,b){const x=instant(a),y=instant(b);if(x!==null&&y!==null)return Math.abs(x-y);if(wall(a)!==null&&wall(b)!==null&&a.camera===b.camera&&!a.offset&&!b.offset)return Math.abs(wall(a)-wall(b));return Infinity}
function trackCandidate(p,log){
 const t=instant(p);if(t===null)return null;
 for(let i=1;i<log.length;i++){let a=log[i-1],b=log[i],x=instant(a),y=instant(b);
  if(x!==null&&y!==null&&x<=t&&t<=y&&y>x&&y-x<=120000&&gps(a)&&gps(b)&&finite(a.accuracy)&&finite(b.accuracy)&&Math.max(a.accuracy,b.accuracy)<=35&&a.segment!=null&&a.segment===b.segment&&!a.paused&&!b.paused&&dist(a,b)<300){let f=(t-x)/(y-x);return{type:'B',lat:a.lat+(b.lat-a.lat)*f,lon:a.lon+(b.lon-a.lon)*f,why:'合成GPSログの前後点で時刻照合。未確認の推定候補。'}}
 }return null
}

// Preview 4.6.2 #228 map-render.js. Local synthetic tiles only.
const WORLD=2*Math.PI*6371008.8;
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
