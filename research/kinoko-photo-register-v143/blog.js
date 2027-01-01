'use strict';
const $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const B=(label,act,arg='',classes='',disabled=false)=>'<button type="button" class="'+classes+'" data-act="'+esc(act)+'" data-arg="'+esc(arg)+'" '+(disabled?'disabled':'')+'>'+esc(label)+'</button>';
const flag=(s,c='')=>'<span class="flag '+c+'">'+esc(s)+'</span>',sm=s=>'<small>'+esc(s)+'</small>';
const TITLES=['ブログ掲載写真','写真グループ','場所一覧','差分取り込み','元写真から追加','使い方ガイド','写真付き地図'];
const STUB='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="210"><rect width="320" height="210" fill="#e2ebe3"/><path d="M115 105 Q120 40 160 40 Q200 40 205 105 Z M151 108 L168 108 L171 148 L148 148 Z" fill="#8fa795"/><text x="160" y="181" text-anchor="middle" fill="#526559" font-size="13">サムネイルなし</text></svg>');
check(Fixed142.matches(PUBLIC_HEAD.revision,PUBLIC_ROWS));
let publicState={snapshot:validatePublic({...PUBLIC_HEAD,photos:PUBLIC_ROWS}),archive:{}},syntheticState={snapshot:syntheticDataset(),archive:{},edits:emptyEdits()};
let isSynthetic=false,view='all',tab=0,cur=null,sel=null,checks=new Set(),page=0,time='all',start='00:00',end='23:59',query='',dayQuery='',pending=null,rollback=null,toastTimer,syPics=[],lastTab=0,guideReturn=null,composing=false;
const S=()=>isSynthetic?syntheticState:publicState;
const A=()=>new Map(S().snapshot.articles.map(a=>[a.id,a]));
const rows=()=>S().snapshot.photos;
const allRows=()=>[...rows(),...Object.values(S().archive)];
const get=id=>allRows().find(p=>p.id===id);
const edit=()=>syntheticState.edits;
const pday=p=>p.date??'不明';
const pplace=p=>isSynthetic?edit().locations[p.id]:null;
const locText=p=>Field.title(p);
function pcands(p){let a=A();let cs=[];for(let l of p.articles){let v=a.get(l.articleId);for(let c of v?.candidates??[])if(!cs.some(x=>x.label===c.label&&x.scope===c.scope))cs.push({...c,title:v.title})}return cs}
function proposal(p){return S().snapshot.proposals.find(q=>q.photos.includes(p.id))}
function membership(p){return isSynthetic?edit().groups.find(g=>g.ids.includes(p.id)):null}
const label=p=>p.label||'名称不明';
function pic(p){if(isSynthetic)return syPics[p.syntheticIndex]||STUB;return THUMBS.has(p.thumbKey)?'thumbs/'+p.thumbKey+'.jpg':STUB}
const img=(p,c='')=>'<img loading="lazy" class="'+c+'" src="'+pic(p)+'" alt="'+esc(label(p))+'">';
function toast(s){clearTimeout(toastTimer);$('toast').textContent=s;toastTimer=setTimeout(()=>$('toast').textContent='',3000)}
function openDialog(title,html,wide=false){let d=$('dialog');d.className=wide?'wide':'';d.innerHTML='<div class="line"><h2>'+esc(title)+'</h2>'+B('×','close','','quiet big')+'</div>'+html;if(!d.open)d.showModal();d.scrollTop=0}
function close(){if($('dialog').open)$('dialog').close();$('dialog').replaceChildren()}
function saveSynth(){if(!isSynthetic||!Vault.active)return;let d=Private.data;d.revision=S().snapshot.revision;d.edits=edit();Private.touch('blog')}
function rebuildSynth(d){
 let rev=d.revision==='synthetic-1'?1:2;
 const first=Private.enrich(syntheticDataset(1,d.edits.supplement)),now=Private.enrich(syntheticDataset(rev,d.edits.supplement));
 syntheticState=applySnapshot(first,now,{});syntheticState.edits=d.edits;
 if(rev===1&&(d.edits.locations['syn-photo-34']||d.edits.groups.some(g=>g.ids.includes('syn-photo-34'))||d.edits.excluded.includes('syn-photo-34')||Object.values(d.edits.links).includes('syn-photo-34')))syntheticState.archive['syn-photo-34']=syntheticDataset(2).photos.find(p=>p.id==='syn-photo-34')
}
Private.install({apply(d){rebuildSynth(d);isSynthetic=false;setMode(true)}});
function switchEdit(){if(!isSynthetic&&!Vault.active)Vault.gate();else setMode(!isSynthetic)}
function articleControl(a){return a&&articleSafe(a.url)?'<div class="story"><b>'+esc(a.title)+'</b>'+B('掲載記事のURLを表示','article',a.id,'readStory')+'</div>':''}
function bridge(){
 const d=Private.data;
 return '<div id="bridge" class="box"><h2>元写真と掲載写真を照合</h2><p>共有した元写真は未掲載のままでも場所やグループを登録できます。重複を確認したら同じ写真を選んでください。</p>'+d.shared.map(i=>{
 let target=d.edits.links[i],g=Private.groups.get(i);
 return '<div class="basis">'+img(get(target||'raw-'+i),'bridgeImg')+sm(g.items.map(p=>p.file).join(' ＋ ')+'　合成Exif '+g.p.date)+(target?sm('紐づけ済み　'+target+'　'+locText(get(target))):'<select id="to-'+i+'"><option value="">掲載写真を選ぶ</option>'+rows().filter(p=>p.articles.length).map(p=>'<option value="'+p.id+'">'+esc(p.id+' '+p.label+' '+p.time)+'</option>').join('')+'</select>'+B('照合して紐づける','attach',i))+'</div>'
 }).join('')+(d.shared.length?'':sm('元写真画面で「ブログ側に送る」を選びます。'))+'</div>'
}
function setMode(value){if(value===isSynthetic||value&&!Vault.active)return;++requestNo;groupDraft=placeDraft=null;close();isSynthetic=value;Field.reset();tab=0;cur=sel=null;checks.clear();view='all';page=0;query=dayQuery='';time='all';start='00:00';end='23:59';pending=rollback=null;render(true)}
function dayMap(){const m=new Map();for(let p of (view==='retired'?Object.values(S().archive):rows())){if(!m.has(pday(p)))m.set(pday(p),[]);m.get(pday(p)).push(p)}return m}
function days(){return [...dayMap().keys()].sort((a,b)=>a==='不明'?1:b==='不明'?-1:b.localeCompare(a))}
function effectiveVisible(){
 let base=dayMap().get(cur)||[];
 return base.filter(p=>{
  if(view==='unregistered'&&pplace(p))return false;
  if(view==='candidate'&&(pplace(p)||!pcands(p).length))return false;
  if(view==='unknownplace'&&pplace(p)?.place!==-1)return false;
  if(view==='unknownDate'&&p.date)return false;
  if(view==='nameReview'&&p.nameState==='confirmed_named_mushroom')return false;
  if(view==='nogroup'&&membership(p))return false;
  if(view==='proposal'&&!proposal(p))return false;
  if(view==='excluded'&&(!isSynthetic||!edit().excluded.includes(p.id)))return false;
  if(view!=='excluded'&&isSynthetic&&edit().excluded.includes(p.id))return false;
  if(time==='unknown'&&p.time)return false;
  if(time==='am'&&(!p.time||p.time>='12:00'))return false;
  if(time==='pm'&&(!p.time||p.time<'12:00'))return false;
  if(time==='custom'&&(!p.time||p.time.slice(0,5)<start||p.time.slice(0,5)>end))return false;
  if(query&&!NORM(label(p)+' '+locText(p)+' '+p.scientific+' '+pcands(p).map(c=>c.label).join(' ')).includes(NORM(query)))return false;
  return true
 })
}
const PAGE=15;
function selectedRows(){let visible=new Set(effectiveVisible().map(p=>p.id));return [...checks].filter(id=>visible.has(id)).map(get).filter(Boolean)}
function resetSelection(){checks.clear();page=0;sel=null}
function setView(v){view=v;resetSelection();if(v==='unknownDate')cur='不明';if(!dayMap().has(cur))cur=days()[0];render(true)}
function chooseDay(d){cur=d;resetSelection();render(true)}
function setTab(t){if(tab!==5&&t===5){lastTab=tab;guideReturn={cur,sel,page,ids:[...checks],time,view,query}}tab=t;render(false)}
function heading(){
 document.body.classList.toggle('public-mode',!isSynthetic);
 $('nav').innerHTML=[0,6,2,1,3,4,5].map(i=>B(TITLES[i],'tab',i,i===tab?'on':'')).join('');
 $('mode').textContent=isSynthetic?'合成編集試験・非公開情報禁止':'公開情報閲覧・編集不可';
 $('switchMode').textContent=isSynthetic?'公開版に戻る':'合成編集を試す';
 $('status').textContent=isSynthetic?'架空写真・架空場所のみ。実写真・実GPS・実探索場所は入力・保存しないでください。':'公開情報のオフライン閲覧。場所候補は未確認。実探索場所の登録は未解禁です。';if(Field.missing())$('status').textContent='登録先の地図が未収録です。写真付き地図 → 地図管理で同じ版を読み込んでください。登録は残っています。'
}
function sidebar(){
 let ds=days(),dm=dayMap();if(!dm.has(cur))cur=ds[0];
 let title='<div class="line"><h2>撮影日</h2>'+flag(ds.length+'日（不明含む）','gray')+'</div><p class="meta-note">'+rows().length+'枚・撮影日と記事公開日は別</p><input id="dayQuery" class="sideSearch" placeholder="日付・2026/09" value="'+esc(dayQuery)+'"><small>撮影日不明も末尾に表示</small><div id="dayList">';
 return '<aside id="left">'+title+ds.filter(d=>d.includes(dayQuery.replaceAll('/','-'))).map(d=>{
  let gs=dm.get(d),known=gs.filter(p=>pplace(p)&&pplace(p).place!==-1).length,unk=gs.filter(p=>pplace(p)?.place===-1).length;
  return '<button class="day '+(d===cur?'on':'')+'" data-act="day" data-arg="'+esc(d)+'">'+img(gs[0])+'<div class="daytext"><b>'+esc(d.replaceAll('-','/'))+'</b>'+sm(gs.length+'枚・登録 '+known+' / 未登録 '+(gs.length-known-unk)+(unk?' / 不明 '+unk:''))+'</div><span class="dot">'+(known+unk===gs.length?'✓':'○')+'</span></button>'
 }).join('')+'</div></aside>'
}
function pager(n){let pages=Math.max(1,Math.ceil(n/PAGE));return '<div class="page">'+B('← 前へ','pager',-1,'small',page===0)+'<span>'+(page+1)+' / '+pages+'ページ　'+(n?page*PAGE+1:0)+'–'+Math.min(n,(page+1)*PAGE)+' / '+n+'枚</span>'+B('次へ →','pager',1,'small',page>=pages-1)+'</div>'}
function timeControls(){
 return '<div class="toolbar timebar">'+[['all','全時間'],['am','午前'],['pm','午後'],['custom','時間帯を指定'],['unknown','時刻不明']].map(([k,v])=>B(v,'time',k,time===k?'on':'')).join('')+'</div>'+(time==='custom'?'<div class="toolbar"><input type="time" id="from" value="'+start+'"><span>〜</span><input type="time" id="to" value="'+end+'">'+B('適用','applyTime','','small')+'</div>':'')+sm(isSynthetic?'時間帯：'+(time==='custom'?start+'–'+end:time==='all'?'全時間':time==='am'?'午前':time==='pm'?'午後':'時刻不明'):'公開索引には撮影時刻がありません。画像URLや公開日から推定しません。')
}
function list(){
 let vs=effectiveVisible();page=Math.min(page,Math.max(0,Math.ceil(vs.length/PAGE)-1));
 if(!sel||!vs.some(p=>p.id===sel))sel=vs[0]?.id??null;
 let gs=dayMap().get(cur)||[],known=gs.filter(p=>pplace(p)&&pplace(p).place!==-1).length,unk=gs.filter(p=>pplace(p)?.place===-1).length;
 let cs=selectedRows(),filters=[['all','すべて'],['unregistered','場所未登録'],['candidate','場所候補あり'],['unknownplace','場所不明'],['unknownDate','撮影日不明'],['nameReview','名称要確認'],['proposal','まとめ候補'],['retired','掲載終了'],...(isSynthetic?[['nogroup','グループなし'],['excluded','除外']]:[])];
 return '<main id="center"><div class="panel-title"><div><h1>'+esc(cur?.replaceAll('-','/')??'撮影日なし')+'</h1><p class="top-count">'+gs.length+'枚　場所登録 '+known+'枚 / 未登録 '+(gs.length-known-unk)+'枚'+(unk?' / 不明 '+unk+'枚':'')+'</p></div>'+B('日単位の場所を登録','place','day','primary',!isSynthetic||!gs.length)+'</div>'+
 '<div class="notice compactNotice"><strong>場所の登録だけでOK</strong><span class="muted">'+(isSynthetic?'場所登録だけでも写真付き地図・場所一覧に反映します。':'地名候補は記事由来。正しい探索範囲は確認が必要です。')+'</span></div>'+
 '<div class="controlbox"><h3>絞り込み</h3><div class="toolbar">'+filters.map(([k,v])=>B(v,'filter',k,view===k?'on small':'small')).join('')+'</div><input id="search" class="sideSearch" placeholder="キノコ名・場所名で検索" value="'+esc(query)+'">'+timeControls()+'<div class="line">'+sm('表示対象 '+vs.length+'枚')+B('絞り込み解除','clearFilters','','quiet small')+'</div></div>'+
 '<div class="controlbox selectionbox"><div class="line"><h3>選択した写真への操作</h3><b id="selectionCount">'+cs.length+'枚 選択中</b></div><div class="toolbar">'+(isSynthetic?B('当日の未登録を選択','unplaced','','small',!gs.length||view==='retired'):'')+B('全選択（全ページ）','selectAll','','small',!vs.length)+B('表示ページを選択','selectPage','','small',!vs.length)+B('選択解除','clearChecks','','small',!cs.length)+'</div><div class="toolbar edit-toolbar">'+B('選択写真の場所を変更','place','selected','small',!isSynthetic||!cs.length||view==='retired')+B('写真をまとめる','group','new','small',!isSynthetic||!cs.length||view==='retired')+B('グループに追加','chooseGroup','','small',!isSynthetic||!cs.length||!edit().groups.length||view==='retired')+B(view==='excluded'?'除外から戻す':'整理対象から除外','exclude','','small',!isSynthetic||!cs.length||view==='retired')+'</div></div>'+
 pager(vs.length)+'<div class="cards">'+vs.slice(page*PAGE,(page+1)*PAGE).map(p=>{
  let c=pcands(p),m=membership(p),pl=pplace(p);
  return '<article class="card '+(p.id===sel?'focus':'')+(view==='retired'?' retired':'')+'" data-act="photo" data-arg="'+esc(p.id)+'">'+img(p)+'<input type="checkbox" class="photoCheck" data-id="'+esc(p.id)+'" aria-label="'+esc(label(p))+' 選択" '+(checks.has(p.id)?'checked':'')+'><span class="tag">'+esc(p.time||'時刻不明')+'</span><div class="info"><b title="'+esc(label(p))+'">'+esc(label(p))+'</b>'+flag(NAME_STATE[p.nameState]||'要確認',p.nameState==='confirmed_named_mushroom'?'confirmed':'candidate')+'<span class="loc '+(!pl?'unregistered':'')+'">'+esc(locText(p))+'</span>'+(c.length&&!pl?'<small title="'+esc(c.map(c=>c.label).join('・'))+'">候補：'+esc(c.map(c=>c.label).join('・'))+'</small>':'')+sm(m?'グループあり':proposal(p)?'まとめ候補':'グループなし')+'</div></article>'
 }).join('')+'</div>'+(vs.length?'':'<div class="empty">該当する写真はありません。</div>')+pager(vs.length)+'</main>'
}
function details(){
 let p=get(sel);if(!p)return '<section id="right"><h2>写真の詳細</h2><p class="muted">写真を選択してください。</p></section>';
 let c=pcands(p),m=membership(p),aa=A(),q=proposal(p),cases=new Map(S().snapshot.cases.map(c=>[c.id,c]));
 return '<section id="right"><div class="line"><h2>写真の詳細</h2>'+B('拡大','zoom','','quiet small')+'</div>'+img(p,'hero')+'<h2 class="detailsHeading v">'+esc(label(p))+'</h2>'+flag(NAME_STATE[p.nameState]||'要確認',p.nameState==='confirmed_named_mushroom'?'confirmed':'candidate')+
 p.articles.map(l=>articleControl(aa.get(l.articleId))).join('')+(isSynthetic?sm(Private.sourceInfo(p)):'')+'<dl class="detail-list"><dt>撮影日</dt><dd>'+esc(p.date||'不明')+'　'+esc(p.dateSource==='published_exif_date'?'公開Exif日付':p.dateSource==='synthetic'?'合成':'取得なし')+'</dd><dt>撮影時刻</dt><dd>'+esc(p.time||'不明')+'</dd><dt>カメラ</dt><dd>'+esc(p.camera||'不明')+'</dd><dt>図鑑ID・学名（参照）</dt><dd>'+esc(p.guideId||'未関連')+'<br>'+esc(p.scientific||'不明')+'</dd></dl><div class="block"><div class="line"><h3>探索場所</h3>'+flag(locText(p),pplace(p)?'confirmed':'unregistered')+'</div>'+
 (pplace(p)?sm('根拠：'+pplace(p).basis):'')+c.map(v=>'<div class="basis"><strong>'+esc(v.label)+' '+flag(v.kind,'gray')+'</strong>'+sm(v.basis+'・未確認')+sm(v.title)+'</div>').join('')+(c.length?'':sm('公開情報から候補を抽出できませんでした'))+
 '<p class="meta-note">候補は記事単位の根拠です。写真の生育地点ではありません。</p>'+B('個別の場所を変更','place','single','full small',!isSynthetic||view==='retired')+'</div>'+
 '<div class="block"><h3>写真グループ</h3><p>'+esc(m?m.name+'（'+m.ids.length+'枚）':q?'まとめ候補あり・未確定':'グループなし')+'</p>'+(q?sm(q.basis):'')+(isSynthetic&&m?B('グループを編集','group',m.id,'full small'):B('この写真をまとめる','group','single','full small',!isSynthetic||view==='retired'))+'</div>'+
 '<div class="block"><h3>掲載記事・写真の根拠</h3>'+p.articles.map(l=>{let a=aa.get(l.articleId);return '<div class="basis"><strong>'+esc(a?.title??'掲載終了・詳細不明')+'</strong>'+sm('公開日：'+(a?.published?.slice(0,10)||'不明')+' ／ 台帳順 '+(l.position??'不明'))+'</div>'}).join('')+
 p.research.map(l=>'<div class="basis">'+flag('研究室','candidate')+esc(cases.get(l.caseId)?.name??l.caseId)+sm(cases.get(l.caseId)?.state??'名称未確定')+'</div>').join('')+p.best.map(l=>flag('Best Shot','gray')).join('')+
 '<details class="v"><summary>写真ID・公開URL</summary><div class="codebox">'+esc(p.id)+'<br>'+esc(p.url)+'</div></details></div></section>'
}
function pageSide(title,copy,extra=''){return '<aside id="left"><h2>'+esc(title)+'</h2><p class="muted">'+esc(copy)+'</p>'+extra+'</aside>'}
function groupsView(){
 let qs=S().snapshot.proposals.filter(q=>q.photos.some(id=>get(id))&&(!query||q.photos.some(id=>NORM(get(id)?.label).includes(NORM(query)))));
 let gg=isSynthetic?edit().groups.filter(g=>!query||NORM(g.name).includes(NORM(query))):[];
 return pageSide('写真グループ','写真の枚数とグループ数は別。自動確定は行いません。','<input class="sideSearch" id="search" value="'+esc(query)+'" placeholder="キノコ名を検索">')+'<main class="tabpage"><h1>写真グループとまとめ候補</h1><p>公開記事の隣接写真・研究ケースを根拠に提示します。同種・同日でも別のキノコかもしれません。</p><div class="statGrid"><div class="stat"><b>'+gg.length+'</b>登録グループ</div><div class="stat"><b>'+qs.length+'</b>未確定候補</div><div class="stat"><b>'+qs.reduce((n,q)=>n+q.photos.length,0)+'</b>候補写真</div><div class="stat"><b>不明</b>個体数</div></div>'+
 gg.map(g=>'<div class="box proposal"><div><h3>'+esc(g.name)+'　'+g.ids.length+'枚 ／ 個体数 '+(g.count??'不明')+'</h3><div class="miniShots">'+g.ids.slice(0,4).map(id=>get(id)?img(get(id)):'').join('')+'</div></div>'+'<button class="small" data-field="group" value="'+esc(g.id)+'">まとめて場所登録</button>'+B('グループを編集','group',g.id,'small')+'</div>').join('')+
 qs.map(q=>'<div class="box proposal"><div><h3>'+esc(get(q.photos[0])?.label??'名称未確認')+'　'+q.photos.length+'枚</h3><p class="meta-note">'+esc(q.basis)+'</p><div class="miniShots">'+q.photos.slice(0,5).map(id=>get(id)?img(get(id)):'').join('')+'</div></div>'+B(isSynthetic?'候補を確認して作成':'候補写真を確認','proposal',q.id,'small')+'</div>').join('')+'</main>'
}
function placesView(){
 let entries=isSynthetic?FIXED_PLACES.map((name,i)=>({name,photos:allRows().filter(p=>pplace(p)?.place===i)})):[];
 let ccount=rows().filter(p=>pcands(p).length).length;
 return pageSide('場所一覧','手動で確認した範囲と記事の候補を混同しません。')+'<main class="tabpage"><h1>場所一覧</h1><p>場所登録だけで撮影写真を確認できます。写真をまとめても生育地点は自動確定しません。</p>'+Field.list()+(isSynthetic?'<div class="box"><h2>旧版の架空の探索範囲図</h2><div class="locmap">'+entries.map(e=>'<div class="area '+(!e.photos.length?'off':'')+'">'+esc(e.name)+'<br>'+e.photos.length+'枚</div>').join('')+'</div><p class="meta-note">模式図・実地形ではありません。範囲中心を撮影地点にしません。</p></div>'+entries.map(e=>'<div class="box"><h3>'+esc(e.name)+'　'+e.photos.length+'枚</h3><p>関連する写真グループ '+new Set(e.photos.map(p=>membership(p)?.id).filter(Boolean)).size+'件</p><div class="miniShots">'+e.photos.slice(0,5).map(p=>img(p)).join('')+'</div></div>').join(''):'<div class="notice warn"><strong>非公開場所の登録は未解禁</strong><p>「写真付き地図」で試験図を確認できます。公開候補あり '+ccount+'枚。実際の場所はユーザーの確認後に登録できる設計です。</p></div>')+'</main>'
}
function diffView(){
 return pageSide('差分取り込み','公開取得処理は別工程。オフラインファイルだけを読み込みます。')+'<main class="tabpage"><h1>公開スナップショットの更新</h1><div class="box"><h2>現在の版</h2><p>'+esc(S().snapshot.revision)+'</p><p>'+rows().length+'枚、公開記事 '+S().snapshot.articles.length+'件、掲載終了保留 '+Object.keys(S().archive).length+'枚</p>'+ (isSynthetic?B('合成の新規記事・編集・削除を試す','sampleDiff','','primary',S().snapshot.revision==='synthetic-2'):'公開版の追加読込は発行元確認の整備まで停止中です。')+' '+B('前回の版へ戻す','rollback','','small',!rollback)+'<p class="meta-note">'+(isSynthetic?'合成編集の場所・写真グループは保持。':'公開版は一時閲覧。編集データや位置情報は読み込みません。')+'</p></div>'+
 (pending?expired()?'<div class="box"><h2>古い差分は反映できません</h2><p>編集世代が変わったか、未保存の変更があります。保存後に最新の内容で再計算してください。</p>'+B('差分を再計算','recalc','','primary')+B('キャンセル','cancelDiff')+'</div>':'<div class="box"><h2>反映前の差分確認</h2><p>基準 '+esc(pending.base)+(isSynthetic?' ・ 編集世代 '+Vault.generation:'')+'</p><div class="diff-grid">'+[['add','追加写真'],['remove','掲載終了・保留'],['change','更新写真'],['names','名称・同定変更'],['articleChanges','記事追加・編集'],['articleRemoved','記事終了']].map(([k,v])=>'<div class="stat"><b>'+pending.diff[k].length+'</b>'+v+'</div>').join('')+'</div>'+catalogDetails()+'<p>既存の登録情報は上書きしません。掲載終了は保留台帳に残します。同一ID・URLの競合、欠損版、不明な項目は反映しません。</p>'+B('確認して反映する','applyDiff','','primary')+' '+B('キャンセル','cancelDiff')+'</div>':'')+'<div class="box"><h2>取り込みの制約</h2><p>公開 JSON の内容だけを検査します。新しい画像は開発側でメタデータ除去済みサムネイルを生成した配布物に置き換えてください。未収録画像は「サムネイルなし」と表示します。署名検証・本番自動同期は未実装です。</p></div></main>'
}
function originalView(){
 return pageSide('元写真から追加','必要な写真だけを補完。通常は不要です。')+'<main class="tabpage"><h1>元写真から追加</h1><div class="box"><h2>従来の写真整理ツール</h2><p>元写真のフォルダー、ExifTool CSV・JSON、Preview 3 SQLite、RAW/JPEGペア、連写・重複、画像照合、日付補正、場所と写真グループの既存機能を保持しています。</p><p>別タブで従来の合成試験・一時閲覧ツールを開きます。実写真の永続保存やGPS取得は行いません。合成編集は共通の暗号化保存先を利用します。元のタブで「ロック」してから別画面を解除します。</p><div class="actions"><a href="legacy/index.html" target="_blank" rel="noopener noreferrer">元写真の整理ツールを開く</a></div></div>'+
 (isSynthetic?bridge():'')+'<div class="box"><h2>重複を作らない補完の試験</h2><p>同じ撮影のRAW/JPEGは一つの元写真組。同一写真が掲載済みなら紐づけだけ行い、グループや掲載写真を増やしません。未掲載だけを追加候補にします。</p>'+(isSynthetic?B('合成RAW/JPEGを掲載写真に紐づける','linkRaw','','primary',!!edit().links['syn-raw-pair'])+' '+B('未掲載の合成写真を追加する','addRaw','','small',edit().supplement)+sm('紐づけ済み '+Object.keys(edit().links).length+'組 / 未掲載追加 '+(edit().supplement?1:0)+'枚'):B('合成編集試験に切り替える','switch','','primary'))+'</div></main>'
}
const GUIDE_SECTIONS=[
 ['start','撮影日から探す','左で日付を選び、中央の写真を押します。右で名前と掲載記事を確認できます。','撮影日 → 写真 → 詳細','記事・図鑑はURL表示のみ。外部には接続しません。撮影日と公開日は別です。'],
 ['board','地図を見ながら登録する','「合成編集を試す」で開始。「当日の未登録を選択」→「選択写真の場所を変更」。地図を押して架空の場所名を入れ「内容を確認して登録」。','● 地点　　◯ 中心と半径　　△ 3点以上の探索範囲','地域名・場所不明は点を置きません。地図の数字は写真枚数。範囲の中心は発見地点ではありません。'],
 ['map','写真を地図から探す','「写真付き地図」で数字や範囲を押し、写真を選ぶと詳細が出ます。検索は「べに」でもOK。「公開写真で練習」は同梱の公開写真に架空の場所を付ける練習だけです。','地図を選ぶ → 数字を押す → 観察履歴と写真','「地図管理」で同梱図を切り替え・照合できます。同梱外の地域は未対応。登山や道の安全確認には使わないでください。'],
 ['repeat','同じ場所を使う','場所を登録する時に「お気に入りに追加」。別の日に「お気に入り・以前の場所」から選びます。「場所一覧」で名前や範囲を変更できます。','★ 登録 → 別の日を開く → ★ 選択','登録済みを除くチェックを外すと上書き対象になります。写真の登録はお気に入りを編集・削除しても残ります。'],
 ['notice','未回収が残るとき','「保存済み」は現在の編集の状態です。「保存・復元」で未回収の事象番号と元領域を調べ、その領域で緊急版を選びます。「内容を検査して復元」で比較し、「別の領域に復元」へ。照合と内容を確認してから「この1件の回収を確認」を押します。','出力開始 → 読戻し → 別領域へ復元 → 照合 → 1件ずつ確認','自動統合されません。回収できなかった場合の「この1件を確認」は、損失を認めて通知を解決する操作です。判断できなければ閉じてください。'],
 ['save','編集中の安全確認','保存失敗ならロック前に「緊急暗号化バックアップ」で最新分を別媒体へ退避します。「再試行」で通常保存も確認してください。差分が古い場合は「差分を再計算」後、再確認します。','通常保存　現行と直前 ｜ 重要操作前　保護世代 ｜ 外部　別媒体','未操作15分、非表示5分でロックします。未保存分は失われます。'],
 ['place','まず探索場所を登録する','「合成編集を試す」で設定・解除し、「日単位の場所を登録」から架空の範囲を選びます。「場所未登録」で残りを確認します。','日付を選ぶ → 場所を登録 → 場所一覧','実際の探索場所はまだ登録できません。候補や範囲の中心は撮影地点を保証しません。'],
 ['time','同じ日に複数の場所へ行ったら','「午前」「午後」などで絞り込み、「全選択（全ページ）」→「選択写真の場所を変更」。1枚だけなら右の「個別の場所を変更」を使います。','絞り込み → 選択 → 場所を変更','時刻不明は午前・午後に含めません。絞り込みを変えると選択は解除されます。'],
 ['group','同じキノコの写真をまとめる','同じキノコやキノコの集まりを、上・横・裏側などから撮影した場合に、複数の写真をひとまとめにできます。','3枚 → 1つの写真グループ','写真をまとめなくても場所は登録できます。個体数が不明なら空欄のまま。同じ種類でも別のキノコは分けます。まとめ候補は未確定です。'],
 ['edit','まとめた写真を直す','「グループに追加」で追加先を選びます。「グループを編集」で不要な写真のチェックを外して「この内容で登録」。','追加先を選ぶ → 写真を確認 → 登録','グループを解除しても場所や元ファイルは消えません。「整理対象から除外」した写真は「除外」から戻せます。'],
 ['backup','保存とバックアップ','「保存済み」の時刻を確認し、「保存・復元」→「バックアップをダウンロード」。新しい名前で保存し「直近の出力を再選択」→「読戻しを確認」。別媒体にも控えます。','保存済み → 別の媒体へ → 復元を試す','未保存なら閉じずに容量や権限を確認して再試行。自動保存だけではPC故障やブラウザー消去に備えられません。'],
 ['restore','別のPCで続ける','初回設定後「保存・復元」で .kinoko と作成時のパスワードを指定し「内容を検査して復元」。比較し「別の領域に復元」。コピー番号を控えます。','候補を検査 → 別領域で照合 → ロック後に領域を選択','「1つ前の保存状態に戻す」も別領域です。異なる系列は自動統合しません。'],
 ['key','席を離れるとき','「ロック」を押します。パスワードは12文字以上にして別の安全な場所で保管します。「保存・復元」で変更したら新しいバックアップを作ります。','設定 → 解除 → ロック','以前のバックアップには当時のパスワードが必要です。失念して対応する控えもなければ復元できません。'],
 ['original','元写真で補う','必要な時だけ「元写真から追加」。元写真画面で合成の組を選び「ブログ側に送る」。保存を待ちロックしてからブログ側を解除し、未掲載ならそのまま、掲載済みなら該当写真を選び紐づけます。','RAW ＋ JPEG → 1組 → 1枚に関連付け','両画面は同時に編集できません。別の場所や別グループを勝手に統合しません。実写真・実GPS・自動照合は未解禁です。'],
 ['diff','記事の更新を確認する','公開JSONの追加は停止中です。合成版では練習用の追加・変更・終了を試せます。','差分 → 確認 → 反映','公開版は同梱データのみです。IDとURLが食い違う写真は再確認し、手動の登録内容を維持します。']
];
function guideView(){
 const group='<ol><li>まとめたい写真にチェックを入れる。</li><li>「写真をまとめる」を押す。</li><li>対象写真を確認する。</li><li>不要な写真のチェックを外す。</li><li>内容を確認して「この内容で登録」を押す。</li></ol>';
 return pageSide('使い方ガイド','オフラインで読めます。',B('元の画面に戻る','guideBack','','primary full')+GUIDE_SECTIONS.map(([id,title])=>B(title,'guideJump',id,'guide-nav')).join(''))+'<main class="tabpage"><div class="guide"><h1>使い方ガイド</h1>'+GUIDE_SECTIONS.map(([id,title,copy,flow,note])=>'<div class="box" id="g-'+id+'"><h2>'+title+'</h2><p>'+copy+'</p>'+(id==='group'?group:'')+'<div class="steps13">'+(id==='group'?['全体','拡大','傘の部分'].map((v,i)=>'<div><div class="crop13 c'+i+'"><img alt="合成写真の例" src="'+(syPics[0]||STUB)+'"></div>✓ '+v+'</div>').join(''):'')+flow+'</div><p class="muted">'+note+'</p></div>').join('')+'</div></main>'
}

function render(reset=false){
 let left=document.querySelector('#left')?.scrollTop??0,center=document.querySelector('#center')?.scrollTop??0,right=document.querySelector('#right')?.scrollTop??0;
 heading();let content=tab===0?sidebar()+list()+details():tab===1?groupsView():tab===2?placesView():tab===3?diffView():tab===4?originalView():tab===6?Field.screen():guideView();
 $('app').className=tab===0?'':tab===6?'map14':'other';$('app').innerHTML=content;if(tab===6)Field.mount();
 if($('left'))$('left').scrollTop=left;if($('center'))$('center').scrollTop=reset?0:center;if($('right'))$('right').scrollTop=right;
}
function withFocus(id,value,fn){let el=$(id),pos=el?.selectionStart??value.length;fn();let n=$(id);if(n){n.focus({preventScroll:true});try{n.setSelectionRange(pos,pos)}catch{}}}
function selectionFor(arg){
 if(arg==='single')return get(sel)?[get(sel)]:[];
 if(arg==='day')return (dayMap().get(cur)||[]).filter(p=>!edit().excluded.includes(p.id));
 return selectedRows()
}
let placeDraft=null,groupDraft=null;
function placeDialog(arg){
 if(!isSynthetic||view==='retired')return;
 let ps=selectionFor(arg);if(!ps.length)return;
 let basis=arg==='day'?'日単位':arg==='single'?'個別':time!=='all'?'時間帯':'個別';
 Field.editor(ps,basis)
}
function groupDialog(ids,gid=null,proposalMode=false){
 if(!isSynthetic||!ids.length)return;
 let old=gid?edit().groups.find(g=>g.id===gid):null;
 let eligible=ids.filter(id=>get(id)&&(!membership(get(id))||membership(get(id)).id===gid)&&!edit().excluded.includes(id)&&!S().archive[id]);
 if(old)eligible=[...new Set([...old.ids,...eligible])];
 if(!eligible.length){toast('登録済みの別グループを自動統合しません');return}
 groupDraft={token:Vault.serial,ids:eligible,gid,oldIds:old?.ids??[],proposalMode};
 let options=SYN_NAMES.map(n=>'<option '+(n===(old?.name??get(eligible[0])?.label)?'selected':'')+'>'+esc(n)+'</option>').join('');
 openDialog(old?'グループを編集・追加':'写真をまとめる','<p id="groupCount">'+eligible.length+'枚を1件にまとめます。別グループは統合しません。チェックを外すとグループから外せます。</p><div class="members groupPreview">'+eligible.map(id=>'<label class="memberCard">'+(get(id)?img(get(id)):'')+'<input type="checkbox" class="gcheck" data-id="'+esc(id)+'" checked> '+esc(get(id)?label(get(id)):'掲載終了・要確認')+'</label>').join('')+'</div><label>キノコ名（合成候補）<select id="groupName">'+options+'</select></label><label>個体数（不明なら空欄）<input type="number" min="1" max="99999" id="individuals" value="'+(old?.count??'')+'"></label>'+B('この内容で登録','saveGroup','','primary full')+(old?B('グループ自体を解除する','deleteGroup',gid,'danger small'):'')+'<p>元写真は変更・削除しません。</p>',true)
}
let requestNo=0;
async function approvePublic(next,request=++requestNo,base=publicState){

 validatePublic(next);
 const old=new Map(publicState.snapshot.photos.map(p=>[p.id,p]));
 const changed=next.photos.filter(p=>old.has(p.id)&&p.url!==old.get(p.id).url);
 const keys=new Map(publicState.snapshot.photos.map(p=>[p.url,p.thumbKey]));
 for(const p of next.photos)if(keys.get(p.url)!==p.thumbKey){
  const dig=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(p.url));
  check(Array.from(new Uint8Array(dig),v=>v.toString(16).padStart(2,'0')).join('')===p.thumbKey)
 }
 check(request===requestNo&&base===publicState&&!isSynthetic);
 check(changed.length<=4,'画像URLの変更が多数あるため保留します');
 if(changed.length&&!confirm(changed.length+'枚の画像URLが変更されました。別途同一性を確認済みの場合のみ進みます。'+changed.slice(0,4).map(p=>'\n'+p.label+' '+old.get(p.id).url+' → '+p.url).join('')))return;
 check(!isSynthetic&&request===requestNo&&base===publicState);loadPending(next,!!changed.length)
}
function loadPending(next,allowURL=false){
 check(isSynthetic,'公開更新は停止中です');
 const plan=applySnapshot(S().snapshot,next,S().archive,allowURL);
 pending={...plan,base:S().snapshot.revision,token:isSynthetic?Vault.token:null,allowURL};
 if(!isSynthetic&&pending.diff.remove.length>Math.max(50,rows().length/3)){pending=null;throw Error('大量の掲載終了候補：不完全版の可能性があるため反映を停止')}
 tab=3;render();
}
function catalogDetails(){
 const before=S().snapshot,after=pending.snapshot;
 const index=x=>new Map([...x.photos,...x.articles].map(p=>[p.id,p]));
 const old=index(before),next=index(after);
 const rows=[];
 for(const [key,name] of [['add','追加'],['remove','保留'],['change','更新'],['articleChanges','記事変更'],['articleRemoved','記事終了']]){
  for(const id of pending.diff[key]){
   const a=old.get(id),b=next.get(id);
   const title=p=>p?(p.label||p.title||'名称なし'):'—';
   const changes=Object.keys(b||{}).filter(k=>a&&JSON.stringify(a[k])!==JSON.stringify(b[k]));
   rows.push('<li>'+name+'　'+esc(title(a))+' → '+esc(title(b))+'<br><small>'+esc(id)+' '+esc(changes.join(' / '))+'</small></li>')
  }
 }
 return '<details style="overflow-wrap:anywhere"><summary>変更一覧を確認（目録全体を一括反映）</summary><ol>'+rows.join('')+'</ol></details>'
}
function expired(){
 return pending.base!==S().snapshot.revision||isSynthetic&&(!Vault.clean||pending.token!==Vault.token)
}
function applyCatalog(undo){
 const now=S();
 if(isSynthetic&&!Vault.clean)return toast('保存済みになってからやり直してください');
 if(!undo&&expired()){render();return}
 if(isSynthetic){
  const doc=Private.data, saved=JSON.stringify(doc), target=undo?rollback:pending;
  check(undo||JSON.stringify(Private.enrich(syntheticDataset(2,doc.edits.supplement)))===JSON.stringify(target.snapshot));
  const candidate=Private.validate(structuredClone({...doc,revision:target.snapshot.revision}));
  check(saved===JSON.stringify({...candidate,revision:doc.revision}));
  const rollbackTarget=undo?null:{snapshot:{revision:doc.revision}};
  // Never reuse old supplementary photos or a preview's private state.
  rebuildSynth(candidate);
  syntheticState.edits=doc.edits;
  doc.revision=candidate.revision;
  rollback=rollbackTarget;
  Vault.save(doc,undo?'undo':'catalog')
 }else{
  const next=undo?rollback:applySnapshot(now.snapshot,pending.snapshot,now.archive,pending.allowURL);
  rollback=undo?null:now;publicState={snapshot:next.snapshot,archive:next.archive};++requestNo
 }
 pending=null;resetSelection();render();toast(undo?'目録だけを戻しました。編集は保持します':'目録だけを反映しました。保存状態をご確認ください')
}
function goArticle(id,e){
 if(!e.isTrusted||isSynthetic)return;
 let a=A().get(id);if(!a||!articleSafe(a.url))return;
 e.target.textContent=a.url
}
document.addEventListener('click',e=>{
 let b=e.target.closest('[data-act]');if(!b||b.disabled||e.target.classList.contains('photoCheck'))return;
 let a=b.dataset.act,v=b.dataset.arg;
 try{
  if(a==='article'){goArticle(v,e);return}
  if(a==='attach'&&isSynthetic){
   const to=$('to-'+v).value;if(!to||!get(to))return toast('追加先を選んでください');
   openDialog('同じ写真か確認','<div class="miniShots">'+img(get('raw-'+v))+img(get(to))+'</div>'+sm(to+' '+label(get(to)))+B('同じ写真として紐づける','confirmLink',v+':'+to,'primary'));return}
  if(a==='confirmLink'&&isSynthetic){Private.attach(...v.split(':'));saveSynth();rebuildSynth(Private.data);close();render();return}
  if(a==='tab'){setTab(+v);return}
  if(a==='day'){chooseDay(v);return}
  if(a==='filter'){setView(v);return}
  if(a==='time'){time=v;resetSelection();render(true);return}
  if(a==='applyTime'){let x=$('from').value,y=$('to').value;if(!x||!y||x>y){toast('開始時刻と終了時刻を確認してください');return}start=x;end=y;resetSelection();render(true);return}
  if(a==='clearFilters'){query='';time='all';setView('all');return}
  if(a==='photo'){sel=v;render();$('right').scrollTop=0;return}
  if(a==='pager'){page+=Number(v);render(true);return}
  if(a==='unplaced'&&isSynthetic){query='';time='all';view='unregistered';resetSelection();effectiveVisible().forEach(p=>checks.add(p.id));render(true);return}
  if(a==='selectAll'){effectiveVisible().forEach(p=>checks.add(p.id));render();return}
  if(a==='selectPage'){effectiveVisible().slice(page*PAGE,(page+1)*PAGE).forEach(p=>checks.add(p.id));render();return}
  if(a==='clearChecks'){checks.clear();render();return}
  if(a==='zoom'){let p=get(sel);if(p)openDialog(label(p),img(p,'previewSrc')+sm(isSynthetic?'合成画像':'メタデータ除去済み公開サムネイル。原画ではありません。'),true);return}
  if(a==='close'){close();return}
  if(a==='switch'){switchEdit();return}
  if(a==='place'){placeDialog(v);return}
  if(a==='group'){if(!isSynthetic)return;if(v==='new')groupDialog(selectedRows().map(p=>p.id));else if(v==='single')groupDialog([sel]);else groupDialog(edit().groups.find(g=>g.id===v)?.ids??[],v);return}
  if(a==='chooseGroup'&&isSynthetic){openDialog('追加先の写真グループ','<div class="stack">'+edit().groups.map(g=>B(g.name+' / '+g.ids.length+'枚','addGroup',g.id)).join('')+'</div>');return}
  if(a==='addGroup'&&isSynthetic){groupDialog(selectedRows().map(p=>p.id),v);return}
  if(a==='proposal'){let q=S().snapshot.proposals.find(x=>x.id===v);if(!q)return;if(isSynthetic)groupDialog(q.photos,null,true);else openDialog('まとめ候補（未確定）','<p>'+esc(q.basis)+'</p><div class="members">'+q.photos.map(id=>'<div class="memberCard">'+img(get(id))+sm(label(get(id)))+'</div>').join('')+'</div>',true);return}
  if(a==='saveGroup'&&isSynthetic&&groupDraft){check(groupDraft.token===Vault.serial,'編集が変わりました。開き直してください');let ids=[...document.querySelectorAll('.gcheck:checked')].map(x=>x.dataset.id);if(!ids.length){toast('1枚以上を選んでください');return}let count=$('individuals').value===''?null:Number($('individuals').value);if(!$('individuals').validity.valid)return toast('個体数を確認してください');let name=$('groupName').value;let id=groupDraft.gid??'syn-group-'+(++edit().counter);edit().groups=edit().groups.filter(g=>g.id!==id);edit().groups.push({id,ids,name,count});saveSynth();close();render();toast('グループを反映しました');return}
  if(a==='deleteGroup'&&isSynthetic){if(confirm('写真グループを解除します。写真と探索場所は維持されます。')){edit().groups=edit().groups.filter(g=>g.id!==v);saveSynth();close();render()}return}
  if(a==='exclude'&&isSynthetic){let ids=selectedRows().map(p=>p.id);if(!ids.length)return;if(confirm(ids.length+'枚を'+(view==='excluded'?'整理対象に戻す':'整理対象から除外')+'。元写真は変更しません。')){edit().excluded=view==='excluded'?edit().excluded.filter(id=>!ids.includes(id)):[...new Set([...edit().excluded,...ids])];saveSynth();resetSelection();render()}return}
  if(a==='readSnapshot'&&!isSynthetic){$('snapshotInput').click();return}
  if(a==='sampleDiff'&&isSynthetic){loadPending(Private.enrich(syntheticDataset(2,edit().supplement)));return}
  if(a==='cancelDiff'){pending=null;render();return}
  if(a==='recalc'&&isSynthetic&&pending){if(!Vault.clean)return toast('先に保存してください');loadPending(Private.enrich(syntheticDataset(2,edit().supplement)));return}
  if(a==='applyDiff'&&pending){applyCatalog(false);return}
  if(a==='rollback'&&rollback){applyCatalog(true);return}
  if(a==='linkRaw'&&isSynthetic){if(Object.values(edit().links).includes('syn-photo-0'))return toast('紐づけ済みです');edit().links['syn-raw-pair']='syn-photo-0';saveSynth();render();return}
  if(a==='addRaw'&&isSynthetic&&!edit().supplement){edit().supplement=true;let rev=S().snapshot.revision==='synthetic-1'?1:2;syntheticState.snapshot=Private.enrich(syntheticDataset(rev,true));saveSynth();render();return}
  if(a==='guideBack'){tab=lastTab;render();return}
  if(a==='guideJump'){$('g-'+v)?.scrollIntoView({block:'start'});return}
  if(a==='backup'&&isSynthetic){Vault.manage();return}
  if(a==='restore'&&isSynthetic){Vault.manage();return}
 }catch(err){toast(err.message||'操作できませんでした')}
});
$('switchMode').onclick=switchEdit;
document.addEventListener('change',async e=>{
 let t=e.target;
 if(t.classList.contains('photoCheck')){if(t.checked)checks.add(t.dataset.id);else checks.delete(t.dataset.id);sel=t.dataset.id;render();return}
 if(t.classList.contains('gcheck')){$('groupCount').textContent=document.querySelectorAll('.gcheck:checked').length+'枚を1件にまとめます。別グループは統合しません。';return}
 if(t.id==='snapshotInput'&&t.files?.[0]){try{check(!isSynthetic&&t.files[0].size<=12_000_000,'公開スナップショットのみ');let stamp=++requestNo,base=publicState;await approvePublic(JSON.parse(await t.files[0].text()),stamp,base)}catch(err){pending=null;render();toast('公開版の形式・ID・URLを確認してください。反映していません。')}finally{t.value=''};return}


});
document.addEventListener('compositionstart',e=>{if(['search','dayQuery'].includes(e.target.id))composing=true});
document.addEventListener('compositionend',e=>{composing=false;handleInput(e.target)});
function handleInput(t){if(composing)return;if(t.id==='search'){query=t.value;resetSelection();withFocus('search',query,()=>render(true))}if(t.id==='dayQuery'){dayQuery=t.value;withFocus('dayQuery',dayQuery,()=>render())}}
document.addEventListener('input',e=>{if(!e.isComposing)handleInput(e.target)});
async function boot(){
 let logo=$('logo').getContext('2d');logo.scale(2,2);logo.fillStyle='#18593f';logo.beginPath();logo.roundRect(0,0,44,44,13);logo.fill();logo.fillStyle='#fff8e7';logo.beginPath();logo.moveTo(7,23);logo.bezierCurveTo(7,2,36,1,37,23);logo.quadraticCurveTo(23,28,7,23);logo.fill();logo.beginPath();logo.moveTo(19,26);logo.lineTo(25,26);logo.lineTo(28,35);logo.quadraticCurveTo(21,39,16,35);logo.fill();logo.fillStyle='#317455';for(let [x,y] of [[15,18],[22,13],[29,19]]){logo.beginPath();logo.arc(x,y,2,0,7);logo.fill()}
 render(true);
 try{let src=new Image();src.src=ATLAS;await src.decode();for(let i=0;i<16;i++){let c=document.createElement('canvas');c.width=380;c.height=252;c.getContext('2d').drawImage(src,i%4*384+2,Math.floor(i/4)*256+2,380,252,0,0,380,252);syPics.push(c.toDataURL('image/jpeg',.88))}if(isSynthetic)render()}catch{}
}
boot();
