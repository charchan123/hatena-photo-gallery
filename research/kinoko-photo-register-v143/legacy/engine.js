'use strict';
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
const validOffset=s=>/^[+-](?:(?:0\d|1[0-3]):[0-5]\d|14:00)$/.test(String(s))?String(s):null;
const digits=s=>/^\d{1,9}$/.test(String(s))?String(s):null;
function parseDate(raw,zone,fraction){
 const empty=v=>v===undefined||v===null||v==='';
 const bad=s=>({issue:'要確認・'+s});
 if(empty(raw))return {issue:'日時未取得'};
 if(typeof raw!=='string')return bad('型を判定できません');
 const m=/^(\d{4})([:/-])(\d\d)\2(\d\d)[ T](\d\d:\d\d:\d\d)(?:\.(\d{1,9}))?(Z|[+-]\d\d:\d\d)?$/.exec(raw);
 if(!m)return bad('形式または余分な文字');
 const date=m[1]+'-'+m[3]+'-'+m[4]+'T'+m[5],v=Date.parse(date+'Z');
 if(m[1]==='0000'||!Number.isFinite(v)||new Date(v).toISOString().slice(0,19)!==date)return bad('暦日または時刻');
 const offset=s=>s==='Z'?'+00:00':typeof s==='string'?validOffset(s):null;
 if(m[7]&&!offset(m[7])||!empty(zone)&&(!offset(zone)||m[7]&&offset(zone)!==offset(m[7])))return bad('時差不正・不一致');
 if(!empty(fraction)&&(!['number','string'].includes(typeof fraction)||!digits(fraction)||m[6]&&String(fraction)!==m[6]))return bad('秒未満の不一致');
 return {date,subsec:digits(fraction)||m[6],offset:offset(zone)||offset(m[7])}
}
function csv(s){
 let rows=[],r=[],v='',quote=false;
 for(let i=0;i<=s.length;i++){let c=s[i]??'\n';
 if(c==='"'){if(quote&&s[i+1]==='"'){v+='"';i++}else quote=!quote}
 else if(!quote&&(c===','||c==='\n')){r.push(v.trim());v='';if(c==='\n'){if(r.some(Boolean))rows.push(r);r=[]}}
 else v+=c}
 if(quote)throw Error('CSVの引用符に誤りがあります');
 let head=rows.shift()||[];return rows.map(row=>Object.fromEntries(head.map((k,i)=>[k,row[i]])))
}
function manifest(s){
 s=s.replace(/^\uFEFF/,'').trim();let a=/^[\[{]/.test(s)?JSON.parse(s):csv(s);a=Array.isArray(a)?a:a.photos;
 if(!Array.isArray(a)||a.length>100000)throw Error('写真ごとの明細が必要です（最大10万件）');
 const out=[];
 for(let row of a){
  if(!row||typeof row!=='object')continue;
  let r=Object.fromEntries(Object.entries(row).map(([k,v])=>[k.split(':').pop().toLowerCase(),v]));
  let path=String(r.sourcefile||r.filename||r.file||'').replaceAll('\\','/'),file=path.split('/').pop();
  if(!file&&r.id&&['RAW','JPEG'].includes(r.kind)){
    file=String(r.series||r.id)+'_'+(r.sequence??r.id)+(r.kind==='JPEG'?'.jpg':'.rw2');path=file
  }
  if(!JPEG.test(file)&&!RAW.test(file))continue;
  let dt=parseDate(r.datetimeoriginal??r.date??r.createdate,r.offsettimeoriginal??r.offset,r.subsectimeoriginal??r.subsec),sha=String(r.sha256||r.filesha256||r.hash||r.id||'').toLowerCase();
  out.push({file,path,kind:JPEG.test(file)?'JPEG':'RAW',...dt,camera:String(r.model||r.camera||''),focus:!!(r.focus_hint||r.focusbracket),sha:/^[a-f0-9]{64}$/.test(sha)?sha:null})
 }
 if(!out.length)throw Error('集計表だけでは復元できません。写真別JSONまたはCSVを選択してください。');return out
}
// Preview 3 grouping: same camera, sequence, day and <=2s. All proposals reversible.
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
// Read only JPEG APP1 and TIFF metadata, never the GPS directory.
async function header(file){
 let b=new DataView(await file.slice(0,524288).arrayBuffer()),t=0;
 try{
 if(b.getUint16(0)===0xffd8){let i=2;while(i+10<b.byteLength){let tag=b.getUint16(i),n=b.getUint16(i+2);if(tag===0xffe1&&b.getUint32(i+4)===0x45786966){t=i+10;break}if(n<2||tag===0xffda)break;i+=2+n}}
 let le=b.getUint16(t)===0x4949;if(!le&&b.getUint16(t)!==0x4d4d)return {};
 let u=x=>b.getUint16(x,le),l=x=>b.getUint32(x,le),tags={};
 function scan(i,sub){let count=Math.min(1000,u(i));for(let j=0;j<count;j++){let o=i+2+12*j,k=u(o),n=l(o+4);
 if(k===34665&&!sub)scan(t+l(o+8),true);
 if([272,36867,36881,37521].includes(k)&&u(o+2)===2&&n>0&&n<200)tags[k]=new TextDecoder().decode(new Uint8Array(b.buffer,n<=4?o+8:t+l(o+8),n)).replace(/\0+$/,'').trim()
 }}
 scan(t+l(t+4),false);return {...parseDate(tags[36867],tags[36881],tags[37521]),camera:tags[272]||''}
 }catch{return {issue:'要確認・Exif判定不能'}}
}
async function hash(file){if(file.size>128*1024*1024)return null;
 return [...new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer()))].map(x=>x.toString(16).padStart(2,'0')).join('')}
function canvas(w,h){let c=document.createElement('canvas');c.width=w;c.height=h;return c}
async function bitmap(f,size=900){if(!f||f.size>64*1024*1024)throw Error('画像サイズ超過');
 const h=new DataView(await f.slice(0,262144).arrayBuffer());let pixels=0;
 if(h.getUint16(0)===0xffd8)for(let i=2;i+10<h.byteLength;){let k=h.getUint16(i),n=h.getUint16(i+2);if([0xffc0,0xffc1,0xffc2].includes(k)){pixels=h.getUint16(i+5)*h.getUint16(i+7);break}if(n<2)break;i+=n+2}
 if(!pixels||pixels>80000000)throw Error('JPEGを確認できません');return createImageBitmap(f,{resizeWidth:size,resizeQuality:'high'})
}
// Browser port of Preview 3 match_images.py (dHash / low-frequency DCT pHash).
const cos=Array.from({length:8},(_,u)=>Array.from({length:32},(_,x)=>Math.cos((2*x+1)*u*Math.PI/64)));
function signature(image,crop=0){
 function gray(w,h){let c=canvas(w,h),ctx=c.getContext('2d'),x=image.width*crop,y=image.height*crop;ctx.imageSmoothingQuality='high';ctx.drawImage(image,x,y,image.width-2*x,image.height-2*y,0,0,w,h);let a=ctx.getImageData(0,0,w,h).data;return Array.from({length:w*h},(_,i)=>a[4*i]*.299+a[4*i+1]*.587+a[4*i+2]*.114)}
 let d=gray(9,8),p=gray(32,32),lo=[],bits=[];
 for(let y=0;y<8;y++)for(let x=0;x<8;x++)bits.push(d[y*9+x]>d[y*9+x+1]);
 let rows=cos.map(c=>Array.from({length:32},(_,y)=>c.reduce((a,b,x)=>a+b*p[y*32+x],0)));
 for(let v of cos)for(let u of rows)lo.push(v.reduce((a,b,y)=>a+b*u[y],0));
 lo.shift();let med=lo.slice().sort((a,b)=>a-b)[31];return bits.concat(lo.map(x=>x>med))
}
function compare(q,b){
 if(q.sha&&q.sha===b.sha)return {grade:'完全一致',score:0};
 let best=129;
 for(let a of q.fps||[])for(let c of (b.fps||[]).slice(0,1)){
 let d=0,p=0;for(let i=0;i<64;i++)d+=a[i]!==c[i];for(let i=64;i<127;i++)p+=a[i]!==c[i];if(d<=18&&p<=18)best=Math.min(best,d+p)}
 return {grade:best<=15?'有力候補':best<=32?'類似・要確認':'不一致',score:best}
}
async function fingerprint(f){let b=await bitmap(f,420);try{return {sha:await hash(f),fps:[0,.05,.1,.15].map(c=>signature(b,c))}}finally{b.close()}}

