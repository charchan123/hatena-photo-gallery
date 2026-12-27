'use strict';
const $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const B=(label,act,arg='',classes='',disabled=false)=>'<button type="button" class="'+classes+'" data-act="'+esc(act)+'" data-arg="'+esc(arg)+'" '+(disabled?'disabled':'')+'>'+esc(label)+'</button>';
const flag=(s,c='')=>'<span class="flag '+c+'">'+esc(s)+'</span>',sm=s=>'<small>'+esc(s)+'</small>';
const TITLES=['ブログ掲載写真','発見記録・候補','場所一覧','差分取り込み','元写真から追加','使い方ガイド'];
const STUB='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="210"><rect width="320" height="210" fill="#e2ebe3"/><path d="M115 105 Q120 40 160 40 Q200 40 205 105 Z M151 108 L168 108 L171 148 L148 148 Z" fill="#8fa795"/><text x="160" y="181" text-anchor="middle" fill="#526559" font-size="13">サムネイルなし</text></svg>');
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
const locText=p=>pplace(p)?pplace(p).place===-1?'場所不明（確認済み）':FIXED_PLACES[pplace(p).place]:'場所未登録';
function pcands(p){let a=A();let cs=[];for(let l of p.articles){let v=a.get(l.articleId);for(let c of v?.candidates??[])if(!cs.some(x=>x.label===c.label&&x.scope===c.scope))cs.push({...c,title:v.title})}return cs}
function proposal(p){return S().snapshot.proposals.find(q=>q.photos.includes(p.id))}
function membership(p){return isSynthetic?edit().groups.find(g=>g.ids.includes(p.id)):null}
const label=p=>p.label||'名称不明';
function pic(p){if(isSynthetic)return syPics[p.syntheticIndex]||STUB;return THUMBS.has(p.thumbKey)?'thumbs/'+p.thumbKey+'.jpg':STUB}
const img=(p,c='')=>'<img loading="lazy" class="'+c+'" src="'+pic(p)+'" alt="'+esc(label(p))+'">';
function toast(s){clearTimeout(toastTimer);$('toast').textContent=s;toastTimer=setTimeout(()=>$('toast').textContent='',3000)}
function openDialog(title,html,wide=false){let d=$('dialog');d.className=wide?'wide':'';d.innerHTML='<div class="line"><h2>'+esc(title)+'</h2>'+B('×','close','','quiet big')+'</div>'+html;if(!d.open)d.showModal();d.scrollTop=0}
function close(){if($('dialog').open)$('dialog').close();$('dialog').replaceChildren()}
function saveSynth(){if(!isSynthetic)return;try{validEdits(edit());localStorage.setItem(SKEY,JSON.stringify({format:'kinoko-v12-synthetic-state-1',revision:S().snapshot.revision,edits:edit()}))}catch{toast('合成編集を保存できませんでした')}}
function loadSynth(){
 try{let raw=localStorage.getItem(SKEY);if(!raw)return;let x=JSON.parse(raw);strict(x,['format','revision','edits']);check(x.format==='kinoko-v12-synthetic-state-1'&&['synthetic-1','synthetic-2'].includes(x.revision));let e=validEdits(x.edits);let v=x.revision==='synthetic-1'?1:2;let base=syntheticDataset(1,e.supplement),target=syntheticDataset(v,e.supplement);syntheticState=applySnapshot(base,target,{},e)}
 catch{toast('旧合成データに異常があるため読み込まず保持しました')}
}
function setMode(value){if(value===isSynthetic)return;close();isSynthetic=value;tab=0;cur=sel=null;checks.clear();view='all';page=0;query=dayQuery='';time='all';start='00:00';end='23:59';pending=rollback=null;render(true)}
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
  if(view==='proposal'&&!proposal(p))return false;
  if(view==='excluded'&&(!isSynthetic||!edit().excluded.includes(p.id)))return false;
  if(view!=='excluded'&&isSynthetic&&edit().excluded.includes(p.id))return false;
  if(time==='unknown'&&p.time)return false;
  if(time==='am'&&(!p.time||p.time>='12:00'))return false;
  if(time==='pm'&&(!p.time||p.time<'12:00'))return false;
  if(time==='custom'&&(!p.time||p.time.slice(0,5)<start||p.time.slice(0,5)>end))return false;
  if(query&&!NORM(label(p)+' '+p.scientific+' '+pcands(p).map(c=>c.label).join(' ')).includes(NORM(query)))return false;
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
 $('nav').innerHTML=TITLES.map((x,i)=>B(x,'tab',i,i===tab?'on':'')).join('');
 $('mode').textContent=isSynthetic?'合成編集試験・非公開情報禁止':'公開情報閲覧・編集不可';
 $('switchMode').textContent=isSynthetic?'公開版に戻る':'合成編集を試す';
 $('status').textContent=isSynthetic?'架空写真・架空場所のみ。実写真・実GPS・実探索場所は入力・保存しないでください。':'公開情報のオフライン閲覧。場所候補は未確認。実探索場所の登録は暗号化基盤の承認後に解禁します。'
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
 let cs=selectedRows(),filters=[['all','すべて'],['unregistered','場所未登録'],['candidate','場所候補あり'],['unknownplace','場所不明'],['unknownDate','撮影日不明'],['nameReview','名称要確認'],['proposal','発見整理候補'],['retired','掲載終了'],...(isSynthetic?[['excluded','除外']]:[])];
 return '<main id="center"><div class="panel-title"><div><h1>'+esc(cur?.replaceAll('-','/')??'撮影日なし')+'</h1><p class="top-count">'+gs.length+'枚　場所登録 '+known+'枚 / 未登録 '+(gs.length-known-unk)+'枚'+(unk?' / 不明 '+unk+'枚':'')+'</p></div>'+B('日単位の場所を登録','place','day','primary',!isSynthetic||!gs.length)+'</div>'+
 '<div class="notice compactNotice"><strong>場所登録と発見記録は別の作業</strong><span class="muted">'+(isSynthetic?'場所登録だけでも場所一覧・合成範囲図に反映します。':'地名候補は記事由来。正しい探索範囲は確認が必要です。')+'</span></div>'+
 '<div class="controlbox"><h3>絞り込み</h3><div class="toolbar">'+filters.map(([k,v])=>B(v,'filter',k,view===k?'on small':'small')).join('')+'</div><input id="search" class="sideSearch" placeholder="キノコ名・場所名で検索" value="'+esc(query)+'">'+timeControls()+'<div class="line">'+sm('表示対象 '+vs.length+'枚')+B('絞り込み解除','clearFilters','','quiet small')+'</div></div>'+
 '<div class="controlbox selectionbox"><div class="line"><h3>選択した写真への操作</h3><b id="selectionCount">'+cs.length+'枚 選択中</b></div><div class="toolbar">'+B('全選択（全ページ）','selectAll','','small',!vs.length)+B('表示ページを選択','selectPage','','small',!vs.length)+B('選択解除','clearChecks','','small',!cs.length)+'</div><div class="toolbar edit-toolbar">'+B('選択写真の場所を変更','place','selected','small',!isSynthetic||!cs.length||view==='retired')+B('発見記録を作成','group','new','small',!isSynthetic||!cs.length||view==='retired')+B('既存の発見記録に追加','chooseGroup','','small',!isSynthetic||!cs.length||!edit().groups.length||view==='retired')+B(view==='excluded'?'除外から戻す':'整理対象から除外','exclude','','small',!isSynthetic||!cs.length||view==='retired')+'</div></div>'+
 pager(vs.length)+'<div class="cards">'+vs.slice(page*PAGE,(page+1)*PAGE).map(p=>{
  let c=pcands(p),m=membership(p),pl=pplace(p);
  return '<article class="card '+(p.id===sel?'focus':'')+(view==='retired'?' retired':'')+'" data-act="photo" data-arg="'+esc(p.id)+'">'+img(p)+'<input type="checkbox" class="photoCheck" data-id="'+esc(p.id)+'" aria-label="'+esc(label(p))+' 選択" '+(checks.has(p.id)?'checked':'')+'><span class="tag">'+esc(p.time||'時刻不明')+'</span><div class="info"><b title="'+esc(label(p))+'">'+esc(label(p))+'</b>'+flag(NAME_STATE[p.nameState]||'要確認',p.nameState==='confirmed_named_mushroom'?'confirmed':'candidate')+'<span class="loc '+(!pl?'unregistered':'')+'">'+esc(locText(p))+'</span>'+(c.length&&!pl?'<small title="'+esc(c.map(c=>c.label).join('・'))+'">候補：'+esc(c.map(c=>c.label).join('・'))+'</small>':'')+sm(m?'発見登録済':proposal(p)?'発見整理候補':'発見未登録')+'</div></article>'
 }).join('')+'</div>'+(vs.length?'':'<div class="empty">該当する写真はありません。</div>')+pager(vs.length)+'</main>'
}
function details(){
 let p=get(sel);if(!p)return '<section id="right"><h2>写真の詳細</h2><p class="muted">写真を選択してください。</p></section>';
 let c=pcands(p),m=membership(p),aa=A(),q=proposal(p),cases=new Map(S().snapshot.cases.map(c=>[c.id,c]));
 return '<section id="right"><div class="line"><h2>写真の詳細</h2>'+B('拡大','zoom','','quiet small')+'</div>'+img(p,'hero')+'<h2 class="detailsHeading v">'+esc(label(p))+'</h2>'+flag(NAME_STATE[p.nameState]||'要確認',p.nameState==='confirmed_named_mushroom'?'confirmed':'candidate')+
 '<dl class="detail-list"><dt>撮影日</dt><dd>'+esc(p.date||'不明')+'　'+esc(p.dateSource==='published_exif_date'?'公開Exif日付':p.dateSource==='synthetic'?'合成':'取得なし')+'</dd><dt>撮影時刻</dt><dd>'+esc(p.time||'不明')+'</dd><dt>カメラ</dt><dd>'+esc(p.camera||'不明')+'</dd><dt>図鑑ID・学名（参照）</dt><dd>'+esc(p.guideId||'未関連')+'<br>'+esc(p.scientific||'不明')+'</dd></dl><div class="block"><div class="line"><h3>探索場所</h3>'+flag(locText(p),pplace(p)?'confirmed':'unregistered')+'</div>'+
 (pplace(p)?sm('根拠：'+pplace(p).basis):'')+c.map(v=>'<div class="basis"><strong>'+esc(v.label)+' '+flag(v.kind,'gray')+'</strong>'+sm(v.basis+'・未確認')+sm(v.title)+'</div>').join('')+(c.length?'':sm('公開情報から候補を抽出できませんでした'))+
 '<p class="meta-note">候補は記事単位の根拠です。写真の発見地点ではありません。</p>'+B('個別の場所を変更','place','single','full small',!isSynthetic||view==='retired')+'</div>'+
 '<div class="block"><h3>発見記録</h3><p>'+esc(m?m.name+'（'+m.ids.length+'枚）':q?'整理候補あり・未確定':'発見未登録')+'</p>'+(q?sm(q.basis):'')+(isSynthetic&&m?B('発見記録を編集','group',m.id,'full small'):B('選択写真から発見記録を作成','group','single','full small',!isSynthetic||view==='retired'))+'</div>'+
 '<div class="block"><h3>掲載記事・写真の根拠</h3>'+p.articles.map(l=>{let a=aa.get(l.articleId);return '<div class="basis"><strong>'+esc(a?.title??'掲載終了・詳細不明')+'</strong>'+sm('公開日：'+(a?.published?.slice(0,10)||'不明')+' ／ 台帳順 '+(l.position??'不明'))+'<div class="sourceLink">'+esc(a?.url??'')+'</div></div>'}).join('')+
 p.research.map(l=>'<div class="basis">'+flag('研究室','candidate')+esc(cases.get(l.caseId)?.name??l.caseId)+sm(cases.get(l.caseId)?.state??'名称未確定')+'</div>').join('')+p.best.map(l=>flag('Best Shot','gray')).join('')+
 '<details class="v"><summary>写真ID・公開URL</summary><div class="codebox">'+esc(p.id)+'<br>'+esc(p.url)+'</div></details></div></section>'
}
function pageSide(title,copy,extra=''){return '<aside id="left"><h2>'+esc(title)+'</h2><p class="muted">'+esc(copy)+'</p>'+extra+'</aside>'}
function groupsView(){
 let qs=S().snapshot.proposals.filter(q=>q.photos.some(id=>get(id))&&(!query||q.photos.some(id=>NORM(get(id)?.label).includes(NORM(query)))));
 let gg=isSynthetic?edit().groups.filter(g=>!query||NORM(g.name).includes(NORM(query))):[];
 return pageSide('発見記録','写真の枚数と発見件数は別。自動確定は行いません。','<input class="sideSearch" id="search" value="'+esc(query)+'" placeholder="キノコ名を検索">')+'<main class="tabpage"><h1>発見記録と整理候補</h1><p>公開記事の隣接写真・研究ケースを根拠に提示します。同種・同日でも別の発見かもしれません。</p><div class="statGrid"><div class="stat"><b>'+gg.length+'</b>登録済み発見</div><div class="stat"><b>'+qs.length+'</b>未確定候補</div><div class="stat"><b>'+qs.reduce((n,q)=>n+q.photos.length,0)+'</b>候補写真</div><div class="stat"><b>不明</b>個体数</div></div>'+
 gg.map(g=>'<div class="box proposal"><div><h3>'+esc(g.name)+'　'+g.ids.length+'枚</h3><div class="miniShots">'+g.ids.slice(0,4).map(id=>get(id)?img(get(id)):'').join('')+'</div></div>'+B('発見記録を編集','group',g.id,'small')+'</div>').join('')+
 qs.map(q=>'<div class="box proposal"><div><h3>'+esc(get(q.photos[0])?.label??'名称未確認')+'　'+q.photos.length+'枚</h3><p class="meta-note">'+esc(q.basis)+'</p><div class="miniShots">'+q.photos.slice(0,5).map(id=>get(id)?img(get(id)):'').join('')+'</div></div>'+B(isSynthetic?'候補を確認して作成':'候補写真を確認','proposal',q.id,'small')+'</div>').join('')+'</main>'
}
function placesView(){
 let entries=isSynthetic?FIXED_PLACES.map((name,i)=>({name,photos:allRows().filter(p=>pplace(p)?.place===i)})):[];
 let ccount=rows().filter(p=>pcands(p).length).length;
 return pageSide('場所一覧','手動で確認した範囲と記事の候補を混同しません。')+'<main class="tabpage"><h1>場所一覧</h1><p>場所登録だけで撮影写真を確認できます。発見記録を作成しても発見地点は自動確定しません。</p>'+(isSynthetic?'<div class="box"><h2>架空の探索範囲図</h2><div class="locmap">'+entries.map(e=>'<div class="area '+(!e.photos.length?'off':'')+'">'+esc(e.name)+'<br>'+e.photos.length+'枚</div>').join('')+'</div><p class="meta-note">模式図・実地形ではありません。範囲中心を撮影地点にしません。</p></div>'+entries.map(e=>'<div class="box"><h3>'+esc(e.name)+'　'+e.photos.length+'枚</h3><p>関連する発見記録 '+new Set(e.photos.map(p=>membership(p)?.id).filter(Boolean)).size+'件</p><div class="miniShots">'+e.photos.slice(0,5).map(p=>img(p)).join('')+'</div></div>').join(''):'<div class="notice warn"><strong>非公開場所の登録は未解禁</strong><p>実地図や地点座標は表示しません。公開候補あり '+ccount+'枚。実際の場所はユーザーの確認後に登録できる設計です。</p></div>')+'</main>'
}
function diffView(){
 return pageSide('差分取り込み','公開取得処理は別工程。オフラインファイルだけを読み込みます。')+'<main class="tabpage"><h1>公開スナップショットの更新</h1><div class="box"><h2>現在の版</h2><p>'+esc(S().snapshot.revision)+'</p><p>'+rows().length+'枚、公開記事 '+S().snapshot.articles.length+'件、掲載終了保留 '+Object.keys(S().archive).length+'枚</p>'+ (isSynthetic?B('合成の新規記事・編集・削除を試す','sampleDiff','','primary',S().snapshot.revision==='synthetic-2'):B('公開スナップショット JSON を選ぶ','readSnapshot','','primary'))+' '+B('前回の版へ戻す','rollback','','small',!rollback)+'<p class="meta-note">'+(isSynthetic?'合成編集の場所・発見記録は保持。':'公開版は一時閲覧。編集データや位置情報は読み込みません。')+'</p></div>'+
 (pending?'<div class="box"><h2>反映前の差分確認</h2><div class="diff-grid">'+[['add','追加写真'],['remove','掲載終了・保留'],['change','更新写真'],['names','名称・同定変更'],['articleChanges','記事追加・編集'],['articleRemoved','記事終了']].map(([k,v])=>'<div class="stat"><b>'+pending.diff[k].length+'</b>'+v+'</div>').join('')+'</div><p>既存の登録情報は上書きしません。掲載終了は保留台帳に残します。同一ID・URLの競合、欠損版、不明な項目は反映しません。</p>'+B('確認して反映する','applyDiff','','primary')+' '+B('キャンセル','cancelDiff')+'</div>':'')+'<div class="box"><h2>取り込みの制約</h2><p>公開 JSON の内容だけを検査します。新しい画像は開発側でメタデータ除去済みサムネイルを生成した配布物に置き換えてください。未収録画像は「サムネイルなし」と表示します。署名検証・本番自動同期は未実装です。</p></div></main>'
}
function originalView(){
 return pageSide('元写真から追加','必要な写真だけを補完。通常は不要です。')+'<main class="tabpage"><h1>元写真から追加</h1><div class="box"><h2>従来の写真整理ツール</h2><p>元写真のフォルダー、ExifTool CSV・JSON、Preview 3 SQLite、RAW/JPEGペア、連写・重複、画像照合、日付補正、場所と発見記録の既存機能を保持しています。</p><p>別タブで従来の合成試験・一時閲覧ツールを開きます。実写真の永続保存やGPS取得は行いません。新しいブログ優先画面への実データ統合は次工程です。</p><div class="actions"><a href="legacy/index.html" target="_blank" rel="noopener">元写真の整理ツールを開く</a></div></div>'+
 '<div class="box"><h2>重複を作らない補完の試験</h2><p>同じ撮影のRAW/JPEGは一つの元写真組。同一写真が掲載済みなら紐づけだけ行い、発見や掲載写真を増やしません。未掲載だけを追加候補にします。</p>'+(isSynthetic?B('合成RAW/JPEGを掲載写真に紐づける','linkRaw','','primary',!!edit().links['syn-raw-pair'])+' '+B('未掲載の合成写真を追加する','addRaw','','small',edit().supplement)+sm('紐づけ済み '+Object.keys(edit().links).length+'組 / 未掲載追加 '+(edit().supplement?1:0)+'枚'):B('合成編集試験に切り替える','switch','','primary'))+'</div></main>'
}
const GUIDE_SECTIONS=[
 ['start','最初に','通常は「ブログ掲載写真」から始めます。名前、公開Exif日付、記事情報を取得済みです。公開日・URLの日時を撮影日としません。撮影時刻不明は不明のまま。'],
 ['place','場所を整理','撮影日を選び、場所未登録・場所候補ありで絞ります。右側の根拠を確認します。合成編集試験では「日単位の場所を登録」または「選択写真の場所を変更」で架空範囲を登録できます。午前・午後・任意時間は時刻のある写真だけ対象です。'],
 ['group','発見記録','発見記録・候補では記事内の並びや研究ケースから候補を表示します。同じ名前・同日でも自動統合しません。写真を選択して「発見記録を作成」。追加は「既存の発見記録に追加」。場所だけ登録しても場所一覧に反映します。'],
 ['update','新規記事','「差分取り込み」で公開データ生成済みJSONを選び、追加・編集・掲載終了を確認して反映。反映前に取り消せます。前回版へ戻せます。更新後の新規画像は次回配布物に含めます。'],
 ['original','元写真から追加','通常は元写真フォルダー不要。「元写真から追加」で従来の整理ツールを開けます。既存のCSV、RAW/JPEG組、画像照合、一時閲覧を維持。同じ写真の再登録を避けるため、合成の紐づけと未掲載追加を試せます。'],
 ['privacy','保存とGPS','現在は公開情報閲覧と合成編集試験だけです。詳細な探索場所、実GPS、個人情報は入力しないでください。合成編集はブラウザ内だけに保存。GPS自動照合、暗号化、実地形、スマートフォン転送、実データ保存は後続工程です。'],
 ['backup','合成編集の保存・復元','合成編集のバックアップは合成モードのみ。別フォルダーのfile://保存領域はブラウザーによって異なります。公開データと実写真は編集保存しません。元写真は変更しません。']
];
function guideView(){return pageSide('使い方ガイド','オフライン閲覧。作業状態は維持します。',B('元の画面に戻る','guideBack','','primary full')+GUIDE_SECTIONS.map(([id,title])=>B(title,'guideJump',id,'guide-nav')).join(''))+'<main class="tabpage"><div class="guide"><h1>使い方ガイド</h1><p>ブログ掲載写真優先・Ver.1.2</p><div class="guideFlow"><div><b>1　撮影日</b><br>ブログ掲載写真から選ぶ</div><div><b>2　場所候補</b><br>根拠を確認する</div><div><b>3　発見記録</b><br>必要に応じて整理する</div></div>'+GUIDE_SECTIONS.map(([id,title,copy])=>'<div class="box" id="g-'+id+'"><h2>'+esc(title)+'</h2><p>'+esc(copy)+'</p></div>').join('')+(isSynthetic?'<div class="box"><h2>合成データ管理</h2>'+B('合成編集バックアップを保存','backup','','small')+' '+B('合成編集バックアップを読み込む','restore','','small')+'</div>':'')+'</div></main>'}
function render(reset=false){
 let left=document.querySelector('#left')?.scrollTop??0,center=document.querySelector('#center')?.scrollTop??0,right=document.querySelector('#right')?.scrollTop??0;
 heading();let content=tab===0?sidebar()+list()+details():tab===1?groupsView():tab===2?placesView():tab===3?diffView():tab===4?originalView():guideView();
 $('app').className=tab===0?'':'other';$('app').innerHTML=content;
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
 placeDraft={ids:ps.map(p=>p.id),basis,arg};
 openDialog('探索範囲の登録・変更', '<p>'+ps.length+'枚が対象です。架空の探索範囲のみ。'+(arg==='day'?'個別・時間帯の登録は保持します。':'')+'</p><div class="locmap">'+FIXED_PLACES.map((p,i)=>'<div class="area">'+esc(p)+'</div>').join('')+'</div><div class="stack">'+FIXED_PLACES.map((p,i)=>B((edit().favorites.includes(i)?'★ ':'')+p,'applyPlace',i)).join('')+B('場所不明として確認済みにする','applyPlace',-1)+'</div><div class="toolbar">'+FIXED_PLACES.map((p,i)=>B((edit().favorites.includes(i)?'★解除 ':'☆登録 ')+p,'favorite',i,'small')).join('')+'</div>')
}
function groupDialog(ids,gid=null,proposalMode=false){
 if(!isSynthetic||!ids.length)return;
 let old=gid?edit().groups.find(g=>g.id===gid):null;
 let eligible=ids.filter(id=>get(id)&&(!membership(get(id))||membership(get(id)).id===gid)&&!edit().excluded.includes(id)&&!S().archive[id]);
 if(old)eligible=[...new Set([...old.ids,...eligible])];
 if(!eligible.length){toast('登録済みの別記録を自動統合しません');return}
 groupDraft={ids:eligible,gid,oldIds:old?.ids??[],proposalMode};
 let options=SYN_NAMES.map(n=>'<option '+(n===(old?.name??get(eligible[0])?.label)?'selected':'')+'>'+esc(n)+'</option>').join('');
 openDialog(old?'発見記録を編集・追加':'発見記録を作成','<p id="groupCount">'+eligible.length+'枚を1件にまとめます。別記録は統合しません。個体数は不明のまま。</p><div class="members groupPreview">'+eligible.map(id=>'<label class="memberCard">'+img(get(id))+'<input type="checkbox" class="gcheck" data-id="'+esc(id)+'" checked> '+esc(label(get(id)))+'</label>').join('')+'</div><label>キノコ名（合成候補）<select id="groupName">'+options+'</select></label>'+B('この内容で登録','saveGroup','','primary full')+(old?B('発見記録自体を解除する','deleteGroup',gid,'danger small'):'')+'<p>元写真は変更・削除しません。</p>',true)
}
function loadPending(next){
 if(!isSynthetic)validatePublic(next);
 pending=applySnapshot(S().snapshot,next,S().archive,isSynthetic?edit():{});
 if(!isSynthetic&&pending.diff.remove.length>Math.max(50,rows().length/3)){pending=null;throw Error('大量の掲載終了候補：不完全版の可能性があるため反映を停止')}
 tab=3;render();
}
function downloadBackup(){let o={format:'kinoko-v12-synthetic-state-1',revision:S().snapshot.revision,edits:edit()},u=URL.createObjectURL(new Blob([JSON.stringify(o,null,2)],{type:'application/json'}));let a=document.createElement('a');a.href=u;a.download='kinoko-v12-synthetic.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
document.addEventListener('click',e=>{
 let b=e.target.closest('[data-act]');if(!b||b.disabled||e.target.classList.contains('photoCheck'))return;
 let a=b.dataset.act,v=b.dataset.arg;
 try{
  if(a==='tab'){setTab(+v);return}
  if(a==='day'){chooseDay(v);return}
  if(a==='filter'){setView(v);return}
  if(a==='time'){time=v;resetSelection();render(true);return}
  if(a==='applyTime'){let x=$('from').value,y=$('to').value;if(!x||!y||x>y){toast('開始時刻と終了時刻を確認してください');return}start=x;end=y;resetSelection();render(true);return}
  if(a==='clearFilters'){query='';time='all';setView('all');return}
  if(a==='photo'){sel=v;render();return}
  if(a==='pager'){page+=Number(v);render(true);return}
  if(a==='selectAll'){effectiveVisible().forEach(p=>checks.add(p.id));render();return}
  if(a==='selectPage'){effectiveVisible().slice(page*PAGE,(page+1)*PAGE).forEach(p=>checks.add(p.id));render();return}
  if(a==='clearChecks'){checks.clear();render();return}
  if(a==='zoom'){let p=get(sel);if(p)openDialog(label(p),img(p,'previewSrc')+sm(isSynthetic?'合成画像':'メタデータ除去済み公開サムネイル。原画ではありません。'),true);return}
  if(a==='close'){close();return}
  if(a==='switch'){setMode(!isSynthetic);return}
  if(a==='place'){placeDialog(v);return}
  if(a==='favorite'&&isSynthetic){let i=Number(v);edit().favorites=edit().favorites.includes(i)?edit().favorites.filter(x=>x!==i):[...edit().favorites,i];saveSynth();placeDialog(placeDraft.arg);return}
  if(a==='applyPlace'&&isSynthetic&&placeDraft){let x=Number(v);for(let id of placeDraft.ids){if(placeDraft.arg==='day'&&edit().locations[id]&&edit().locations[id].basis!=='日単位')continue;edit().locations[id]={place:x,basis:x===-1?'確認済み不明':placeDraft.basis}}saveSynth();close();render();toast('合成の探索範囲を登録しました');return}
  if(a==='group'){if(!isSynthetic)return;if(v==='new')groupDialog(selectedRows().map(p=>p.id));else if(v==='single')groupDialog([sel]);else groupDialog(edit().groups.find(g=>g.id===v)?.ids??[],v);return}
  if(a==='chooseGroup'&&isSynthetic){openDialog('追加先の発見記録','<div class="stack">'+edit().groups.map(g=>B(g.name+' / '+g.ids.length+'枚','addGroup',g.id)).join('')+'</div>');return}
  if(a==='addGroup'&&isSynthetic){groupDialog(selectedRows().map(p=>p.id),v);return}
  if(a==='proposal'){let q=S().snapshot.proposals.find(x=>x.id===v);if(!q)return;if(isSynthetic)groupDialog(q.photos,null,true);else openDialog('発見整理候補（未確定）','<p>'+esc(q.basis)+'</p><div class="members">'+q.photos.map(id=>'<div class="memberCard">'+img(get(id))+sm(label(get(id)))+'</div>').join('')+'</div>',true);return}
  if(a==='saveGroup'&&isSynthetic&&groupDraft){let ids=[...document.querySelectorAll('.gcheck:checked')].map(x=>x.dataset.id);if(!ids.length){toast('1枚以上を選んでください');return}let name=$('groupName').value;let id=groupDraft.gid??'syn-group-'+(++edit().counter);edit().groups=edit().groups.filter(g=>g.id!==id);edit().groups.push({id,ids,name,count:null});saveSynth();close();render();toast('発見記録を保存しました');return}
  if(a==='deleteGroup'&&isSynthetic){if(confirm('発見記録を解除します。写真と探索場所は維持されます。')){edit().groups=edit().groups.filter(g=>g.id!==v);saveSynth();close();render()}return}
  if(a==='exclude'&&isSynthetic){let ids=selectedRows().map(p=>p.id);if(!ids.length)return;if(confirm(ids.length+'枚を'+(view==='excluded'?'整理対象に戻す':'整理対象から除外')+'。元写真は変更しません。')){edit().excluded=view==='excluded'?edit().excluded.filter(id=>!ids.includes(id)):[...new Set([...edit().excluded,...ids])];saveSynth();resetSelection();render()}return}
  if(a==='readSnapshot'&&!isSynthetic){$('snapshotInput').click();return}
  if(a==='sampleDiff'&&isSynthetic){loadPending(syntheticDataset(2,edit().supplement));return}
  if(a==='cancelDiff'){pending=null;render();return}
  if(a==='applyDiff'&&pending){rollback={snapshot:S().snapshot,archive:S().archive};if(isSynthetic){syntheticState={snapshot:pending.snapshot,archive:pending.archive,edits:pending.edits};saveSynth()}else publicState={snapshot:pending.snapshot,archive:pending.archive};pending=null;resetSelection();render();toast('差分を反映しました');return}
  if(a==='rollback'&&rollback){let now=S();if(isSynthetic){syntheticState={...now,...rollback};saveSynth()}else publicState=rollback;rollback=null;pending=null;resetSelection();render();toast('前回のスナップショットに戻しました。登録情報は保持します');return}
  if(a==='linkRaw'&&isSynthetic){edit().links['syn-raw-pair']='syn-photo-0';saveSynth();render();return}
  if(a==='addRaw'&&isSynthetic&&!edit().supplement){edit().supplement=true;let rev=S().snapshot.revision==='synthetic-1'?1:2;syntheticState.snapshot=syntheticDataset(rev,true);saveSynth();render();return}
  if(a==='guideBack'){tab=lastTab;render();return}
  if(a==='guideJump'){$('g-'+v)?.scrollIntoView({block:'start'});return}
  if(a==='backup'&&isSynthetic){downloadBackup();return}
  if(a==='restore'&&isSynthetic){$('syntheticBackup').click();return}
 }catch(err){toast(err.message||'操作できませんでした')}
});
$('switchMode').onclick=()=>setMode(!isSynthetic);
document.addEventListener('change',async e=>{
 let t=e.target;
 if(t.classList.contains('photoCheck')){if(t.checked)checks.add(t.dataset.id);else checks.delete(t.dataset.id);sel=t.dataset.id;render();return}
 if(t.classList.contains('gcheck')){$('groupCount').textContent=document.querySelectorAll('.gcheck:checked').length+'枚を1件にまとめます。別記録は統合しません。';return}
 if(t.id==='snapshotInput'&&t.files?.[0]){try{check(!isSynthetic&&t.files[0].size<=12_000_000,'公開スナップショットのみ');loadPending(JSON.parse(await t.files[0].text()))}catch(err){pending=null;render();toast('反映しません：'+err.message)}finally{t.value=''};return}
 if(t.id==='syntheticBackup'&&t.files?.[0]){try{check(isSynthetic&&t.files[0].size<100000);let x=JSON.parse(await t.files[0].text());strict(x,['format','revision','edits']);check(x.format==='kinoko-v12-synthetic-state-1'&&['synthetic-1','synthetic-2'].includes(x.revision));let ed=validEdits(x.edits);let v=x.revision==='synthetic-1'?1:2;check(confirm('合成編集を置き換えます。'));syntheticState=applySnapshot(syntheticDataset(1,ed.supplement),syntheticDataset(v,ed.supplement),{},ed);saveSynth();render();toast('合成編集を復元しました')}catch(err){toast('復元しません：'+err.message)}finally{t.value=''}}
});
document.addEventListener('compositionstart',e=>{if(['search','dayQuery'].includes(e.target.id))composing=true});
document.addEventListener('compositionend',e=>{composing=false;handleInput(e.target)});
function handleInput(t){if(composing)return;if(t.id==='search'){query=t.value;resetSelection();withFocus('search',query,()=>render(true))}if(t.id==='dayQuery'){dayQuery=t.value;withFocus('dayQuery',dayQuery,()=>render())}}
document.addEventListener('input',e=>{if(!e.isComposing)handleInput(e.target)});
async function boot(){
 let logo=$('logo').getContext('2d');logo.scale(2,2);logo.fillStyle='#18593f';logo.beginPath();logo.roundRect(0,0,44,44,13);logo.fill();logo.fillStyle='#fff8e7';logo.beginPath();logo.moveTo(7,23);logo.bezierCurveTo(7,2,36,1,37,23);logo.quadraticCurveTo(23,28,7,23);logo.fill();logo.beginPath();logo.moveTo(19,26);logo.lineTo(25,26);logo.lineTo(28,35);logo.quadraticCurveTo(21,39,16,35);logo.fill();logo.fillStyle='#317455';for(let [x,y] of [[15,18],[22,13],[29,19]]){logo.beginPath();logo.arc(x,y,2,0,7);logo.fill()}
 loadSynth();render(true);
 try{let src=new Image();src.src=ATLAS;await src.decode();for(let i=0;i<16;i++){let c=document.createElement('canvas');c.width=380;c.height=252;c.getContext('2d').drawImage(src,i%4*384+2,Math.floor(i/4)*256+2,380,252,0,0,380,252);syPics.push(c.toDataURL('image/jpeg',.88))}if(isSynthetic)render()}catch{}
}
boot();
