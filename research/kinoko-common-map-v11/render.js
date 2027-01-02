'use strict';
const poi={parking:'P',toilets:'WC',shelter:'避',alpine_hut:'小屋',wilderness_hut:'小屋',viewpoint:'眺',trailhead:'登'};
function terrain(ctx,D,p,style,box){
 const [X,Y,W,H]=box,G=geo(p.B),nx=Math.max(20,Math.ceil(p.w*22)),ny=Math.max(20,Math.ceil(p.h*19));
 const z=new Float32Array((nx+1)*(ny+1)),shade=canvas(nx+1,ny+1),c=shade.getContext('2d'),im=c.createImageData(nx+1,ny+1);
 const N=nx+1;
 for(let j=0;j<=ny;j++)for(let i=0;i<=nx;i++)z[j*N+i]=D.elevation(...G.ll(i/nx,j/ny));
 const paths=[new Path2D(),new Path2D()];
 for(let j=0;j<=ny;j++)for(let i=0;i<=nx;i++){
  let k=j*N+i,a=z[k],b=i<nx?z[k+1]:a,d=j<ny?z[k+N]:a,e=i<nx&&j<ny?z[k+N+1]:a;
  let shade=Math.max(-60,Math.min(24,(b+d-2*a)*(style==='relief'?1.65:style==='route'?.45:.92)));
  let col=a<0?[161,210,227]:a>2450?[242,231,212]:[235,239,221];
  im.data.set([col[0]+shade,col[1]+shade,col[2]+shade,255],4*k);
  if(i===nx||j===ny)continue;
  let step=p.interval*(style==='route'?2:1);
  for(let m=Math.max(step,Math.ceil(Math.min(a,b,d,e)/step)*step);m<Math.max(a,b,d,e);m+=step){
   let pts=[],add=(h,g,x,y,u,v)=>{if((h<=m)!==(g<=m)){let f=(m-h)/(g-h);pts.push([X+(i+x+(u-x)*f)*W/nx,Y+(j+y+(v-y)*f)*H/ny])}};
   add(a,b,0,0,1,0);add(b,e,1,0,1,1);add(e,d,1,1,0,1);add(d,a,0,1,0,0);
   if(pts.length===4&&(a<=m)===((a+b+d+e)/4<=m))pts.push(pts.shift());
   let path=paths[Number(m%(5*step)===0)];
   while(pts.length>=2){path.moveTo(...pts.pop());path.lineTo(...pts.pop())}
  }
 }
 c.putImageData(im,0,0);
 ctx.drawImage(shade,X-W/nx/2,Y-H/ny/2,W+W/nx,H+H/ny);
 return paths
}
async function drawLevel(D,p,s,style,tick){
 let screen=canvas(s.w*256,s.h*256),ctx=screen.getContext('2d',{alpha:false});
 ctx.fillStyle='#f6f4eb';ctx.fillRect(0,0,screen.width,screen.height);
 const xy=(x,y)=>{let [i,j]=KN.merc(y,x);return [(i*s.n-s.x)*256,(j*s.n-s.y)*256]};
 let [a,b,c,d]=p.B,[X,Y]=xy(a,d),[r,u]=xy(c,b),W=r-X,H=u-Y;
 ctx.beginPath();ctx.rect(X,Y,W,H);ctx.clip();
 let contours=terrain(ctx,D,p,style,[X,Y,W,H]),fine=s.z===p.z,labels=[],groups={};
 for(let k of types)groups[k]=[];
 for(let [index,f] of D.features.entries()){
  if(index%5000===0)await tick();
  let path=new Path2D(),anchor=null,l=0;
  for(const part of f.g){
   const line=part.length>2;
   for(let i=0;i<part.length;i+=2){
    let [x,y]=xy(part[i]/1e5,part[i+1]/1e5);
    if(x>=X&&x<=r&&y>=Y&&y<=u&&(!line||i<=part.length*.52||!anchor))anchor=[x,y];
    if(i===0)path.moveTo(x,y);else path.lineTo(x,y)
   }
   l+=part.length;
  }
  if(l>2)groups[f.k].push([path,f.f]);
  if(anchor&&(f.t||poi[f.k])){
   const ranks={peak:0,town:1,lake:2,place:3,trailhead:4,alpine_hut:4,wilderness_hut:4,shelter:4,river:5,main:6,toilets:7,viewpoint:7,parking:8,trail:9,track:9,road:10};
   const rank=ranks[f.k]??20;
   if(rank<=(fine?[4,7,10][p.q]:3))labels.push([rank,...anchor,f])
  }
 }
 function area(k,color){ctx.fillStyle=color;for(let [path] of groups[k])ctx.fill(path,'evenodd')}
 area('wood',style==='land'?'#64ac77aa':'#81b88555');area('grass','#badf8540');area('urban','#dfcbb68f');
 ctx.lineJoin=ctx.lineCap='round';
 for(let i=0;i<2;i++){ctx.lineWidth=i?1.05:.56;ctx.strokeStyle=style==='relief'?(i?'#82552aa6':'#946d486e'):(i?'#99765280':'#926b473d');ctx.stroke(contours[i])}
 area('lake','#92cde3');
 function line(k,col,width,dash=[],special=false){
  ctx.lineWidth=width;ctx.strokeStyle=col;ctx.setLineDash(dash);
  for(let [path,flags] of groups[k]){
   if(special&&flags){ctx.save();if(flags&2)ctx.setLineDash([3,4]);if(flags&4)ctx.strokeStyle='#a83d72';if(flags&1){ctx.lineWidth=width+1;ctx.strokeStyle=flags&4?'#a83d72':'#596a76'}ctx.stroke(path);ctx.restore()}
   else ctx.stroke(path)
  }
 }
 const mul=fine?1:.72;
 line('coast','#418caa',1.5);line('stream','#60a9cd',1*mul);line('river','#318dbd',2.7*mul);
 line('rail','#777b83',1.3,[5,2]);
 line('road','#b3aca0',3.1*mul);line('road','#fffef7',2*mul,[],true);
 line('main','#bd8b47',5.3*mul);line('main','#ffd281',3.9*mul,[],true);
 line('track','#fefce6',3*mul);line('track','#8b5628',1.85*mul,[7,3],true);
 line('trail','#ffffffac',2.8*mul);line('trail','#bd423a',1.55*mul,[3,3],true);
 ctx.setLineDash([]);
 const seen=new Set(),occupied=new Set();
 for(let [rank,x,y,f] of labels.sort((a,b)=>a[0]-b[0])){
  const text=poi[f.k]||(rank===0?'▲ ':'')+f.t;
  if(!text||text.length>24||(!poi[f.k]&&seen.has(text)))continue;
  const fs=rank<2?16:rank<5?14:12;
  ctx.font='bold '+fs+'px "Yu Gothic", "Noto Sans CJK JP",sans-serif';
  let w=ctx.measureText(text).width,x0=x-w/2,keys=[];
  if(x0<X+4||x0+w>r-4||y<Y+10||y>u-10)continue;
  for(let i=Math.floor((x0-3)/14);i<=Math.floor((x0+w+3)/14);i++)for(let j=Math.floor((y-9)/14);j<=Math.floor((y+9)/14);j++)keys.push(j*1000+i);
  if(keys.some(k=>occupied.has(k)))continue;keys.forEach(k=>occupied.add(k));seen.add(text);
  ctx.fillStyle=rank===2||rank===5?'#075e92':poi[f.k]?'#544491':'#1f413c';
  ctx.lineWidth=3.6;ctx.strokeStyle='#fffef7';ctx.textBaseline='middle';ctx.strokeText(text,x0,y);ctx.fillText(text,x0,y)
 }
 return screen;
}
async function generate(m,p,title,style,progress=async()=>{}){
 must(title.trim()&&title.length<=60&&['normal','relief','route','land'].includes(style));
 const D=await localData(m,p,progress),counts={};
 for(let f of D.features)counts[f.k]=(counts[f.k]||0)+1;
 must(D.features.length>0,'地物がない範囲です。収録範囲を確認してください');
 const h={schema:1,kind:'local',style:'topo',title:title.trim(),attribution:credits,revision:'K11-'+m.digest.slice(0,12),tiles:[],dem16:b64(new Uint8Array(D.grid.buffer)),common:{version:2,bounds:p.B,crs:'EPSG:3857',levels:p.levels.map(s=>s.z),style,interval:p.interval*(style==='route'?2:1),quality:p.q,generated:new Date().toISOString(),sourceDate:m.date,edition:m.edition,source:m.digest,counts,license:'https://www.openstreetmap.org/copyright',dem:'Mapzen Skadi / 256 × 256 m values, NW first, linear Mercator grid'}};
 const pieces=[],tile=canvas(256,256),ctx=tile.getContext('2d');let offset=0;
 for(let s of p.levels){
  const screen=await drawLevel(D,p,s,style,()=>progress(.22+.67*pieces.length/p.count,'陰影・等高線と地物を描画'));
  for(let j=0;j<s.h;j++)for(let i=0;i<s.w;i++){
   ctx.drawImage(screen,i*256,j*256,256,256,0,0,256,256);
   let bytes=new Blob([un64(tile.toDataURL('image/jpeg',[.78,.88,.94][p.q]).split(',')[1])],{type:'image/jpeg'});
   let sha256=await KN.sha(await bytes.arrayBuffer());
   h.tiles.push({z:s.z,x:s.x+i,y:s.y+j,offset,length:bytes.size,mime:bytes.type,sha256});
   offset+=bytes.size;pieces.push(bytes);
   await progress(.22+.67*pieces.length/p.count,'地図画像を作成 '+pieces.length+' / '+p.count)
  }
  screen.width=screen.height=1;
 }
 h.common.origin=originRecord(m.digest,crypto.randomUUID(),privateOnly?'protected':'public');
 h.integrity=await KN.sha(enc.encode(JSON.stringify(h)));
 return checkPack(binary(h,pieces),progress)
}
async function mosaic(pack,z){
 let s=span(pack.B,z);
 if(pack.legacy){s.x=Math.round(pack.s.bounds[0]*s.n);s.y=Math.round(pack.s.bounds[1]*s.n);s.w=pack.dx*2**(z-12)/256;s.h=pack.dy*2**(z-12)/256}
 let out=canvas(s.w*256,s.h*256),ctx=out.getContext('2d');
 for(let j=0;j<s.h;j++)for(let i=0;i<s.w;i++){
  let blob=await KN.packBlob(pack.s,{z,x:i+s.x,y:j+s.y}),img=await createImageBitmap(blob);
  ctx.drawImage(img,i*256,j*256);img.close()
 }
 return {out,s}
}
