'use strict';
const $=id=>document.getElementById(id), esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const OLDKEY='kinoko.photo.demo.1',KEY='kinoko.photo.demo.1.1',pics=[],refs=[],thumbs=new Map(),checks=new Set();
const init=()=>({unpair:{},places:[{name:'こならの森',x:332,y:185,r:90,fav:true},{name:'みずき沢',x:510,y:305,r:67,fav:true},{name:'苔の丘',x:388,y:65,r:58,fav:false}],days:{},placesByGroup:{},placeSources:{},moves:{},obs:[],links:{},deny:{},exclude:{},corrected:{},selected:'',counter:0});
let state=init(),isDemo=true,rows=[],db,current,selected,tab=0,filter='すべて',view='すべて',page=0,term='',oreg='',oplace='',oday='',opage=0,job=false,stop=false,stored=true,token=0,toastId,busy=false;
const nav=['探索日','発見記録','場所一覧','要確認','使い方ガイド'],fmt=d=>/^\d{4}-\d\d-\d\d/.test(d)?d.slice(0,10).replace(/-/g,'/')+(d.slice(10)||''):d;
const button=(label,act,arg='',cls='')=>'<button class="'+cls+'" data-a="'+act+'" data-v="'+esc(arg)+'">'+esc(label)+'</button>';
const badge=(s,c='')=>'<span class="flag '+c+'">'+esc(s)+'</span>';
const line=(a,b)=>'<div class="line">'+a+b+'</div>',small=t=>'<small>'+esc(t)+'</small>';
const photo=g=>g?g.items.find(p=>p.kind==='JPEG')||g.p:null;
function img(g,c=''){const p=photo(g);return '<img class="'+c+'" alt="'+esc(p?.file||'写真なし')+'" data-p="'+esc(p?.id)+'" src="'+(pics[p?.pic]||thumbs.get(p?.id)||placeholder)+'">'}
const placeholder='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200"><rect width="300" height="200" fill="#dce8df"/><text x="150" y="107" text-anchor="middle" fill="#526559" font-family="sans-serif">プレビューなし</text></svg>');
function flash(t){clearTimeout(toastId);$('toast').textContent=t;toastId=setTimeout(()=>$('toast').textContent='',3700)}
function modal(title,content,wide=false){let d=$('dialog');d.className=wide?'wide':'';d.innerHTML=line('<h2>'+esc(title)+'</h2>',button('×','close','','quiet big'))+content;if(!d.open)d.showModal();d.scrollTop=0;lazy(d)}
function closeDialog(){$('dialog').close();$('dialog').replaceChildren()}
function progress(s){$('status').textContent=s;if(s&&job)$('status').insertAdjacentHTML('beforeend',' '+button('中止','cancel','','small'))}
function save(){if(!isDemo||storageBlocked)return;state.selected=current;try{localStorage.setItem(KEY,JSON.stringify(state));stored=true}catch{stored=false;flash('保存できません。ブラウザの保存設定を確認してください')}}
function rebuild(){db=organize(rows,state);db.obs=new Map();for(let o of state.obs)for(let id of o.ids)db.obs.set(id,o);
 db.days=[...db.byDay.keys()].sort().reverse();if(!db.byDay.has(current))current=db.days[0];db.rows=new Map(rows.map(p=>[p.id,p]));}
const dayGroups=()=>db.byDay.get(current)||[], group=id=>db.lookup.get(id);
let timeMode='all',timeStart='00:00',timeEnd='23:59',placeQuery='',placeScope='',guideReturn=null;
const own=(o,k)=>Object.hasOwn(o,k);
function placeId(g){return !g?null:own(state.placesByGroup,g.id)?state.placesByGroup[g.id]:state.days[g.day]?.place??null}
function locationLabel(g){const id=placeId(g);return id===null?'場所未登録':id===-1?'場所不明（確認済み）':state.places[id]?.name||'場所未登録'}
function placeBasis(g){return own(state.placesByGroup,g.id)?state.placeSources?.[g.id]||'個別設定（旧版含む）':own(state.days,g.day)?'日単位':'未登録'}
function dayCounts(gs){const active=gs.filter(g=>!state.exclude[g.id]);return {total:active.length,known:active.filter(g=>placeId(g)>=0&&placeId(g)!==null).length,unknown:active.filter(g=>placeId(g)===-1).length,missing:active.filter(g=>placeId(g)===null).length}}
const normalize=s=>String(s??'').normalize('NFKC').toLowerCase().replace(/[ァ-ヶ]/g,c=>String.fromCharCode(c.charCodeAt(0)-96));
const matches=(s,q)=>normalize(s).includes(normalize(q).trim());
function resetTime(){timeMode='all';timeStart='00:00';timeEnd='23:59'}
function setTime(mode,start=timeStart,end=timeEnd){timeMode=mode;timeStart=start;timeEnd=end;checks.clear();page=0;render(true)}
function timeMatches(g){if(timeMode==='all')return true;let t=g.time.slice(0,5);return /^\d\d:\d\d$/.test(t)&&t>=(timeMode==='am'?'00:00':timeMode==='pm'?'12:00':timeStart)&&t<=(timeMode==='am'?'11:59':timeMode==='pm'?'23:59':timeEnd)}
function selectionIds(){let allowed=new Set(visible().map(g=>g.id));return [...checks].filter(id=>allowed.has(id))}
function searchInput(id,fn){let el=$(id);el.addEventListener('input',e=>{if(!e.isComposing)fn()});el.addEventListener('compositionend',fn)}

const place=g=>state.places[placeId(g)],dateAlert=g=>anomaly(g.original)&&!state.corrected[g.id];
function goDay(day,id){current=day;resetTime();view=state.exclude[id]?'除外':'すべて';checks.clear();tab=0;selected=id||dayGroups()[0]?.id;page=Math.max(0,Math.floor(visible().findIndex(g=>g.id===selected)/15));save();render(true)}
function change(msg){closeDialog();rebuild();checks.clear();save();render();if(msg)flash(msg)}
function render(reset=false){
 observer.disconnect();thumbQueue=[];
 const left=$('left')?.scrollTop||0,mid=reset?0:$('mid')?.scrollTop||0,right=$('right')?.scrollTop||0;
 $('nav').innerHTML=nav.map((x,i)=>button(x,'tab',i,i===tab?'on':'')).join('');
 $('mode').innerHTML=isDemo?'● 合成専用・実情報入力禁止'+small(stored&&!storageBlocked?'このPCに自動保存':'保存停止中')+(tab===0?small(checks.size+'組 選択中'):''):'一時閲覧'+small('保存なし・通信なし');
 $('app').className=tab?'other':'';$('app').innerHTML='<aside id="left"></aside><main id="mid"></main>'+(tab?'':'<section id="right"></section>');
 [explore,observations,places,review,guide][tab]();$('left').scrollTop=left;$('mid').scrollTop=mid;if($('right'))$('right').scrollTop=right;lazy($('app'))
}
function tabs(items,act,v){return '<div class="tabs">'+items.map(x=>button(x,act,x,x===v?'on':'')).join('')+'</div>'}
function dayList(){
 for(let img of $('dayList').querySelectorAll('img'))observer.unobserve(img);
 const days=db.days.filter(d=>(filter==='すべて'||(filter==='未登録'?dayCounts(db.byDay.get(d)).missing>0:db.byDay.get(d).some(dateAlert)))&&fmt(d).includes(term.replace(/-/g,'/')));
 $('dayList').innerHTML=days.slice(0,dayLimit).map((d,i)=>{
 let a=db.byDay.get(d),c=dayCounts(a),status=c.total===0?'対象なし':c.missing===0?'全組確認済み':c.missing===c.total?'全組未登録':'一部未登録';
 return (!i||days[i-1].slice(0,7)!==d.slice(0,7)?'<div class="year">'+esc(fmt(d).slice(0,7))+'</div>':'')+
 '<button class="day '+(d===current?'on':'')+'" data-a="day" data-v="'+esc(d)+'">'+img(a[0])+'<div>'+esc(fmt(d))+small(a.length+'組 · '+status)+small('未登録 '+c.missing+' / 不明 '+c.unknown)+'</div><span class="dot">'+(a.some(dateAlert)?'⚠':c.missing===0?'✓':c.missing===c.total?'○':'△')+'</span></button>'
 }).join('')+(days.length>dayLimit?button('さらに表示','more','','full'):'')+(days.length?'':'該当なし');lazy($('dayList'))
}
let dayLimit=50;
function visible(){return dayGroups().filter(g=>timeMatches(g)&&(view==='除外'?state.exclude[g.id]:!state.exclude[g.id]&&(view==='すべて'||view==='場所未登録'&&placeId(g)===null||view==='連写'&&(g.burst||g.stack)||view==='発見未登録'&&!db.obs.has(g.id)||view==='掲載候補'&&suggestions(g).length)))}
function explore(){
 $('left').innerHTML='<div class="pad">'+line('<h2>撮影日</h2>',badge(db.days.length+'日','gray'))+
 '<p class="muted">元写真 '+num(rows.length)+'枚　'+num(db.groups.length)+'組</p><input class="full v" placeholder="日付で検索　例 2026/10" id="daySearch" value="'+esc(term)+'">'+tabs(['すべて','未登録','日時注意'],'filter',filter)+'</div><div id="dayList"></div>';
 searchInput('daySearch',()=>{term=$('daySearch').value;dayList()});dayList();
 let a=dayGroups(),list=visible(),n=a.reduce((s,g)=>s+g.items.length,0),m=state.days[current],c=dayCounts(a);
 if(!a.length){$('mid').textContent='写真がありません';return}
 const allowed=new Set(list.map(g=>g.id));for(const id of checks)if(!allowed.has(id))checks.delete(id);
 page=Math.max(0,Math.min(page,Math.max(0,Math.ceil(list.length/15)-1)));let slice=list.slice(page*15,page*15+15);
 if(!slice.some(g=>g.id===selected))selected=slice[0]?.id;
 let mixed=new Set(a.map(locationLabel)).size>1,selectedCount=checks.size,excluded=view==='除外',hasDiscovery=selectionIds().some(id=>db.obs.has(id));
 let tb=(label,act,arg='',cls='',disabled=!selectedCount)=>button(label,act,arg,cls).replace('<button ',disabled?'<button disabled ':'<button ');
 let timeLabel=timeMode==='all'?'全時間':timeMode==='am'?'午前（00:00〜11:59）':timeMode==='pm'?'午後（12:00〜23:59）':timeStart+'〜'+timeEnd;
 let navigation=list.length?pager(page,list.length,15):'';
 $('mid').innerHTML=line('<h1>'+esc(fmt(current))+'</h1>',button('探索日全体の日付を修正','editDay','','small'))+
 '<div class="headnote">撮影 '+a[0].time.slice(0,5)+' – '+a.at(-1).time.slice(0,5)+'　元写真 <b>'+n+'</b>枚　撮影 <b>'+a.length+'</b>組　発見 <b>'+new Set(a.map(g=>db.obs.get(g.id)).filter(Boolean)).size+'</b>件</div>'+
 (a.some(dateAlert)?'<p class="warntext">⚠ 撮影日時を確認してください。元の日時・Exifは変更されません。</p>':'')+
 '<div class="notice">'+line('<div><strong>'+esc(mixed?'複数の探索場所':locationLabel(a[0]))+'</strong>'+small('場所登録 '+c.known+'組・不明確認 '+c.unknown+'組・未登録 '+c.missing+'組（除外を除く）')+'</div>',button(m?'日単位の場所を変更':'日単位の場所を登録','area','day','primary'))+'</div>'+
 '<div class="controlbox"><h3>絞り込み</h3>'+tabs(['すべて','場所未登録','発見未登録','連写','掲載候補','除外'],'view',view)+
 '<div class="toolbar timebar">'+button('全時間','time','all',timeMode==='all'?'on':'')+button('午前','time','am',timeMode==='am'?'on':'')+button('午後','time','pm',timeMode==='pm'?'on':'')+button('時間帯を指定','slot','',timeMode==='custom'?'on':'')+button('絞り込み解除','resetView','','quiet')+'</div>'+
 '<small id="filterState">'+esc(view+' / '+timeLabel)+'　該当 '+list.length+'組（'+slice.length+'組を表示）</small></div>'+
 '<div class="controlbox selectionbox"><div class="line"><h3>選択した写真への操作</h3><b id="selectionCount">'+selectedCount+'組 選択中</b></div>'+
 '<div class="toolbar"><label><input id="all" type="checkbox" '+(list.length&&list.every(g=>checks.has(g.id))?'checked':'')+(!list.length?' disabled':'')+'> 全選択（全ページ）</label>'+tb('表示ページを選択','pageSelect','','',!slice.length)+tb('選択解除','clear')+'</div>'+
 '<div class="toolbar">'+tb('選択写真の場所を変更','area','selection','',!selectedCount||excluded)+tb('発見記録を作成','observe','selection','',!selectedCount||excluded||hasDiscovery)+tb('既存の発見記録に追加','addObs','selection','',!selectedCount||excluded||hasDiscovery||!state.obs.length)+tb('日付移動','move')+tb(excluded?'除外した写真を戻す':'整理対象から除外','exclude','','',!selectedCount||hasDiscovery)+'</div></div>'+
 '<div id="topPager">'+navigation+'</div><div class="cards" id="photoCards">'+slice.map(card).join('')+'</div><div id="bottomPager">'+(list.length?navigation:'<div class="empty">対象の写真はありません</div>')+'</div>';
 $('all').onchange=e=>{for(let g of list)e.target.checked?checks.add(g.id):checks.delete(g.id);render()};
 for(let b of $('mid').querySelectorAll('[data-a=pageSelect]'))b.onclick=()=>{for(let g of slice)checks.add(g.id);render()};
 inspect()
}
function pager(page,n,k){let pages=Math.max(1,Math.ceil(n/k));return '<div class="page">'+button('‹ 前へ','page',-1,'small').replace('<button ',page?' <button ':'<button disabled ')+ '<span>'+ (page+1)+' / '+pages+' ページ　'+(n?page*k+1:0)+'–'+Math.min(n,(page+1)*k)+' / '+n+'件</span>'+button('次へ ›','page',1,'small').replace('<button ',page+1<pages?'<button ':'<button disabled ')+'</div>'}
function card(g){
 let o=db.obs.get(g.id),p=g.p,tag=g.items.length===2?'RAW + JPG':p.kind,basis=placeBasis(g),shortBasis=basis==='日単位'?'日':basis==='時間帯'?'時間':basis==='未登録'?'':basis.startsWith('個別')?'個別':basis==='日付移動で維持'?'移動':'選択';
 return '<div class="card '+(selected===g.id?'focus ':'')+(checks.has(g.id)?'chosen':'')+'" tabindex="0" role="button" data-a="select" data-v="'+g.id+'">'+img(g)+'<input type="checkbox" aria-label="選択 '+g.id+'" data-id="'+g.id+'" '+(checks.has(g.id)?'checked':'')+'><span class="tag">'+tag+'</span><div class="info">'+line('<b>'+g.time+'</b>',g.items.some(p=>p.dup)?badge('重複','warn'):o?badge('発見 #'+o.id):g.stack?badge('合成候補','warn'):g.burst?badge('連写','gray'):state.links[g.id]?badge('掲載紐づけ済'):suggestions(g).length?badge('掲載候補','warn'):'')+small(o?.name||p.file)+'<div class="loc clip '+(placeId(g)===null?'unregistered':'')+'" title="'+esc(locationLabel(g)+' / '+placeBasis(g))+'">'+esc(locationLabel(g))+(shortBasis?' <span class="locBasis">'+esc(shortBasis)+'</span>':'')+'</div></div></div>'
}
function inspect(){
 let g=group(selected),r=$('right');if(!g){r.innerHTML='<p class="empty">写真を選択してください</p>';return}
 let p=g.p,o=db.obs.get(g.id),loc=place(g),link=state.links[g.id],a=suggestions(g);
 r.innerHTML=line('<h2>写真の詳細</h2>',button('拡大 ↗','zoom','','quiet'))+'<div class="heroWrap" data-a="zoom">'+img(g,'hero')+'<span class="pill">'+g.items.length+'ファイル</span></div>'+
 '<h3 class="clip">'+esc(p.file)+'</h3>'+small((p.camera||'カメラ不明')+'　'+(p.date||'日時不明').replace('T',' '))+
 small('登録上の日付 '+fmt(g.day)+'・'+(state.corrected[g.id]?'確認済み':dateAlert(g)?'要確認':'未補正'))+(dateAlert(g)&&g.day!=='日時不明'?button('この日付が正しいことを確認しました','confirmDate','','small v'):'')+
 '<div class="btns">'+button('ファイル明細','files','','small')+(g.burst||g.stack?button('連写を選択','burst','','small'):'')+'</div>'+
 '<div class="block">'+line('<h3>発見記録</h3>',o?badge('発見登録済 #'+o.id):badge('発見未登録','gray'))+'<p class="wrap">'+esc(o?.name||'')+'</p>'+small(o?o.ids.length+'組・個体数 '+(o.count??'不明'):'')+button(o?'発見記録を編集':'発見記録を作成','observe',o?'edit':'one','primary full')+(o?'':button('既存の発見記録に追加','addObs','one','full v'))+'</div>'+
 '<div class="block">'+line('<h3>ブログ掲載</h3>',link?badge('紐づけ済み'):badge(a.length+'候補',a.length?'warn':'gray'))+'<p class="muted clip">'+esc(link?.name||a[0]?.name||'掲載未確認')+'</p>'+(link?small('掲載記事 '+(link.title||link.article||'合成見本')):'')+button('掲載写真を比較','match','','full')+'</div>'+
 '<div class="block">'+line('<h3>探索場所</h3>',button('個別の場所を変更','area','one','quiet'))+small(locationLabel(g))+small('登録根拠：'+placeBasis(g))+(loc?.r?'<canvas id="mini" width="768" height="512" class="mapview"></canvas>':'')+'</div>';
 if($('mini'))draw($('mini'),[loc]);lazy(r)
}
function changeSelection(id){if(!visible().some(g=>g.id===id))return;if(checks.has(id))checks.delete(id);else checks.add(id);render()}
function targets(scope){return scope==='day'?dayGroups().map(g=>g.id):scope==='one'?[selected].filter(id=>visible().some(g=>g.id===id)):selectionIds()}
function need(ids){if(!ids.length){flash('写真の左上にチェックを入れてください');return false}return true}
function pickSlot(){modal('時間帯で写真を絞り込む','<p>開始・終了を指定すると、一覧を絞り込みます。現在の選択は解除されます。撮影時刻による抽出です。</p><div class="split"><label>開始<input type="time" id="timeFrom" value="'+timeStart+'"></label><label>終了<input type="time" id="timeTo" value="'+timeEnd+'"></label></div>'+button('この時間帯で絞り込む','applyTime','','primary full'))}
function draw(c,areas){
 let ctx=c.getContext('2d');if(!draw.bg){let bg=canvas(768,512),b=bg.getContext('2d');for(let i=-2;i<2;i++)for(let j=-1;j<1;j++)b.drawImage(sampleCanvas(17,65536+i,65536+j,'topo'),384+i*256,256+j*256);draw.bg=bg}
 ctx.drawImage(draw.bg,0,0);for(let a of areas){if(!a?.r)continue;ctx.beginPath();ctx.arc(a.x,a.y,a.r,0,2*Math.PI);ctx.fillStyle='#257f5c36';ctx.fill();ctx.strokeStyle='#136446';ctx.lineWidth=4;ctx.stroke();ctx.font='bold 19px sans-serif';ctx.fillStyle='#164432';ctx.textAlign='center';ctx.strokeStyle='white';ctx.strokeText(a.name,a.x,a.y-a.r+22);ctx.fillText(a.name,a.x,a.y-a.r+22)}
}
let draft,scopeIds,scopeType;
function area(scope,edit=-1){
 scopeIds=scope==='new'||scope==='edit'?[]:targets(scope);scopeType=scope==='selection'&&timeMode!=='all'?'time':scope;
 if(scopeIds.length===0&&scope!=='new'&&scope!=='edit')return;
 draft=edit>=0?{...state.places[edit]}:{x:null,y:null,r:75,name:'',fav:true};
 modal(scope==='edit'?'探索場所を編集':scope==='new'?'探索場所を追加':'選択範囲の場所を設定　'+scopeIds.length+'組',
 '<div class="split"><div><canvas width="768" height="512" class="map" id="areaMap"></canvas>'+small('架空地図　クリックで範囲を移動。円の中心は発見地点ではありません。')+
 '<label>範囲の大きさ<input type="range" min="22" max="160" id="radius" value="'+draft.r+'"></label><label>場所の名称（架空名のみ）<input id="placeName" maxlength="36" autocomplete="off" value="'+esc(draft.name)+'" placeholder="例　きのこの森"></label><label><input type="checkbox" id="fav" '+(draft.fav?'checked':'')+'> お気に入りに追加</label>'+button(edit>=0?'場所を更新':scope==='new'?'場所を追加':'この範囲で登録','newPlace',edit,'primary full')+'</div><div><h3>登録済みの場所</h3><div class="stack">'+state.places.map((p,i)=>({p,i})).sort((a,b)=>Number(b.p.fav)-Number(a.p.fav)).map(({p,i})=>button((p.fav?'★ ':'')+p.name,scopeIds.length?'assign':'placeEdit',i)).join('')+'</div>'+(scopeIds.length?button('場所不明で登録','assign',-1,'full'):'')+(scope==='day'?'<label><input type="checkbox" id="overwrite"> 個別設定した場所も上書き</label>':'')+'<p class="muted">既存の場所を選ぶと、対象の写真に適用されます。日単位は全組（除外を含む）。個別設定はチェックしない限り維持します。実在の場所や座標は入力しないでください。</p></div></div>',true);
 const c=$('areaMap'),refresh=()=>draw(c,draft.x===null?[]:[draft]);refresh();
 c.onclick=e=>{let b=c.getBoundingClientRect();draft.x=Math.round((e.clientX-b.left)*768/b.width);draft.y=Math.round((e.clientY-b.top)*512/b.height);refresh()};
 $('fav').onchange=e=>{draft.fav=e.target.checked};$('radius').oninput=e=>{draft.r=+e.target.value;refresh()};$('placeName').oninput=e=>{draft.name=e.target.value.trim();refresh()}
}
function assign(i){
 if(scopeType==='day'){state.days[current]={place:i};if($('overwrite')?.checked)for(let id of scopeIds){delete state.placesByGroup[id];delete state.placeSources[id]}}
 else for(let id of scopeIds){state.placesByGroup[id]=i;state.placeSources[id]=scopeType==='time'?'時間帯':scopeType==='one'?'個別':'選択写真'}
 change('探索場所を登録しました')
}
function places(){
 $('left').innerHTML='<h2>探索場所</h2><p class="muted">架空地図・探索範囲</p>'+button('＋ 場所を追加','area','new','primary full')+'<label>場所名で検索<input id="placeSearch" value="'+esc(placeQuery)+'" placeholder="例：こなら"></label>'+button('検索解除','resetPlace','','full')+'<div id="placeList"></div>';
 function refresh(){placeQuery=$('placeSearch').value;let entries=state.places.map((p,i)=>({p,i})).filter(({p})=>matches(p.name,placeQuery));$('placeList').innerHTML=small(entries.length+'件')+'<div class="stack">'+entries.map(({p,i})=>button((p.fav?'★ ':'')+p.name,'placeEdit',i)).join('')+'</div>';
 let groups=db.groups.filter(g=>!state.exclude[g.id]),items=entries.map(({p,i})=>{let gs=groups.filter(g=>placeId(g)===i),obs=new Set(gs.map(g=>db.obs.get(g.id)).filter(Boolean));return '<div class="box">'+line('<h3>'+esc(p.name)+'</h3>',button('編集','placeEdit',i,'quiet'))+small('撮影 '+gs.length+'組 / '+new Set(gs.map(g=>g.day)).size+'探索日　発見 '+obs.size+'件')+button('撮影記録を見る','placePhotos',i,'small')+' '+button('発見 '+obs.size+'件を見る','seePlace',i,'small')+'</div>'});
 $('mid').innerHTML='<h1>場所・撮影記録・発見記録</h1><div class="split"><div><canvas class="map" width="768" height="512" id="allMap"></canvas>'+small('緑の円＝登録した探索範囲。撮影と発見の集計は右側。正確な発見地点のピンはありません。')+'</div><div>'+items.join('')+(!placeQuery?[-1,null].map(i=>{let gs=groups.filter(g=>placeId(g)===i);return '<div class="box">'+esc(i===-1?'場所不明（確認済み）':'場所未登録')+'　'+gs.length+'組 '+button('撮影記録を見る','placePhotos',i===null?'none':i,'small')+'</div>'}).join(''):'')+'</div></div><div id="placePhotos"></div>';
 draw($('allMap'),entries.map(x=>x.p));if(placeScope!=='')showPlacePhotos(placeScope)
 }
 searchInput('placeSearch',refresh);refresh()
}
function showPlacePhotos(v){placeScope=String(v);let id=v==='none'?null:+v,gs=db.groups.filter(g=>!state.exclude[g.id]&&placeId(g)===id),days=[...new Set(gs.map(g=>g.day))].sort().reverse();$('placePhotos').innerHTML='<h2>撮影記録・'+esc(id===null?'場所未登録':id===-1?'場所不明（確認済み）':state.places[id].name)+'</h2><p>'+gs.length+'組・'+days.length+'探索日</p>'+days.map(d=>{let a=gs.filter(g=>g.day===d);return '<div class="box">'+line(esc(fmt(d))+'　'+a.length+'組',button('探索日を開く','openPlaceDay',JSON.stringify([d,v]),'small'))+'<div class="miniShots">'+a.slice(0,4).map(g=>img(g)).join('')+'</div></div>'}).join('');lazy($('placePhotos'))}
