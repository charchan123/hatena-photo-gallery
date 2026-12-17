'use strict';
const $=id=>document.getElementById(id),D=JSON.parse($('demo-data').textContent),clone=x=>JSON.parse(JSON.stringify(x));
const el=(t,txt,cl)=>{let n=document.createElement(t);if(txt!=null)n.textContent=txt;if(cl)n.className=cl;return n},btn=(txt,fn,cl)=>{let n=el('button',txt,cl);n.onclick=fn;return n};
const key='kinoko.preview593.synthetic.v1',validNames=['ベニテングタケ','タマゴタケ','ムラサキヤマドリタケ'];
const labels={F:'F · 手動登録（本人確認）',A:'A · Exif GPS',B:'B · GPSログから推定',C:'C · 近い写真から推定',D:'D · 地域情報のみ',E:'E · 位置不明'};
let scenario='standard',captureGroups=[],observations=[],groupSeq=0,obsSeq=0;const categories=['キノコ','野鳥','その他の生物','風景・探索場所','その他','未分類'];const groupTypes=['連写候補（用途未確認）','フォーカスブラケット候補','被写界深度合成用連写','通常連写','合成完成写真','別角度','未分類'];let mode='demo',photos=new Map(),sessions=[],excluded=new Set(),corrections={},seq=0,activePage='history',current=null,selected=null,checked=new Set(),candidates=false,hpage=0,ppage=0,spage=0,speciesSelected=null,dialogAction=null;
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
function calcPosition(p,group){
 if(gps(p.manual))return {type:'F',lat:p.manual.lat,lon:p.manual.lon,why:'本人が位置を確認して手動登録。Exifの元位置は変更しません。'};
 if(gps(p))return {type:'A',lat:p.lat,lon:p.lon,why:'写真に記録された緯度経度。精度は不明な場合があります。'};
 if(mode==='demo'&&scenario==='standard'){let b=trackCandidate(p,D.track);if(b)return b}
 // Group-local candidate search, never across unaligned clocks. Nearby Exif samples disagree => no candidate.
 let best=null,delta=90001,other=null;
 for(const q of group){if(!gps(q)||q.id===p.id)continue;let d=timeDiff(p,q);if(d<=90000){if(d<delta){other=best;best=q;delta=d}else if(!other||d<timeDiff(p,other))other=q}}
 if(best&&(!other||dist(best,other)<=150))return {type:'C',lat:best.lat,lon:best.lon,why:'90秒以内のGPS付き写真から推定。未確認の候補。'};
 if(p.region)return {type:'D',why:'地域名のみ。座標は生成しません。'};
 return {type:'E',why:'位置不明。座標は生成しません。'}
}
function makeSession(ids){let ps=ids.map(id=>photos.get(id)).filter(Boolean),day=localDay(ps[0]),regs=[...new Set(ps.map(p=>p.region).filter(Boolean))];return {id:'s'+(++seq),kind:'photo',ids:[...ids],day,name:day==='日時不明'?'日時不明の写真':'探索 '+day.slice(5).replace('-','/'),region:regs.length===1?regs[0]:'地域未設定',memo:'',favorite:false}}
function groupIds(ids){
 let dated=ids.map(id=>photos.get(id)).filter(Boolean).sort((a,b)=>(wall(a)??Infinity)-(wall(b)??Infinity)||a.id.localeCompare(b.id)),out=[],g=[],last=null,lastGPS=null,lastRegion='';
 for(const p of dated){let t=wall(p),split=!g.length||localDay(p)!==localDay(last)||((t!==null&&wall(last)!==null)&&t-wall(last)>7200000)||(gps(p)&&lastGPS&&dist(lastGPS,p)>3000)||(p.region&&lastRegion&&p.region!==lastRegion);
   if(split){if(g.length)out.push(makeSession(g));g=[];lastGPS=null;lastRegion=''}
   g.push(p.id);last=p;if(gps(p))lastGPS=p;if(p.region)lastRegion=p.region;
 }
 if(g.length)out.push(makeSession(g));return out
}
function demoGPS(){return {id:'demo-gps-record',kind:'gps',ids:[],day:'2025-10-01',name:'合成GPS・秋の散策',region:'架空・高原',memo:'記録済みGPS探索の表示例。実測ではありません。',favorite:false,track:[{lat:1.01,lon:2.012},{lat:1.0105,lon:2.0124},{lat:1.0107,lon:2.0132},{lat:1.0111,lon:2.0135}],duration:960,distance:250}}
function standardPhotos(){return D.photos.map(p=>({...clone(p),category:(p.names||[]).length?'キノコ':'未分類',role:'元写真'}))}
function noGPSPhotos(){
 let result=[],base={kind:'RAW',camera:'模擬カメラ A',offset:'+09:00',lat:null,lon:null,alt:null,category:'キノコ',role:'元写真',names:['ベニテングタケ'],candidate:'',thumbKey:0,region:'架空・森の小径',article:'模擬記事「森のキノコ観察」',posted:'2025-10-15',series:'synthetic-stack'};
 for(let i=0;i<30;i++)result.push({...base,id:'nogps-'+String(i+1).padStart(3,'0'),date:'2025-10-12T09:00:'+String(Math.floor(i/5)).padStart(2,'0'),subsec:String((i%5)*2),sequence:100+i,series_hint:true});
 result.push({...base,id:'nogps-031',kind:'JPEG',role:'合成完成写真',date:'2025-10-12T09:05:00',series:null,sequence:null});
 result.push({...base,id:'nogps-032',kind:'JPEG',category:'野鳥',names:[],thumbKey:null,article:'',posted:null,date:'2025-10-12T09:08:00',series:null});
 result.push({...base,id:'nogps-033',kind:'JPEG',category:'風景・探索場所',names:[],thumbKey:null,article:'',posted:null,date:'2025-10-12T09:10:00',series:null});
 result.push({...base,id:'nogps-034',kind:'JPEG',names:['タマゴタケ'],thumbKey:1,region:'架空・沢の森',article:'模擬記事「沢の森」',posted:'2025-11-01',date:'2025-10-12T09:25:00',series:null});
 result.push({...base,id:'nogps-035',kind:'JPEG',category:'未分類',names:[],candidate:'未同定',thumbKey:3,region:'架空・沢の森',article:'',posted:null,date:'2025-10-12T09:30:00',series:null});
 result.push({...base,id:'nogps-036',kind:'JPEG',category:'その他',names:[],thumbKey:null,region:'',article:'',posted:null,date:'2025-10-13T10:00:00',series:null});
 result.push({...base,id:'nogps-037',kind:'JPEG',date:'2025-10-12T09:00:00',subsec:'0',sequence:100});
 return result
}
function dataset(){return scenario==='noGPS'?noGPSPhotos():standardPhotos()}
function storageKey(){return scenario==='noGPS'?key+'.nogps':key}
function seedModel(){
 captureGroups=[];observations=[];groupSeq=0;obsSeq=0;
 if(scenario==='noGPS'){
   captureGroups.push({id:'g'+(++groupSeq),type:'被写界深度合成用連写',ids:[...photos.keys()].slice(0,30),confirmed:true});
   observations.push({id:'o'+(++obsSeq),ids:[...photos.keys()].slice(0,31).concat('nogps-037'),names:['ベニテングタケ']},{id:'o'+(++obsSeq),ids:['nogps-034'],names:['タマゴタケ']})
 }else for(let p of photos.values())if(p.category==='キノコ'&&(p.names||[]).length)observations.push({id:'o'+(++obsSeq),ids:[p.id],names:[...p.names]})
}
function defaults(which='standard'){scenario=which;mode='demo';photos=new Map(dataset().map(p=>[p.id,p]));excluded=new Set();seq=0;corrections={};sessions=[...groupIds([...photos.keys()]),...(scenario==='standard'?[demoGPS()]:[])];seedModel()}
function switchScenario(which){if(mode==='private'&&!confirm('非公開の一時データを破棄しますか？'))return;defaults(which);restore();hpage=0;show('history')}
function activeObs(s=null){let set=s?new Set(s.ids):null;return observations.filter(o=>o.ids.some(id=>!excluded.has(id)&&photos.get(id)?.category==='キノコ'&&(!set||set.has(id))))}
function confirmedNames(s=null){return [...new Set(activeObs(s).flatMap(o=>o.names))]}
function obsFor(p){return observations.filter(o=>o.ids.includes(p.id)&&p.category==='キノコ')}
function confirmedPhotoNames(p){return [...new Set(obsFor(p).flatMap(o=>o.names))]}
function counts(s=null){let ps=s?bySession(s):[...photos.values()].filter(p=>!excluded.has(p.id)),ids=new Set(ps.map(p=>p.id));let pairs=new Map();for(let p of ps)if(p.series&&Number.isInteger(p.sequence)&&p.role!=='合成完成写真'){let k=p.camera+'|'+p.series+'|'+p.sequence;if(!pairs.has(k))pairs.set(k,new Set());pairs.get(k).add(p.kind)}return {rawPairs:[...pairs.values()].filter(x=>x.has('RAW')&&x.has('JPEG')).length,groups:captureGroups.filter(g=>g.ids.some(id=>ids.has(id))).length,completed:ps.filter(p=>p.role==='合成完成写真').length,observations:activeObs(s).length,points:new Set(ps.filter(p=>p.category==='キノコ'&&obsFor(p).length&&(gps(p.manual)||gps(p))).map(p=>{let q=gps(p.manual)?p.manual:p;return q.lat.toFixed(6)+','+q.lon.toFixed(6)})).size}}
function maybeGroups(newIds){
 let pools=new Map();for(let id of newIds){let p=photos.get(id);if(p.series&&Number.isInteger(p.sequence)&&wall(p)!==null){let k=p.camera+'|'+p.series;if(!pools.has(k))pools.set(k,[]);pools.get(k).push(p)}}
 for(let arr of pools.values()){arr.sort((a,b)=>a.sequence-b.sequence);let g=[];function flush(){if(new Set(g.map(p=>p.sequence)).size>=3)captureGroups.push({id:'g'+(++groupSeq),type:g.some(p=>p.focus_hint)?'フォーカスブラケット候補':'連写候補（用途未確認）',ids:g.map(p=>p.id),confirmed:false});g=[]}
 for(let p of arr){let a=g[g.length-1];if(a&&((p.sequence!==a.sequence+1&&!(p.sequence===a.sequence&&p.kind!==a.kind))||timeDiff(p,a)>2000||localDay(p)!==localDay(a)))flush();g.push(p)}flush()}
}
function reimportDemo(){if(mode!=='demo'){if(!confirm('非公開の一時データを破棄しますか？'))return;defaults();restore();}else{let added=[];for(let p of dataset())if(!photos.has(p.id)){photos.set(p.id,clone(p));added.push(p.id)}let used=new Set(sessions.flatMap(s=>s.ids));for(let p of photos.values())if(!used.has(p.id)&&!excluded.has(p.id)&&!added.includes(p.id))added.push(p.id);sessions.push(...groupIds(added));$('historyStatus').textContent='再取込：追加 '+added.length+' 枚。登録済みは重複しません。'}show('history')}
function storageSafe(){return mode==='demo'}
function save(){if(!storageSafe()){alert('非公開データは保存できません。');return false}try{let data={v:1,sessions:sessions.filter(s=>s.kind==='photo').map(({id,ids,day,name,region,memo,favorite})=>({id,ids,day,name,region,memo,favorite})),excluded:[...excluded],corrections,annotations:[...photos.values()].map(p=>({id:p.id,names:p.names||[],candidate:p.candidate||'',category:p.category,role:p.role,region:p.region,article:p.article,posted:p.posted,manual:p.manual||null})),captureGroups,observations,gpsFavorite:!!sessions.find(s=>s.kind==='gps')?.favorite};localStorage.setItem(storageKey(),JSON.stringify(data));$('historyStatus').textContent='合成履歴をこのブラウザに保存しました。';return true}catch{ $('historyStatus').textContent='保存できません。このブラウザの保存制限を確認してください。';return false}}
function restore(){try{let raw=localStorage.getItem(storageKey());if(!raw)return false;let d=JSON.parse(raw);if(d.v!==1||!Array.isArray(d.sessions)||!Array.isArray(d.excluded)||!Array.isArray(d.annotations))return false;
 let seen=new Set(),rest=[];for(let s of d.sessions){if(!Array.isArray(s.ids)||!s.ids.length||s.ids.some(id=>!photos.has(id)||seen.has(id)))throw Error();s.ids.forEach(id=>seen.add(id));rest.push({id:'s'+(++seq),kind:'photo',ids:[...s.ids],day:String(s.day).slice(0,10),name:String(s.name).slice(0,80),region:String(s.region).slice(0,80),memo:String(s.memo).slice(0,500),favorite:!!s.favorite})}
 let ex=new Set(d.excluded.filter(id=>photos.has(id)&&!seen.has(id)));if(seen.size+ex.size!==photos.size)throw Error();
 for(const p of d.annotations){if(photos.has(p.id)&&Array.isArray(p.names)){let q=photos.get(p.id);q.names=p.names.filter(n=>typeof n==='string').slice(0,8).map(n=>n.slice(0,50));q.candidate=String(p.candidate||'').slice(0,80);if(categories.includes(p.category))q.category=p.category;if(['元写真','合成完成写真'].includes(p.role))q.role=p.role;q.region=String(p.region||q.region||'').slice(0,80);q.article=String(p.article||q.article||'').slice(0,120);q.posted=String(p.posted||q.posted||'').slice(0,10);if(gps(p.manual))q.manual={lat:p.manual.lat,lon:p.manual.lon}}}
 corrections={};for(const [c,v] of Object.entries(d.corrections||{}))if([...photos.values()].some(p=>p.camera===c)&&Number.isInteger(v)&&Math.abs(v)<=720)corrections[c]=v;
 let g=demoGPS();g.favorite=!!d.gpsFavorite;sessions=[...rest,...(scenario==='standard'?[g]:[])];excluded=ex;
 if(Array.isArray(d.captureGroups)){captureGroups=[];let used=new Set();for(let x of d.captureGroups){if(!Array.isArray(x.ids)||!groupTypes.includes(x.type))continue;let ids=[...new Set(x.ids)].filter(id=>photos.has(id)&&!used.has(id));ids.forEach(id=>used.add(id));if(ids.length)captureGroups.push({id:'g'+(++groupSeq),ids,type:x.type,confirmed:!!x.confirmed})}}
 if(Array.isArray(d.observations)){observations=[];for(let x of d.observations){if(!Array.isArray(x.ids)||!Array.isArray(x.names))continue;let ids=[...new Set(x.ids)].filter(id=>photos.has(id)),ns=x.names.filter(n=>typeof n==='string'&&n.trim()).slice(0,8).map(n=>n.slice(0,50));if(ids.length&&ns.length)observations.push({id:'o'+(++obsSeq),ids,names:ns})}}
 return true
 }catch{return false}}
const bySession=s=>s.ids.map(id=>photos.get(id)).filter(Boolean);
function groupPos(s){let ps=bySession(s),out=[]; // bound candidate scanning to time-near window using sorted timestamp batches
 let certain=ps.filter(gps),sorted=certain.slice().sort((a,b)=>(instant(a)??Infinity)-(instant(b)??Infinity)),unknownByCamera=new Map();
 for(let p of certain)if(instant(p)===null&&!p.offset&&wall(p)!==null){if(!unknownByCamera.has(p.camera))unknownByCamera.set(p.camera,[]);unknownByCamera.get(p.camera).push(p)}
 for(let list of unknownByCamera.values())list.sort((a,b)=>wall(a)-wall(b));
 function near(list,t,fn){if(t===null)return [];let a=0,b=list.length;while(a<b){let m=(a+b)>>1;if((fn(list[m])??Infinity)<t-90000)a=m+1;else b=m}let result=[];for(let i=a;i<list.length&&i<a+200;i++){let w=fn(list[i]);if(w===null||w>t+90000)break;result.push(list[i])}return result}
 for(let p of ps){let cand=gps(p)?[]:instant(p)!==null?near(sorted,instant(p),instant):!p.offset?near(unknownByCamera.get(p.camera)||[],wall(p),wall):[];let pos=calcPosition(p,cand);if(pos.type==='E'&&s.region&&s.region!=='地域未設定')pos={type:'D',why:'探索の確認済み地域名のみ。座標は生成しません。'};out.push({p,pos})}return out
}
function source(p){let s=sessions.find(s=>s.ids.includes(p.id));return s?calcPosition(p,bySession(s)):{type:'E',why:'未分類'}}
function thumb(p,cl){if(mode==='demo'&&p&&Number.isInteger(p.thumbKey)&&D.thumbnails[p.thumbKey]){let im=el('img',null,cl);im.src=D.thumbnails[p.thumbKey];im.alt='合成キノコ画像';im.loading='lazy';return im}return el('div','写真なし','thumb-placeholder'+(cl?' '+cl:''))}
function options(id,values,all='すべて'){let sel=$(id),prev=sel.value;sel.replaceChildren();if(all!==null){let o=el('option',all);o.value='';sel.append(o)}for(let x of values){let [val,label]=Array.isArray(x)?x:[x,x];let o=el('option',label);o.value=val;sel.append(o)}if([...sel.options].some(o=>o.value===prev))sel.value=prev}
const months=Array.from({length:12},(_,i)=>[String(i+1).padStart(2,'0'),(i+1)+'月']);
function names(ps){return [...new Set(ps.filter(p=>p.category==='キノコ').flatMap(p=>confirmedPhotoNames(p)))]}
function sessionNames(s){return confirmedNames(s)}
function setMode(){ $('mode').textContent=mode==='demo'?(scenario==='noGPS'?'合成・GPSなし':'合成データ'):'非公開・一時表示';$('mode').classList.toggle('private',mode!=='demo');$('save').disabled=mode!=='demo';$('reimport').textContent=mode==='demo'?'合成写真を再取込':'合成データへ戻る'}
function show(page){activePage=page;for(let n of ['history','detail','speciesPage','importPage','guidePage'])$(n).hidden=n!==page;
 for(const [id,p] of [['navHistory','history'],['navSpecies','speciesPage'],['navImport','importPage'],['navGuide','guidePage']])$(id).setAttribute('aria-current',String(page===p||(page==='detail'&&p==='history')));
 setMode();$('noGpsDemo').textContent=scenario==='noGPS'?'GPSあり試作':'GPSなし試作';if(page==='history')renderHistory();if(page==='detail')renderDetail();if(page==='speciesPage')renderSpecies();if(page==='importPage')renderImport();if(page==='guidePage')renderGuide();window.scrollTo(0,0)}
function pager(id,total,page,size,fn){let root=$(id);root.replaceChildren();let n=Math.max(1,Math.ceil(total/size));if(n<=1)return;let back=btn('前へ',()=>fn(page-1)),next=btn('次へ',()=>fn(page+1));back.disabled=page===0;next.disabled=page>=n-1;root.append(back,el('span',(page+1)+' / '+n,'muted'),next)}
function renderHistory(){
 let years=[...new Set(sessions.map(s=>s.day.slice(0,4)).filter(y=>/^\d{4}$/.test(y)))].sort().reverse();options('year',years);options('month',months);
 $('totalHist').textContent=sessions.length;$('totalPhotos').textContent=sessions.reduce((sum,s)=>sum+s.ids.length,0);let c=counts();$('totalObs').textContent=c.observations;$('totalNames').textContent=confirmedNames().length;$('otherCounts').textContent=' ・元写真 '+(Number($('totalPhotos').textContent)-c.completed)+' ・RAW/JPEG候補 '+c.rawPairs+' ・撮影グループ '+c.groups+' ・完成写真 '+c.completed+' ・発見地点 '+c.points;
 let year=$('year').value,month=$('month').value,region=$('region').value.trim(),name=$('nameFilter').value.trim(),type=$('type').value;
 let list=sessions.filter(s=>(!year||s.day.startsWith(year))&&(!month||s.day.slice(5,7)===month)&&(!region||(s.region+' '+s.name).includes(region))&&(!name||sessionNames(s).some(n=>n.includes(name)))&&(!type||(type==='favorite'?s.favorite:s.kind===type))).sort((a,b)=>(b.day==='日時不明'?'':b.day).localeCompare(a.day==='日時不明'?'':a.day,'en'));
 hpage=Math.min(hpage,Math.max(0,Math.ceil(list.length/12)-1));$('listCount').textContent=list.length+' 件の探索';let root=$('cards');root.replaceChildren();
 for(let s of list.slice(hpage*12,hpage*12+12)){
   let card=el('article',null,'card'),ps=bySession(s),im=thumb(ps[0],'cover');if(!ps.length){im=el('div','GPS記録','cover thumb-placeholder');im.style.width='100%';im.style.height='100%'}else if(im.tagName!=='IMG'){im.style.width='100%';im.style.height='100%'}
   let info=el('div',null,'info'),meta=el('div',null,'meta');meta.append(el('span',s.kind==='gps'?'GPS記録（合成）':'写真復元','pill '+(s.kind==='gps'?'gps':'')),el('small',s.day));info.append(meta,el('h3',s.region==='地域未設定'?s.name:s.region),el('p',s.name+' · '+s.ids.length+'枚・観察 '+activeObs(s).length+'件・'+sessionNames(s).length+'種'),el('p',s.memo||sessionNames(s).join('、')||'未同定・確認待ち','muted'),btn('詳細を見る →',()=>openSession(s.id),'open'));
   card.append(im,info,btn(s.favorite?'★':'☆',()=>{s.favorite=!s.favorite;renderHistory()},'fav'));card.lastChild.setAttribute('aria-label','お気に入り切り替え');root.append(card)
 }
 if(!list.length)root.append(el('div','該当する探索がありません。絞り込みを変更してください。','empty'));
 pager('histPager',list.length,hpage,12,n=>{hpage=n;renderHistory()})
}
function openSession(id){current=sessions.find(s=>s.id===id);if(!current)return;selected=null;checked.clear();ppage=0;candidates=false;show('detail')}
function selectPhoto(id){selected=id;let idx=bySession(current).findIndex(p=>p.id===id);if(idx>=0)ppage=Math.floor(idx/30);renderDetail();let r=document.querySelector('.photo-row.selected');if(r){let list=$('photoList');list.scrollTop+=r.getBoundingClientRect().top-list.getBoundingClientRect().top-20}$('photoDetail').scrollIntoView({block:'nearest'})}
let mapModels=new Map();
function drawMap(canvas,points,track=[],selectedId=null,click=null){
 if(canvas.hidden||!canvas.getBoundingClientRect().width)return;let rect=canvas.getBoundingClientRect(),w=Math.max(1,rect.width),h=Math.max(1,rect.height),dpr=Math.min(1.5,window.devicePixelRatio||1);canvas.width=w*dpr;canvas.height=h*dpr;let ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);ctx.fillStyle='#ebf0e6';ctx.fillRect(0,0,w,h);
 ctx.strokeStyle='#d7e1d4';ctx.lineWidth=1;for(let x=28;x<w;x+=36){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,h);ctx.stroke()}for(let y=28;y<h;y+=36){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke()}
 ctx.fillStyle='#42624a';ctx.font='bold 13px sans-serif';ctx.fillText('N ↑',12,20);
 let all=[...points.map(o=>o.pos),...track].filter(gps);
 if(!all.length){ctx.font='14px sans-serif';ctx.textAlign='center';ctx.fillText('座標が確認できる写真はありません',w/2,h/2);mapModels.set(canvas,{hit:[],click});return}
 const center=all[0],cos=Math.max(.01,Math.cos(center.lat*Math.PI/180)),xy=p=>[(p.lon-center.lon)*111195*cos,-(p.lat-center.lat)*111195];let minX=Infinity,maxX=-Infinity,minY=Infinity,maxY=-Infinity;
 for(let p of all){let [x,y]=xy(p);minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y)}
 let k=Math.min((w-58)/Math.max(60,maxX-minX),(h-96)/Math.max(60,maxY-minY)),project=p=>{let [x,y]=xy(p);return [w/2+(x-(minX+maxX)/2)*k,h/2-14+(y-(minY+maxY)/2)*k]};
 if(track.length>1){ctx.strokeStyle='#4e826c';ctx.lineWidth=4;ctx.lineCap='round';ctx.beginPath();track.forEach((p,i)=>{let [x,y]=project(p);i?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.stroke()}
 const buckets=new Map();let capped=points.slice(0,500);if(selectedId&&!capped.some(o=>o.p.id===selectedId)){let q=points.find(o=>o.p.id===selectedId);if(q)capped.push(q)}
 for(let o of capped){let [x,y]=project(o.pos),hash=Math.round(x/23)+','+Math.round(y/23);if(!buckets.has(hash))buckets.set(hash,{x,y,items:[]});buckets.get(hash).items.push(o)}
 let hit=[];for(let b of buckets.values()){let isSel=b.items.some(x=>x.p.id===selectedId),o=b.items[0],candidate=b.items.every(x=>['B','C'].includes(x.pos.type)),manual=b.items.some(x=>x.pos.type==='F');ctx.beginPath();ctx.arc(b.x,b.y,isSel?13:10,0,Math.PI*2);ctx.fillStyle=candidate?'#fff4dc':isSel||manual?'#21658c':'#285744';ctx.fill();ctx.lineWidth=isSel?3:2;ctx.strokeStyle=candidate?'#b17b30':'#fff';ctx.stroke();if(b.items.length>1){ctx.fillStyle=candidate?'#915721':'#fff';ctx.font='bold 10px sans-serif';ctx.textAlign='center';ctx.fillText(String(b.items.length),b.x,b.y+3)}hit.push(b)}
 ctx.textAlign='left';let ideal=65/k,base=10**Math.floor(Math.log10(ideal)),unit=(ideal/base>=5?5:ideal/base>=2?2:1)*base;let sx=14,sy=h-16;ctx.fillStyle='#eaf1e6';ctx.fillRect(sx-4,sy-22,Math.min(w-20,unit*k+8),29);ctx.strokeStyle='#365c43';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(sx,sy);ctx.lineTo(sx+unit*k,sy);ctx.stroke();ctx.fillStyle='#365c43';ctx.font='12px sans-serif';ctx.fillText((unit>=1000?unit/1000+' km':Number(unit.toPrecision(3))+' m')+' 概算',sx,sy-5);mapModels.set(canvas,{hit,click,selectedId})
}
for(let canvas of [$('map'),$('speciesMap')])canvas.addEventListener('click',e=>{let m=mapModels.get(canvas);if(!m||!m.click)return;let r=canvas.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top,b=m.hit.map(b=>[Math.hypot(x-b.x,y-b.y),b]).sort((a,b)=>a[0]-b[0])[0];if(b&&b[0]<23){let a=b[1].items,i=a.findIndex(o=>o.p.id===m.selectedId);m.click(a[(i+1)%a.length].p.id)}})
function showPhoto(p,pos){
 let root=$('photoDetail');root.replaceChildren();if(!p){root.append(el('h3','写真を選択'),el('p','ピンまたは写真一覧を押すと詳細を表示します。','muted'));return}
 root.append(el('h3','撮影写真'));let f=el('div',null,'focus'),info=el('div');info.append(el('small',(p.category||'未分類')+' / '+(p.role||'元写真')+(p.subsec?' / サブ秒 '+p.subsec:'')),el('strong',(p.names||[]).join('、')||p.candidate||p.category||'未同定'),el('p',p.date?p.date.replace('T',' ')+(p.offset?' '+p.offset:'（時差不明）'):'撮影日時不明'),el('p','標高 '+(finite(p.alt)?Math.round(p.alt)+' m':'未取得')),el('small',p.camera||'機種不明'),el('p',labels[pos.type], 'pill '+(pos.type==='A'?'':'candidate')),el('p',pos.why,'muted'));
 f.append(thumb(p),info);root.append(f);if(p.article)root.append(el('p','記事：'+p.article+' ／ 投稿日 '+(p.posted||'不明')+'（撮影日とは別）','muted'));
 if(pos.type==='B'||pos.type==='C')root.append(el('p','推定候補です。確認済みのExif位置と区別し、発見マップには採用しません。','notice'));
 let a=el('div',null,'actions');a.append(btn('分類・名前・記事を編集',()=>editPhoto(p),'linklike'),btn('手動位置登録',()=>manualPoint(p),'linklike'));if(gps(pos))a.append(btn('地図で確認',()=> $('map').scrollIntoView({block:'center'}),'linklike'));
 if(mode==='demo'&&confirmedPhotoNames(p).length)a.append(btn('図鑑（オフライン）',()=>guideDialog(confirmedPhotoNames(p)[0]),'linklike'));
 if(mode==='demo'&&p.article)a.append(btn('模擬ブログ記事',()=>infoDialog('模擬記事',p.article+'。写真の関連候補を確認する例です。外部記事・位置情報は使用していません。'),'linklike'));
 if(mode==='demo'&&p.research)a.append(btn('不明キノコ研究室',()=>infoDialog('不明キノコ研究室（模擬）',p.research+'。未同定を維持し、候補名の承認を待ちます。'),'linklike'));
 root.append(a)
}
function renderDetail(){
 if(!current||!sessions.includes(current)){show('history');return}
 let s=current,ps=bySession(s),positions=groupPos(s),count=positions.filter(o=>o.pos.type==='A').length;
 $('detailTitle').textContent=s.name;$('detailMeta').textContent=s.day+' ｜ '+s.region+' ｜ '+ps.length+'枚・観察 '+activeObs(s).length+'件・'+sessionNames(s).length+'種';
 $('detailFav').textContent=s.favorite?'★ お気に入り':'☆ お気に入り';$('detailFav').setAttribute('aria-pressed',String(s.favorite));
 $('trackNotice').textContent=s.kind==='photo'?'写真から復元した探索です。歩行経路・累積移動距離・探索時間は不明です。':'合成GPS記録の例：経路・移動距離 '+s.distance+'m・探索時間 '+s.duration/60+'分。実測ではありません。';
 $('photosTitle').textContent='写真一覧 '+ps.length+'枚';$('showCandidates').setAttribute('aria-pressed',String(candidates));$('mapInfo').textContent=count+' 枚のExif位置・手動 '+positions.filter(o=>o.pos.type==='F').length+(positions.length>500?'（表示上限500）':'');$('editHint').textContent=s.memo||'チェックで複数写真を選択できます。観察件数は写真枚数と別管理。';renderGroupInfo(s);
 for(let id of ['editSession','photoAdd','split','exclude','merge','captureGroup','observeGroup'])$(id).disabled=s.kind==='gps';$('split').disabled=s.kind==='gps'||!checked.size||checked.size===ps.length;$('exclude').disabled=s.kind==='gps'||!checked.size;
 let points=positions.filter(o=>gps(o.pos)&&(['A','F'].includes(o.pos.type)||candidates));drawMap($('map'),points,s.track||[],selected,selectPhoto);
 let found=positions.find(o=>o.p.id===selected);showPhoto(found?.p,found?.pos);
 let root=$('photoList');root.replaceChildren();ppage=Math.min(ppage,Math.max(0,Math.ceil(ps.length/30)-1));
 for(let {p,pos} of positions.slice(ppage*30,ppage*30+30)){let row=el('div',null,'photo-row'+(p.id===selected?' selected':'')),check=el('input');check.type='checkbox';check.checked=checked.has(p.id);check.setAttribute('aria-label','写真を選択');check.onchange=()=>{check.checked?checked.add(p.id):checked.delete(p.id);$('split').disabled=!checked.size||checked.size===ps.length;$('exclude').disabled=!checked.size};
 let open=btn('',()=>selectPhoto(p.id));open.append(el('strong',(p.names||[]).join('、')||p.candidate||p.category||'未同定'),el('small',(p.date?p.date.slice(11,16):'日時不明')+' ・ '+(finite(p.alt)?Math.round(p.alt)+'m':'標高不明')),el('span',labels[pos.type],'pill '+(pos.type==='A'?'':'candidate')));row.append(check,thumb(p),open);root.append(row)}
 if(!ps.length)root.append(el('p','写真のないGPS記録です。','empty'));
 pager('photoPager',ps.length,ppage,30,n=>{ppage=n;renderDetail()})
}
function modal(title,body,action,label='確定'){ $('dialogTitle').textContent=title;$('dialogBody').replaceChildren(body);dialogAction=action;$('dialogOk').textContent=label;$('dialogCancel').hidden=!action;$('dialog').showModal()}
function infoDialog(title,content){modal(title,el('p',content),null,'閉じる')}
$('dialogCancel').onclick=()=>$('dialog').close();$('dialogOk').onclick=()=>{if(!dialogAction||dialogAction()!==false)$('dialog').close()};
function field(parent,label,value,max=80,type='input'){let l=el('label',label),i=el(type);i.value=value||'';i.maxLength=max;l.append(i);parent.append(l);return i}
function editSession(){let f=el('div',null,'form'),name=field(f,'探索名',current.name),region=field(f,'探索場所名',current.region),memo=field(f,'探索メモ',current.memo,500,'textarea');memo.parentElement.className='full';modal('探索履歴の編集',f,()=>{if(!name.value.trim())return false;current.name=name.value.trim();current.region=region.value.trim()||'地域未設定';current.memo=memo.value.trim();renderDetail()})}
function editPhoto(p){
 let f=el('div',null,'form'),n=field(f,'種名候補（読点区切り）',(p.names||[]).join('、'),200),c=field(f,'未確定候補・メモ',p.candidate||'',80),r=field(f,'確認した地域名',p.region||'',80),a=field(f,'照合済み記事名（候補はメモへ）',p.article||'',120),post=field(f,'記事投稿日（撮影日とは別）',p.posted||'',10);
 function select(label,values,value){let l=el('label',label),i=el('select');for(let v of values){let o=el('option',v);o.value=v;i.append(o)}i.value=value;l.append(i);f.append(l);return i}
 let cat=select('写真の分類',categories,p.category||'未分類'),role=select('写真の役割',['元写真','合成完成写真'],p.role||'元写真');modal('写真の分類・情報を確認',f,()=>{p.names=[...new Set(n.value.split(/[、,，]/).map(x=>x.trim()).filter(Boolean))].slice(0,8).map(n=>n.slice(0,50));p.candidate=c.value.trim();p.region=r.value.trim();p.article=a.value.trim();p.posted=/^\d{4}-\d{2}-\d{2}$/.test(post.value)?post.value:'';p.category=cat.value;p.role=role.value;renderDetail()})
}
function manualPoint(p){
 let f=el('div',null,'form');f.append(el('p','本人が地図などで確認した緯度経度だけを入力してください。地域名しか不明な写真には登録しないでください。合成試作は架空の範囲（緯度0.5～1.5・経度1.5～2.5）のみ。','notice'));f.firstChild.className='notice full';
 let a=field(f,'緯度（不明なら空欄）',p.manual?.lat===undefined?'':String(p.manual.lat)),b=field(f,'経度（不明なら空欄）',p.manual?.lon===undefined?'':String(p.manual.lon));
 modal('手動発見地点（F）',f,()=>{if(!a.value.trim()&&!b.value.trim()){delete p.manual;renderDetail();return}let q={lat:Number(a.value),lon:Number(b.value)};if(!a.value.trim()||!b.value.trim()||!gps(q)){alert('有効な緯度・経度の両方を入力してください。');return false}if(mode==='demo'&&(q.lat<.5||q.lat>1.5||q.lon<1.5||q.lon>2.5)){alert('合成試作は架空の緯度0.5〜1.5・経度1.5〜2.5の範囲だけを使用します。実位置を入力しないでください。');return false}p.manual=q;renderDetail()})
}
function renderGroupInfo(s){
 let root=$('groupInfo'),ids=new Set(s.ids),groups=captureGroups.filter(g=>g.ids.some(id=>ids.has(id))),obs=activeObs(s);root.hidden=s.kind==='gps';root.replaceChildren();
 if(root.hidden)return;
 root.append(el('strong','観察 '+obs.length+' 件 / 撮影グループ '+groups.length+' 組'),el('p','写真をチェックし、撮影グループまたは観察を登録します。別々のIDで管理します。'));
 for(let g of groups.slice(0,12)){let b=btn(g.type+' · '+g.ids.length+'枚'+(g.confirmed?'（確認済み）':'（候補）'),()=>{checked=new Set(g.ids.filter(id=>ids.has(id)));renderDetail()},'linklike');root.append(b)}
 for(let o of obs.slice(0,12)){root.append(btn('観察 '+o.names.join('、')+' · '+o.ids.length+'枚',()=>{checked=new Set(o.ids.filter(id=>ids.has(id)));renderDetail()},'linklike'))}
}
function editCaptureGroup(){
 if(!checked.size){infoDialog('撮影グループ','まとめる素材写真をチェックしてください。グループの候補ボタンで一括選択できます。');return}
 let f=el('div',null,'form'),l=el('label','撮影グループの種類'),sel=el('select');for(let t of groupTypes){let o=el('option',t);o.value=t;sel.append(o)}l.append(sel);f.append(l);f.append(el('p',checked.size+'枚を新しいグループに登録。既存グループから選択分を分離します。観察件数と元写真は変更しません。','muted'));modal('撮影グループの確認',f,()=>{let ids=[...checked];for(let g of captureGroups)g.ids=g.ids.filter(id=>!checked.has(id));captureGroups=captureGroups.filter(g=>g.ids.length);captureGroups.push({id:'g'+(++groupSeq),ids,type:sel.value,confirmed:true});checked.clear();renderDetail()})
}
function registerObservation(){
 let ids=[...checked].filter(id=>photos.get(id)?.category==='キノコ');if(!ids.length){infoDialog('観察登録','分類をキノコに確認した写真をチェックしてください。野鳥・風景・未分類は観察件数に加えません。');return}
 let f=el('div',null,'form'),n=field(f,'確認したキノコ名（読点区切り）',[...new Set(ids.flatMap(id=>photos.get(id).names||[]))].join('、'),200);n.parentElement.className='full';f.append(el('p',ids.length+'枚を1件の観察として登録します。以前の観察から選択写真だけを移し、撮影グループは変更しません。','muted'));modal('観察記録の確認',f,()=>{let ns=[...new Set(n.value.split(/[、,，]/).map(x=>x.trim()).filter(Boolean))].slice(0,8);if(!ns.length)return false;let set=new Set(ids);for(let o of observations)o.ids=o.ids.filter(id=>!set.has(id));observations=observations.filter(o=>o.ids.length);observations.push({id:'o'+(++obsSeq),ids,names:ns});checked.clear();renderDetail()})
}
function splitSelected(){if(!checked.size||checked.size===current.ids.length)return;let ids=current.ids.filter(id=>checked.has(id));current.ids=current.ids.filter(id=>!checked.has(id));let s=makeSession(ids);s.name=current.name+'（分割）';s.region=current.region;sessions.push(s);checked.clear();selected=null;renderDetail()}
function excludeSelected(){if(!checked.size||!confirm('選択した写真を履歴から除外しますか？元写真は変更しません。'))return;for(let id of checked)excluded.add(id);current.ids=current.ids.filter(id=>!checked.has(id));if(!current.ids.length)sessions=sessions.filter(s=>s!==current);checked.clear();selected=null;renderDetail()}
function mergeSessions(){let others=sessions.filter(s=>s.kind==='photo'&&s!==current),f=el('div',null,'form'),l=el('label','統合する探索'),select=el('select');for(let s of others){let o=el('option',s.day+' '+s.name+'（'+s.ids.length+'枚）');o.value=s.id;select.append(o)}l.className='full';l.append(select);f.append(l);if(!others.length){infoDialog('探索を統合','統合できる他の写真復元履歴がありません。');return}modal('探索を統合',f,()=>{let s=others.find(s=>s.id===select.value);if(!s)return false;current.ids=[...new Set([...current.ids,...s.ids])];current.day=[current.day,s.day].sort()[0];if(s.memo)current.memo=[current.memo,s.memo].filter(Boolean).join(' / ').slice(0,500);sessions=sessions.filter(a=>a!==s);renderDetail()})}
function addPhotos(){let sourceList=sessions.filter(s=>s.kind==='photo'&&s!==current),f=el('div'),select=el('select');let ex=el('option','除外した写真');ex.value='excluded';select.append(ex);for(let s of sourceList){let o=el('option',s.day+' '+s.name);o.value=s.id;select.append(o)}let list=el('div',null,'photo-list'),picked=new Set();f.append(select,list);
 function fill(){list.replaceChildren();picked.clear();let ids=select.value==='excluded'?[...excluded]:sourceList.find(s=>s.id===select.value)?.ids||[];for(let id of ids.slice(0,300)){let p=photos.get(id),l=el('label',null,'inline'),c=el('input');c.type='checkbox';c.onchange=()=>c.checked?picked.add(id):picked.delete(id);l.append(c,el('span',(p.date||'日時不明')+' '+((p.names||[]).join('、')||'未同定')));list.append(l)}if(!ids.length)list.append(el('p','写真がありません。'));if(ids.length>300)list.append(el('small','一度に先頭300件を表示します。'))}select.onchange=fill;fill();
 modal('写真を追加・移動',f,()=>{if(!picked.size)return false;for(let id of picked){excluded.delete(id);for(let s of sessions)if(s!==current)s.ids=s.ids.filter(p=>p!==id);if(!current.ids.includes(id))current.ids.push(id)}sessions=sessions.filter(s=>s.kind==='gps'||s.ids.length);renderDetail()})}
function renderSpecies(){
 let n=confirmedNames().sort();options('speciesSelect',n,'すべての種');options('speciesYear',[...new Set([...photos.values()].map(p=>localDay(p).slice(0,4)).filter(y=>/^\d{4}$/.test(y)))].sort().reverse());options('speciesMonth',months);
 let cards=$('speciesButtons');cards.replaceChildren();for(let name of n.slice(0,6)){let p=[...photos.values()].find(p=>(p.names||[]).includes(name)),b=btn('',()=>{$('speciesSelect').value=name;spage=0;speciesSelected=null;renderSpecies()});b.append(thumb(p),el('span',name));cards.append(b)}
 let selectedName=$('speciesSelect').value,yr=$('speciesYear').value,mo=$('speciesMonth').value,season=$('season').value,band=$('band').value,reg=$('speciesRegion').value.trim();
 let rows=[];for(let s of sessions)if(s.kind==='photo')for(let p of bySession(s)){let day=localDay(p),m=Number(day.slice(5,7));if(!confirmedPhotoNames(p).length||selectedName&&!confirmedPhotoNames(p).includes(selectedName)||yr&&!day.startsWith(yr)||mo&&day.slice(5,7)!==mo||season&&!season.split(',').map(Number).includes(m)||reg&&!(s.region+' '+(p.region||'')).includes(reg))continue;if(band==='unknown'&&finite(p.alt)||band!==''&&band!=='unknown'&&(!finite(p.alt)||(band==='0'?p.alt>=500:band==='500'?p.alt<500||p.alt>=1000:p.alt<1000)))continue;rows.push({p,s,pos:gps(p.manual)?{type:'F',lat:p.manual.lat,lon:p.manual.lon}:gps(p)?{type:'A',lat:p.lat,lon:p.lon}:{type:'E'}})}
 let pts=rows.filter(o=>gps(o.pos));let seenObs=new Set(rows.flatMap(o=>obsFor(o.p).map(o=>o.id)));$('speciesTitle').textContent=(selectedName||'全登録種')+' の撮影地点';$('speciesInfo').textContent=rows.length+'枚・観察 '+seenObs.size+'件・位置 '+pts.length+'枚（重なるピンは写真枚数）'+(pts.length>500?' / 表示上限500':'');
 drawMap($('speciesMap'),pts,[],speciesSelected,id=>{speciesSelected=id;let i=rows.findIndex(o=>o.p.id===id);spage=Math.floor(i/30);renderSpecies()});
 let root=$('speciesResults');root.replaceChildren();spage=Math.min(spage,Math.max(0,Math.ceil(rows.length/30)-1));for(let {p,s,pos} of rows.slice(spage*30,spage*30+30)){let row=el('div',null,'photo-row'+(p.id===speciesSelected?' selected':''));row.style.gridTemplateColumns='72px 1fr';let b=btn('',()=>{speciesSelected=p.id;renderSpecies()});b.append(el('strong',(p.names||[]).join('、')),el('small',localDay(p)+'・'+s.region),el('small',gps(pos)?labels[pos.type]:'位置未確定・不明'));row.append(thumb(p),b);let link=btn('探索履歴へ →',()=>{openSession(s.id);selectPhoto(p.id)},'linklike');link.style.gridColumn='1/-1';row.append(link);root.append(row)}
 if(!rows.length)root.append(el('div','該当する発見記録がありません。','empty'));pager('speciesPager',rows.length,spage,30,n=>{spage=n;renderSpecies()})
}
function guideDialog(name){let p=el('div');p.append(el('p',name+'：この試作はオフライン照合用の種名の例です。食用判断、種の自動同定は行いません。'));if(mode==='demo'&&['ベニテングタケ','タマゴタケ'].includes(name)){let a=el('a','公開図鑑を開く（オンライン）','guide-link');a.href='https://charchan123.github.io/hatena-photo-gallery/'+encodeURIComponent(name)+'.html#guide-view';a.target='_blank';a.rel='noopener noreferrer';a.onclick=e=>{if(!confirm('公開ページを開きます。閲覧種名とIPが外部に伝わります。位置情報は含めません。'))e.preventDefault()};p.append(a)}else{p.append(el('p','公開ページは未照合のため、外部リンクは表示しません。','muted'))}modal('キノコ図鑑',p,null,'閉じる')}
function renderGuide(){let root=$('guideList');root.replaceChildren();for(let name of validNames){let p=D.photos.find(p=>(p.names||[]).includes(name)),card=el('div',null,'panel');let im=thumb(p);im.style.width='100%';im.style.height='100px';im.style.objectFit='cover';card.append(im,el('h3',name),btn('発見マップで確認',()=>{show('speciesPage');$('speciesSelect').value=name;renderSpecies()}),btn('図鑑',()=>guideDialog(name)));root.append(card)}}
function renderImport(){options('cameraSelect',[...new Set([...photos.values()].map(p=>p.camera))],null);$('clockOffset').value=corrections[$('cameraSelect').value]||0;let root=$('excludedList');root.replaceChildren();root.append(el('p',excluded.size+' 枚を除外中','muted'));if(excluded.size)root.append(btn('除外写真を新しい履歴に戻す',()=>{let g=groupIds([...excluded]);excluded.clear();sessions.push(...g);renderImport()}))}
function sanitize(p){
 if(!p||typeof p!=='object'||typeof p.id!=='string'||!/^[0-9a-f]{64}$/.test(p.id))throw Error('invalid');
 let date=typeof p.date==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$/.test(p.date)&&Number.isFinite(Date.parse(p.date+'Z'))&&new Date(Date.parse(p.date+'Z')).toISOString().slice(0,19)===p.date?p.date:null;
 let offset=typeof p.offset==='string'&&/^[+-](?:0\d|1[0-4]):[0-5]\d$/.test(p.offset)&&!(p.offset.slice(1,3)==='14'&&p.offset.slice(4)!=='00')?p.offset:null;
 return {id:p.id,date,offset,lat:gps(p)?p.lat:null,lon:gps(p)?p.lon:null,alt:finite(p.alt)&&Math.abs(p.alt)<=20000?p.alt:null,camera:String(p.camera||'不明').slice(0,60),kind:p.kind==='RAW'?'RAW':'JPEG',region:'',names:[],candidate:'未同定',category:'未分類',role:'元写真',subsec:typeof p.subsec==='string'&&/^\d{1,9}$/.test(p.subsec)?p.subsec:null,series:typeof p.series==='string'&&/^[0-9a-f]{64}$/.test(p.series)?p.series:null,sequence:Number.isSafeInteger(p.sequence)&&p.sequence>=0?p.sequence:null,series_hint:!!p.series_hint,focus_hint:!!p.focus_hint}
}
async function importPrivate(file){
 if(!file||!$('confirmPrivate').checked)return;
 if(/Android|iPhone|iPad|Mobile/i.test(navigator.userAgent)){$('importStatus').textContent='スマートフォンでは非公開データを読み込めません。PCを使用してください。';$('privateFile').value='';return}
 if(file.size>15*1024*1024){$('importStatus').textContent='15MB以下の復元用ファイルを選択してください。';return}
 try{let d=JSON.parse(await file.text());if(d.schema!=='kinoko-photo-review-v1'||d.synthetic!==false||!Array.isArray(d.photos)||d.photos.length>20000)throw Error();let rows=d.photos.map(sanitize);if(mode==='private'&&new Set([...photos.keys(),...rows.map(p=>p.id)]).size>20000)throw Error();
 if(mode==='demo'){mode='private';photos=new Map();sessions=[];excluded.clear();seq=0;corrections={};captureGroups=[];observations=[];groupSeq=0;obsSeq=0}
 let added=[];for(let p of rows)if(!photos.has(p.id)){photos.set(p.id,p);added.push(p.id)}sessions.push(...groupIds(added));maybeGroups(added);$('importStatus').textContent='一時取り込み：追加 '+added.length+'件。保存されません。';$('privateFile').value='';hpage=0;show('history');$('historyStatus').textContent='非公開・メモリのみ：追加 '+added.length+'件。再読込や終了で破棄されます。';return added.length
 }catch{$('importStatus').textContent='対象形式ではないか、読み込めませんでした。';$('privateFile').value=''}
}
function rebuild(){let c=$('cameraSelect').value,v=Number($('clockOffset').value);if(!c||!Number.isInteger(v)||Math.abs(v)>720){alert('補正分を–720～720の整数で入力してください。');return}if(!confirm('撮影時刻の補正を使って再分類します。履歴名・メモ・手動統合/分割は失われます。よろしいですか？'))return;corrections[c]=v;sessions=[...groupIds([...photos.keys()].filter(id=>!excluded.has(id))),...sessions.filter(s=>s.kind==='gps')];hpage=0;show('history')}
$('navHistory').onclick=()=>show('history');$('navSpecies').onclick=()=>show('speciesPage');$('navImport').onclick=()=>show('importPage');$('navGuide').onclick=()=>show('guidePage');$('back').onclick=()=>show('history');$('save').onclick=save;$('reimport').onclick=reimportDemo;$('demoAgain').onclick=reimportDemo;$('demoReset').onclick=()=>{if(confirm('合成履歴の編集と保存内容を初期化します。非公開の一時データがあれば破棄しますか？')){try{localStorage.removeItem(storageKey())}catch{}defaults(scenario);show('history')}};
$('confirmPrivate').onchange=()=>{$('privateFile').disabled=!$('confirmPrivate').checked};$('privateFile').onchange=e=>importPrivate(e.target.files[0]);$('discardPrivate').onclick=()=>{defaults();restore();$('confirmPrivate').checked=false;$('privateFile').disabled=true;show('history')};$('rebuild').onclick=rebuild;$('noGpsDemo').onclick=()=>switchScenario(scenario==='standard'?'noGPS':'standard');$('noGpsImport').onclick=()=>switchScenario('noGPS');$('captureGroup').onclick=editCaptureGroup;$('observeGroup').onclick=registerObservation;$('cameraSelect').onchange=()=>{$('clockOffset').value=corrections[$('cameraSelect').value]||0};
$('detailFav').onclick=()=>{current.favorite=!current.favorite;renderDetail()};$('editSession').onclick=editSession;$('split').onclick=splitSelected;$('exclude').onclick=excludeSelected;$('merge').onclick=mergeSessions;$('photoAdd').onclick=addPhotos;$('showCandidates').onclick=()=>{candidates=!candidates;renderDetail()};
for(let id of ['year','month','region','nameFilter','type'])$(id).addEventListener('input',()=>{hpage=0;renderHistory()});
for(let id of ['speciesSelect','speciesYear','speciesMonth','season','band','speciesRegion'])$(id).addEventListener('input',()=>{spage=0;speciesSelected=null;renderSpecies()});
let timer;window.addEventListener('resize',()=>{clearTimeout(timer);timer=setTimeout(()=>{if(activePage==='detail')renderDetail();if(activePage==='speciesPage')renderSpecies()},120)});
defaults();restore();show('history');
