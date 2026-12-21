'use strict';
const $=id=>document.getElementById(id), esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const KEY='kinoko.photo.demo.1',pics=[],refs=[],thumbs=new Map(),checks=new Set();
const init=()=>({unpair:{},places:[{name:'こならの森',x:332,y:185,r:90,fav:true},{name:'みずき沢',x:510,y:305,r:67,fav:true},{name:'苔の丘',x:388,y:65,r:58,fav:false}],days:{},placesByGroup:{},moves:{},obs:[],links:{},deny:{},exclude:{},corrected:{},selected:'',counter:0});
let state=init(),isDemo=true,rows=[],db,current,selected,tab=0,filter='すべて',view='すべて',page=0,term='',oreg='',oplace='',oday='',opage=0,job=false,stop=false,stored=true,token=0,toastId,busy=false;
const nav=['探索日','観察記録','場所一覧','要確認'],fmt=d=>/^\d{4}-\d\d-\d\d/.test(d)?d.slice(0,10).replace(/-/g,'/')+(d.slice(10)||''):d;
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
function save(){if(!isDemo)return;state.selected=current;try{localStorage.setItem(KEY,JSON.stringify(state));stored=true}catch{stored=false;flash('保存できません。ブラウザの保存設定を確認してください')}}
function rebuild(){db=organize(rows,state);db.obs=new Map();for(let o of state.obs)for(let id of o.ids)db.obs.set(id,o);
 db.days=[...db.byDay.keys()].sort().reverse();if(!db.byDay.has(current))current=db.days[0];db.rows=new Map(rows.map(p=>[p.id,p]));}
const dayGroups=()=>db.byDay.get(current)||[], group=id=>db.lookup.get(id);
function placeId(g){return state.placesByGroup[g.id]??state.days[g.day]?.place??-1}
const place=g=>state.places[placeId(g)],dateAlert=g=>anomaly(g.original)&&!state.corrected[g.id];
function goDay(day,id){current=day;view=state.exclude[id]?'除外':'すべて';checks.clear();tab=0;selected=id||dayGroups()[0]?.id;page=Math.max(0,Math.floor(visible().findIndex(g=>g.id===selected)/15));save();render(true)}
function change(msg){closeDialog();rebuild();checks.clear();save();render();if(msg)flash(msg)}
function render(reset=false){
 observer.disconnect();thumbQueue=[];
 const left=$('left')?.scrollTop||0,mid=reset?0:$('mid')?.scrollTop||0;
 $('nav').innerHTML=nav.map((x,i)=>button(x,'tab',i,i===tab?'on':'')).join('');
 $('mode').innerHTML=isDemo?'● 合成専用・実情報入力禁止'+small(stored?'このPCに自動保存':'保存停止中'):'一時閲覧'+small('保存なし・通信なし');
 $('app').className=tab?'other':'';$('app').innerHTML='<aside id="left"></aside><main id="mid"></main>'+(tab?'':'<section id="right"></section>');
 [explore,observations,places,review][tab]();$('left').scrollTop=left;$('mid').scrollTop=mid;lazy($('app'))
}
function tabs(items,act,v){return '<div class="tabs">'+items.map(x=>button(x,act,x,x===v?'on':'')).join('')+'</div>'}
function dayList(){
 for(let img of $('dayList').querySelectorAll('img'))observer.unobserve(img);
 const days=db.days.filter(d=>(filter==='すべて'||(filter==='未登録'?!state.days[d]:db.byDay.get(d).some(dateAlert)))&&fmt(d).includes(term.replace(/-/g,'/')));
 $('dayList').innerHTML=days.slice(0,dayLimit).map((d,i)=>{
 let a=db.byDay.get(d),p=state.places[state.days[d]?.place],multi=new Set(a.map(placeId)).size>1,n=a.reduce((v,g)=>v+g.items.length,0);
 return (!i||days[i-1].slice(0,7)!==d.slice(0,7)?'<div class="year">'+esc(fmt(d).slice(0,7))+'</div>':'')+
 '<button class="day '+(d===current?'on':'')+'" data-a="day" data-v="'+esc(d)+'">'+img(a[0])+'<div>'+esc(fmt(d))+small(n+'枚 · '+(multi?'複数の場所':p?.name||(state.days[d]?'場所不明':'未登録')))+'</div><span class="dot">'+(a.some(dateAlert)?'⚠':state.days[d]?'✓':'')+'</span></button>'
 }).join('')+(days.length>dayLimit?button('さらに表示','more','','full'):'')+(days.length?'':'該当なし');lazy($('dayList'))
}
let dayLimit=50;
function visible(){return dayGroups().filter(g=>view==='除外'?state.exclude[g.id]:!state.exclude[g.id]&&(view==='すべて'||view==='連写'&&(g.burst||g.stack)||view==='未観察'&&!db.obs.has(g.id)||view==='掲載候補'&&suggestions(g).length))}
function explore(){
 $('left').innerHTML='<div class="pad">'+line('<h2>撮影日</h2>',badge(db.days.length+'日','gray'))+
 '<p class="muted">元写真 '+num(rows.length)+'枚　未登録 '+db.days.filter(d=>!state.days[d]).length+'日</p><input class="full v" placeholder="日付で検索　例 2026/10" id="daySearch" value="'+esc(term)+'">'+tabs(['すべて','未登録','日時注意'],'filter',filter)+'</div><div id="dayList"></div>';
 $('daySearch').oninput=e=>{term=e.target.value;dayList()};dayList();
 let a=dayGroups(),list=visible(),n=a.reduce((s,g)=>s+g.items.length,0),m=state.days[current],p=state.places[m?.place],mixed=new Set(a.map(placeId)).size>1;
 if(!a.length){$('mid').textContent='写真がありません';return}
 page=Math.min(page,Math.max(0,Math.ceil(list.length/15)-1));let slice=list.slice(page*15,page*15+15);
 if(!slice.some(g=>g.id===selected))selected=slice[0]?.id;
 $('mid').innerHTML=line('<h1>'+esc(fmt(current))+'</h1>',button('探索日を編集','editDay','','small'))+
 '<div class="headnote">撮影 '+a[0].time.slice(0,5)+' – '+a.at(-1).time.slice(0,5)+'　元写真 <b>'+n+'</b>枚　撮影 <b>'+a.length+'</b>組　観察 <b>'+new Set(a.map(g=>db.obs.get(g.id)).filter(Boolean)).size+'</b>件</div>'+
 (a.some(dateAlert)?'<p class="warntext">⚠ 撮影日時を確認してください。元の日時は変更されません。</p>':'')+
 '<div class="notice">'+line('<div><strong>'+esc(mixed?'複数の探索場所':p?.name||(m?'場所不明で登録済み':'探索場所を登録'))+'</strong>'+small(mixed?'個別の場所を設定済み':p?'探索範囲・発見地点は未確定':m?'あとから変更できます':'この日の写真にまとめて設定できます')+'</div>',button(m?'場所を変更':'場所を選ぶ','area','day','primary'))+'</div>'+
 line(tabs(['すべて','未観察','連写','掲載候補','除外'],'view',view),'<small>'+list.length+'組</small>')+
 '<div class="toolbar"><label><input id="all" type="checkbox" '+(list.length&&list.every(g=>checks.has(g.id))?'checked':'')+'> 全選択</label>'+button('時間帯','slot')+button('場所','area','selection')+button('観察登録','observe','selection')+button('日付移動','move')+button(view==='除外'?'戻す':'除外','exclude')+(checks.size?button(checks.size+'組 ×','clear','','quiet'):'')+'</div>'+
 '<div class="cards">'+slice.map(card).join('')+'</div>'+(list.length?pager(page,list.length,15):'<div class="empty">対象の写真はありません</div>');
 $('all').onchange=e=>{for(let g of list)e.target.checked?checks.add(g.id):checks.delete(g.id);render()};inspect()
}
function pager(page,n,k){return '<div class="page">'+(page?button('‹ 前へ','page',-1,'small'):'')+(page+1)+' / '+Math.ceil(n/k)+(n>(page+1)*k?button('次へ ›','page',1,'small'):'')+'</div>'}
function card(g){
 let o=db.obs.get(g.id),p=g.p,tag=g.items.length===2?'RAW + JPG':p.kind;
 return '<div class="card '+(selected===g.id?'focus ':'')+(checks.has(g.id)?'chosen':'')+'" tabindex="0" role="button" data-a="select" data-v="'+g.id+'">'+img(g)+'<input type="checkbox" aria-label="選択 '+g.id+'" data-id="'+g.id+'" '+(checks.has(g.id)?'checked':'')+'><span class="tag">'+tag+'</span><div class="info">'+line('<b>'+g.time+'</b>',g.items.some(p=>p.dup)?badge('重複','warn'):o?badge('観察済'):g.stack?badge('合成候補','warn'):g.burst?badge('連写','gray'):suggestions(g).length?badge('掲載候補','warn'):'')+small(o?.name||p.file)+'</div></div>'
}
function inspect(){
 let g=group(selected),r=$('right');if(!g){r.innerHTML='<p class="empty">写真を選択してください</p>';return}
 let p=g.p,o=db.obs.get(g.id),loc=place(g),link=state.links[g.id],a=suggestions(g);
 r.innerHTML=line('<h2>写真の詳細</h2>',button('拡大 ↗','zoom','','quiet'))+'<div class="heroWrap" data-a="zoom">'+img(g,'hero')+'<span class="pill">'+g.items.length+'ファイル</span></div>'+
 '<h3 class="clip">'+esc(p.file)+'</h3>'+small((p.camera||'カメラ不明')+'　'+(p.date||'日時不明').replace('T',' '))+
 (state.corrected[g.id]?small('補正後の撮影日 '+g.day.slice(0,10)):'')+
 '<div class="btns">'+button('ファイル明細','files','','small')+(g.burst||g.stack?button('連写を選択','burst','','small'):'')+'</div>'+
 '<div class="block">'+line('<h3>観察記録</h3>',o?badge('登録済み'):badge('未登録','gray'))+'<p class="wrap">'+esc(o?.name||'')+'</p>'+small(o?o.ids.length+'組・個体数 '+(o.count??'不明'):'')+button(o?'観察記録を編集':'＋ 観察記録に追加','observe','one','primary full')+'</div>'+
 '<div class="block">'+line('<h3>ブログ掲載</h3>',link?badge('確認済み'):badge(a.length+'候補',a.length?'warn':'gray'))+'<p class="muted clip">'+esc(link?.name||a[0]?.name||'掲載未確認')+'</p>'+button('掲載写真を比較','match','','full')+'</div>'+
 '<div class="block">'+line('<h3>探索場所</h3>',button('個別変更','area','one','quiet'))+small(loc?.name||'場所不明')+(loc?.r?'<canvas id="mini" width="768" height="512" class="mapview"></canvas>':'')+'</div>';
 if($('mini'))draw($('mini'),[loc]);lazy(r)
}
function changeSelection(id){if(checks.has(id))checks.delete(id);else checks.add(id);render()}
function targets(scope){return scope==='day'?dayGroups().map(g=>g.id):scope==='one'?[selected]:[...checks]}
function need(ids){if(!ids.length){flash('写真の左上にチェックを入れてください');return false}return true}
function pickSlot(){let slots=new Map();for(let g of visible()){if(!slots.has(g.slot))slots.set(g.slot,[]);slots.get(g.slot).push(g)}
 modal('撮影時間帯から選択','<p class="muted">同じカメラで2時間を超える空きがある場合に区切ります。探索時間ではありません。</p><div class="stack">'+[...slots].map(([i,s])=>button(s[0].time+' 〜 '+s.at(-1).time+'　'+s.length+'組','setSlot',i)).join('')+'</div>')}
function draw(c,areas){
 let ctx=c.getContext('2d');if(!draw.bg){let bg=canvas(768,512),b=bg.getContext('2d');for(let i=-2;i<2;i++)for(let j=-1;j<1;j++)b.drawImage(sampleCanvas(17,65536+i,65536+j,'topo'),384+i*256,256+j*256);draw.bg=bg}
 ctx.drawImage(draw.bg,0,0);for(let a of areas){if(!a?.r)continue;ctx.beginPath();ctx.arc(a.x,a.y,a.r,0,2*Math.PI);ctx.fillStyle='#257f5c36';ctx.fill();ctx.strokeStyle='#136446';ctx.lineWidth=4;ctx.stroke();ctx.font='bold 19px sans-serif';ctx.fillStyle='#164432';ctx.textAlign='center';ctx.strokeStyle='white';ctx.strokeText(a.name,a.x,a.y-a.r+22);ctx.fillText(a.name,a.x,a.y-a.r+22)}
}
let draft,scopeIds,scopeType;
function area(scope,edit=-1){
 scopeIds=scope==='new'||scope==='edit'?[]:targets(scope);scopeType=scope;
 if(scopeIds.length===0&&scope!=='new'&&scope!=='edit')return;
 draft=edit>=0?{...state.places[edit]}:{x:null,y:null,r:75,name:'',fav:true};
 modal(scope==='edit'?'探索場所を編集':scope==='new'?'探索場所を追加':'探索場所を設定　'+scopeIds.length+'組',
 '<div class="split"><div><canvas width="768" height="512" class="map" id="areaMap"></canvas>'+small('架空地図　クリックで範囲を移動。円の中心は発見地点ではありません。')+
 '<label>範囲の大きさ<input type="range" min="22" max="160" id="radius" value="'+draft.r+'"></label><label>場所の名称（架空名のみ）<input id="placeName" maxlength="36" autocomplete="off" value="'+esc(draft.name)+'" placeholder="例　きのこの森"></label><label><input type="checkbox" id="fav" '+(draft.fav?'checked':'')+'> お気に入りに追加</label>'+button(edit>=0?'場所を更新':scope==='new'?'場所を追加':'この範囲で登録','newPlace',edit,'primary full')+'</div><div><h3>登録済みの場所</h3><div class="stack">'+state.places.map((p,i)=>({p,i})).sort((a,b)=>Number(b.p.fav)-Number(a.p.fav)).map(({p,i})=>button((p.fav?'★ ':'')+p.name,scopeIds.length?'assign':'placeEdit',i)).join('')+'</div>'+(scopeIds.length?button('場所不明で登録','assign',-1,'full'):'')+(scope==='day'?'<label><input type="checkbox" id="overwrite"> 個別設定した場所も上書き</label>':'')+'<p class="muted">既存の場所を選ぶと、対象の写真にすぐ適用されます。実在の場所や座標は入力しないでください。</p></div></div>',true);
 const c=$('areaMap'),refresh=()=>draw(c,draft.x===null?[]:[draft]);refresh();
 c.onclick=e=>{let b=c.getBoundingClientRect();draft.x=Math.round((e.clientX-b.left)*768/b.width);draft.y=Math.round((e.clientY-b.top)*512/b.height);refresh()};
 $('radius').oninput=e=>{draft.r=+e.target.value;refresh()};$('placeName').oninput=e=>{draft.name=e.target.value.trim();refresh()}
}
function assign(i){
 if(scopeType==='day'){state.days[current]={place:i};if($('overwrite')?.checked)for(let id of scopeIds)delete state.placesByGroup[id]}
 else for(let id of scopeIds)state.placesByGroup[id]=i;
 change('探索場所を登録しました')
}
function places(){
 $('left').innerHTML='<h2>探索場所</h2><p class="muted">架空地図・範囲のみ</p>'+button('＋ 場所を追加','area','new','primary full')+'<div class="stack">'+state.places.map((p,i)=>button((p.fav?'★ ':'')+p.name,'placeEdit',i)).join('')+'</div>';
 $('mid').innerHTML='<h1>場所別の観察記録</h1><div class="split"><div><canvas class="map" width="768" height="512" id="allMap"></canvas>'+small('円は探索範囲です。位置を特定したピンはありません。')+'</div><div>'+state.places.map((p,i)=>'<div class="box">'+line('<h3>'+esc(p.name)+'</h3>',button('編集','placeEdit',i,'quiet'))+line(small(new Set(db.groups.filter(g=>placeId(g)===i).map(g=>g.day)).size+'探索日'),button('観察 '+state.obs.filter(o=>o.ids.some(id=>placeId(group(id))===i)).length+'件を見る','seePlace',i,'small'))+'</div>').join('')+'</div></div>';
 draw($('allMap'),state.places)
}

