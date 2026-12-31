'use strict';
// Coordinates in the practice catalog are integer cells on a fixed 1024 x 1024 board.
const Geo=(()=>{
 const kinds={point:'地点',circle:'円形範囲',polygon:'探索範囲',region:'地域名',unknown:'場所不明'};
 const accuracy={point:'手動の目安',circle:'半径内',polygon:'指定範囲内',region:'広域のみ',unknown:'不明'};
 const init=()=>({places:[],stars:[],changes:[],maps:Object.keys(MAPS).map(id=>({id,name:MAPS[id].title,enabled:true})),choices:[],practice:{}});
 function polygon(ps){
  if(ps.length<3||ps.length>40||new Set(ps.map(p=>p.join())).size!==ps.length)return false;
  const cross=([x,y],[u,v],[a,b])=>(u-x)*(b-y)-(a-x)*(v-y);
  let area=0,n=ps.length;
  for(let i=0;i<n;i++){
   let a=ps[i],b=ps[(i+1)%n];area+=cross([0,0],a,b);
   for(let j=i+2;j<n;j++){
    if(!i&&j===n-1)continue;
    let c=ps[j],d=ps[(j+1)%n];
    if(cross(a,b,c)*cross(a,b,d)<=0&&cross(c,d,a)*cross(c,d,b)<=0)return false;
   }
  }
  return Math.abs(area)>10
 }
 function valid(p){
  strict(p,['id','map','kind','points','radius','name','note','accuracy','source','confirmed','date','origin']);
  check(/^m[1-9]\d{0,4}$/.test(p.id)&&str(p.id,6)&&str(p.kind,10)&&Object.hasOwn(kinds,p.kind)&&p.kind!=='unknown');
  check(stamp(p.date)&&p.date,'date:place');
  check(str(p.name,40)&&p.name.trim()&&str(p.note,120)&&stamp(p.date)&&p.date&&p.source==='synthetic-manual'&&p.confirmed===true&&p.accuracy===accuracy[p.kind]);
  check(arr(p.points,40)&&p.points.every(a=>arr(a,2)&&a.length===2&&a.every(v=>Number.isInteger(v)&&v>=0&&v<=1024)));
  check(p.kind==='region'?p.map===null&&!p.points.length:str(p.map,10)&&Object.hasOwn(MAPS,p.map)&&(p.kind==='polygon'?polygon(p.points):p.points.length===1));
  check(p.kind==='circle'?Number.isInteger(p.radius)&&p.radius>=20&&p.radius<=3000:p.radius===null)
 }
 function validate(g,e){
  strict(g,Object.keys(init()));check(arr(g.places,5000)&&arr(g.stars,500)&&uniq(g.stars,x=>x)&&arr(g.changes,200)&&arr(g.choices,20));
  let refs=new Set();
  for(let p of g.places){valid(p);check(!refs.has(p.id));refs.add(p.id);check(refs.has(p.origin))}
  check(g.stars.every(id=>refs.has(id)));
  strictPractice(g.practice);
  for(let v of [...Object.values(e.locations),...Object.values(g.practice)])check(typeof v.place==='number'||refs.has(v.place));
  for(let item of g.changes){strict(item,['at','total','action','ref']);check(stamp(item.at)&&item.at,'date:change');check(Number.isSafeInteger(item.total)&&item.total>=0&&item.total<=7000&&['set','clear','favorite','delete','edit','map'].includes(item.action)&&(item.ref===null||refs.has(item.ref)))}
  check(Array.isArray(g.maps)&&g.maps.length===Object.keys(MAPS).length&&uniq(g.maps,x=>x.id)&&g.maps.every(m=>{strict(m,['id','name','enabled']);return str(m.id,10)&&Object.hasOwn(MAPS,m.id)&&str(m.name,40)&&m.name.trim()&&typeof m.enabled==='boolean'}));
  check(g.choices.every(id=>str(id,10)&&Object.hasOwn(MAPS,id)))
 }
 function strictPractice(a){
  check(a&&Object.getPrototypeOf(a)===Object.prototype&&Object.keys(a).length<=938);
  const bad=Object.keys(a).filter(id=>!Fixed142.has(id));
  if(bad.length)throw Error('practice:'+bad.length);
  for(let [id,v] of Object.entries(a)){strict(v,['place','basis']);check(/^demo-obs-[0-9a-f]{64}$/.test(id)&&v.basis==='模擬'&&(v.place===-1||str(v.place,6)))}
 }
 function summary(x){
  const a=Object.values(x.edits.locations),k=a.filter(m=>m.place!==-1).length;
  return '設定合計 '+a.length+'枚（場所登録 '+k+'枚・不明 '+(a.length-k)+'枚）・写真グループ '+x.edits.groups.length+'件・元写真との関連付け '+Object.keys(x.edits.links).length+'件・お気に入り '+(x.geo.stars.length+x.edits.favorites.length)+'件・公開写真の練習 '+Object.keys(x.geo.practice).length+'枚 ／ 元写真共有 '+x.shared.length+'組・元写真側 '+(x.originals?.obs.length||0)+'グループ'
 }
 return {init,validate,valid,kinds,accuracy,summary,polygon}
})();
