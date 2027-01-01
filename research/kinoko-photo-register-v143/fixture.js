'use strict';
const Fixture=(()=>{
const own=(o,k)=>Object.hasOwn(o,k);
const pad=n=>String(n).padStart(2,'0'), num=n=>n.toLocaleString('ja-JP');
const anomaly=d=>!d||/^(2000-01|2011-01)/.test(d)||d>new Date().toISOString().slice(0,10);
const JPEG=/\.jpe?g$|\.jpe$/i,RAW=/\.(rw2|cr2|cr3|nef|arw|dng|orf|raf|pef|nrw|srw|raw|rwl|3fr|iiq|mrw|sr2|x3f)$/i;
const names=['ベニテングタケ','タマゴタケ','ナラタケ','ヤマドリタケ','ムラサキシメジ','不明キノコ','アンズタケ','ベニタケ属','カワラタケ','ナメコ','テングタケ属','アイタケ','シイタケ','不明キノコ','アミガサタケ','風景'];
function demo(){
 const a=[],days=Array.from({length:101},(_,i)=>new Date(Date.UTC(2026,9,18-i*6)).toISOString().slice(0,10));
 for(let i=0;i<3231;i++){
  let day=i<32?'2000-01-01':i<64?'2011-01-01':days[Math.floor((i-64)/32)],j=i%32;
  const stack=j>=12&&j<18, t=7*3600+18*60+(stack?12*490+j-12:j*490)+(j>20?7200:0);
  const date=day+'T'+[Math.floor(t/3600),Math.floor(t/60)%60,t%60].map(pad).join(':');
  const pic=((stack||j===18?12:j>18?j-6:j)+Math.floor((i-64)/32)*3+16)%16;
  for(let kind of i<1913?['JPEG','RAW']:i<3207?['JPEG']:['RAW']){
   let camera=a.length<4534?'DC-G9M2':a.length<5073?'EOS Kiss X5':'EOS Kiss X2';
   let file='P'+(1000000+i)+(j===18?'_stack':'')+(kind==='JPEG'?'.JPG':camera==='DC-G9M2'?'.RW2':'.CR2');
   a.push({id:'d'+a.length,file,kind,date,camera,offset:a.length<4534?'+09:00':null,pic,focus:stack,sha:'demo-'+(i===94||i===95?i-16:i)+kind+(i===94||i===95?kind==='RAW'?'-raw':'':'')});
  }
 }
 return a
}
const fileOrder=new Intl.Collator('ja',{numeric:true});
function organize(rows,state){
 const seen=new Map(),pairs=new Map(),groups=[],lookup=new Map(),byDay=new Map();let duplicates=0,pairCount=0;
 const ordered=rows.slice().sort((a,b)=>(a.date||'z').localeCompare(b.date||'z')||fileOrder.compare(a.file,b.file));
 for(const p of ordered){
  const stem=(p.path||p.file).replace(/\.[^.]+$/,'').toLowerCase(),key=JSON.stringify([p.camera,stem,p.date,p.offset||'']);
  let old=pairs.get(key);p.dup=p.sha&&seen.has(p.sha)?seen.get(p.sha):null;
  if(p.dup)duplicates++;else if(p.sha)seen.set(p.sha,p.id);
  if(!state.unpair?.[key]&&old&&old.items.length===1&&old.items[0].kind!==p.kind&&p.date&&p.camera){old.items.push(p);pairCount++;continue}
  let seq=stem.match(/^(.*?)(\d{1,12})$/);
  const g={key,id:p.id,items:[p],series:seq?.[1],seq:seq?Number(seq[2]):null};groups.push(g);pairs.set(key,g)
 }
 let prev=null,run=[];
 function flush(){if(run.length>=3)for(let g of run)g.burst=run[0].id;run=[]}
 for(let g of groups){
  const p=g.items.find(x=>x.kind==='JPEG')||g.items[0];g.p=p;g.original=p.date?.slice(0,10)||'日時不明';
  g.day=state.moves[g.id]||g.original;g.time=p.date?.slice(11,19)||'--:--:--';
  g.stack=/stack|composite|合成/i.test(p.file);
  if(!prev||!p.camera||g.day!==prev.day||prev.seq===null||g.seq!==prev.seq+1||g.series!==prev.series||p.camera!==prev.p.camera||timeDiff(p,prev.p)>2000)flush();
  run.push(g);prev=g;lookup.set(g.id,g);
  if(!byDay.has(g.day))byDay.set(g.day,[]);let day=byDay.get(g.day);let last=day.at(-1);
  g.slot=last?last.slot+Number(!!(p.date&&last.p.date&&p.camera===last.p.camera&&wall(p)-wall(last.p)>7200000)):0;
  day.push(g)
 }
 flush();return {groups,byDay,lookup,duplicates,pairCount}
}
const corrections=Object.create(null);
const finite=x=>typeof x==='number'&&Number.isFinite(x),gps=p=>p&&finite(p.lat)&&finite(p.lon)&&Math.abs(p.lat)<=90&&Math.abs(p.lon)<=180;
function wall(p){if(!p.date)return null;let t=Date.parse(p.date+'Z');return Number.isFinite(t)?t+(corrections[p.camera]||0)*60000+(p.subsec?Number('0.'+p.subsec)*1000:0):null}
function instant(p){let w=wall(p);if(w===null||!p.offset)return null;let s=p.offset[0]==='-'?-1:1;return w-s*(Number(p.offset.slice(1,3))*60+Number(p.offset.slice(4,6)))*60000}
const localDay=p=>wall(p)===null?'日時不明':new Date(wall(p)).toISOString().slice(0,10);
function dist(a,b){let r=Math.PI/180, dlat=(b.lat-a.lat)*r,dlon=(b.lon-a.lon)*r,u=Math.sin(dlat/2)**2+Math.cos(a.lat*r)*Math.cos(b.lat*r)*Math.sin(dlon/2)**2;return 12742000*Math.asin(Math.sqrt(Math.min(1,u)))}
function timeDiff(a,b){const x=instant(a),y=instant(b);if(x!==null&&y!==null)return Math.abs(x-y);if(wall(a)!==null&&wall(b)!==null&&a.camera===b.camera&&!a.offset&&!b.offset)return Math.abs(wall(a)-wall(b));return Infinity}
const init=()=>({unpair:{},places:[{name:'こならの森',x:332,y:185,r:90,fav:true},{name:'みずき沢',x:510,y:305,r:67,fav:true},{name:'苔の丘',x:388,y:65,r:58,fav:false}],days:{},placesByGroup:{},placeSources:{},moves:{},obs:[],links:{},deny:{},exclude:{},corrected:{},selected:'',counter:0});
const candidates=Object.freeze([0,1,2,3,4,6,7,8,9,10,12,13,14].map(i=>'fixture-'+i));
function validateDemo(value){
 // Only the existing generated fixture IDs and a closed edit schema are accepted.
 const ok=(v)=>{if(!v)throw Error('invalid synthetic edit data')},obj=x=>x&&typeof x==='object'&&!Array.isArray(x),str=(x,n)=>typeof x==='string'&&x.length<=n,keys=(x,allowed)=>obj(x)&&Object.keys(x).every(k=>allowed.includes(k)),day=x=>str(x,30)&&/^(?:日時不明|\d{4}-\d\d-\d\d(?: · \d+)?)$/.test(x)&&(x==='日時不明'||calendarDay(x.slice(0,10))),int=(x,l,h)=>Number.isInteger(x)&&x>=l&&x<=h;
 ok(keys(value,Object.keys(init()))&&Object.keys(init()).filter(k=>k!=='placeSources').every(k=>own(value,k)));const s={...init(),...value};ok(Array.isArray(s.places)&&s.places.length<=10000&&s.places.every(p=>keys(p,['name','x','y','r','fav'])&&str(p.name,36)&&int(p.x,0,768)&&int(p.y,0,512)&&int(p.r,22,160)&&typeof p.fav==='boolean'));
 const loc=x=>x===null||int(x,-1,s.places.length-1),dateMap=(x,fn)=>obj(x)&&Object.entries(x).every(([k,v])=>day(k)&&fn(v));
 ok(dateMap(s.days,v=>keys(v,['place'])&&own(v,'place')&&loc(v.place)));
 const fixture=demo(),validUnpair=new Set(organize(fixture,init()).groups.filter(g=>g.items.length===2).map(g=>g.key));ok(obj(s.unpair)&&Object.entries(s.unpair).every(([k,v])=>validUnpair.has(k)&&v===true));
 const valid=new Set(organize(fixture,s).groups.map(g=>g.id)),map=(x,fn)=>obj(x)&&Object.entries(x).every(([k,v])=>valid.has(k)&&fn(v));
 ok(map(s.placesByGroup,loc)&&map(s.placeSources,v=>str(v,40))&&map(s.moves,day)&&map(s.corrected,day)&&map(s.exclude,v=>v===true));
 ok(Array.isArray(s.obs)&&s.obs.length<=valid.size);let ids=new Set(),members=new Set();
 for(let o of s.obs){ok(keys(o,['id','ids','name','count','note','species'])&&int(o.id,1,10000000)&&!ids.has(o.id)&&Array.isArray(o.ids)&&o.ids.length&&str(o.name,80)&&str(o.note,600)&&(o.count===null||int(o.count,1,99999))&&(o.species===null||str(o.species,100)));ids.add(o.id);for(let id of o.ids){ok(valid.has(id)&&!members.has(id)&&!s.exclude[id]);members.add(id)}}
 let bad=0;const linked=new Set();
 ok(obj(s.links)&&obj(s.deny));
 for(const [id,l] of Object.entries(s.links)){
  if(!valid.has(id)||!candidates.includes(l?.id)||linked.has(l?.id))bad++;
  linked.add(l?.id)
 }
 for(const [id,refs] of Object.entries(s.deny)){
  if(!valid.has(id)||!Array.isArray(refs)||!refs.length){bad++;continue}
  const used=new Set();
  for(const r of refs){
   if(!candidates.includes(r)||used.has(r)||s.links[id]?.id===r)bad++;
   used.add(r)
  }
 }
 if(bad)throw Error('links:'+bad);
 ok(map(s.links,l=>keys(l,['id','name','url','article','title','species','caseId','grade'])&&candidates.includes(l.id)&&str(l.name,80)&&!l.url&&!l.article&&Object.values(l).every(v=>v===null||str(v,300))));
 ok(map(s.deny,v=>Array.isArray(v)&&v.length<=16&&new Set(v).size===v.length&&v.every(id=>typeof id==='string'&&candidates.includes(id))));
 ok(int(s.counter,0,10000000)&&[...ids].every(id=>id<=s.counter)&&(s.selected===''||day(s.selected)));return s
}
return {init,candidates,validate:validateDemo,groups:s=>organize(demo(),s).lookup}
})();