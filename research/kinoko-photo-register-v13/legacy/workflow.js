let epoch=0;
'use strict';
let editing=null,obsIds=[],candidates=[],compareId,compareIndex;
let obsMode='',pendingIds=[];
function observe(scope){
 let g=group(selected),ids=scope==='edit'?(db.obs.get(g?.id)?.ids||[]):targets(scope);
 if(!need(ids)||ids.some(id=>state.exclude[id]))return flash('対象写真を確認してください');
 if(scope==='edit'){editing=db.obs.get(g.id);obsMode='edit'}else{if(ids.some(id=>db.obs.has(id)))return flash('グループありの写真を外してから新規作成してください');editing=null;obsMode='new'}
 obsIds=[...ids];renderObs()
}
function addObs(scope){
 pendingIds=targets(scope);if(!need(pendingIds)||pendingIds.some(id=>state.exclude[id]||db.obs.has(id)))return flash('グループなしの写真を選択してください');
 if(!state.obs.length)return flash('先に写真をまとめてください');
 modal('グループに追加　'+pendingIds.length+'組','<label>追加先を検索<input id="addSearch" placeholder="例：べに"></label><div id="addList"></div>');
 function refresh(){let list=state.obs.filter(o=>matches(o.name+' '+o.note,$('addSearch').value));$('addList').innerHTML=small(list.length+'件')+'<div class="stack">'+list.slice(0,100).map(o=>button('#'+o.id+' '+o.name+' / '+o.ids.length+'組 / '+fmt(group(o.ids[0]).day),'chooseObs',o.id)).join('')+'</div>'+small(list.length>100?'先頭100件。検索で絞り込んでください。':'')}
 searchInput('addSearch',refresh);refresh()
}
function chooseObs(id){editing=state.obs.find(o=>o.id===id);if(!editing||pendingIds.some(id=>db.obs.has(id)))return;obsMode='add';obsIds=[...editing.ids,...pendingIds];renderObs()}
function renderObs(){
 const o=editing||{},n=o.name||state.links[obsIds[0]]?.name||'',prev=new Set(o.ids||[]);
 modal(obsMode==='new'?'写真をまとめる':obsMode==='add'?'グループに追加':'グループを編集',
 '<p id="obsSummary"></p><div class="members">'+obsIds.map(id=>'<label class="memberCard">'+img(group(id))+'<span><input type="checkbox" class="member" value="'+esc(id)+'" checked '+(obsMode==='add'&&prev.has(id)?'disabled':'')+'> '+esc(group(id).time)+'</span>'+small(group(id).p.file)+small(prev.has(id)?'登録済み':'追加対象')+'</label>').join('')+'</div>'+
 '<label>キノコ名（空欄は不明）<input list="names" id="species" maxlength="80" value="'+esc(n)+'"></label><div id="nameHints"></div><label>個体数（未確認は空欄）<input type="number" id="count" min="1" max="99999" step="1" value="'+esc(o.count)+'"></label><label>グループメモ<textarea id="note" maxlength="600" rows="3">'+esc(o.note)+'</textarea></label>'+
 '<p class="muted">写真の場所は維持します。1件の写真グループは個体数を意味しません。チェックを外すと対象から外れます。元写真は変更・削除しません。</p><div class="btns">'+(obsMode==='edit'?button('グループ自体を解除','unobserve','','danger'):'')+button(obsMode==='add'?'このグループに追加':obsMode==='edit'?'変更を保存':'この内容で登録','saveObs','','primary')+'</div>',true);
 function update(){let count=document.querySelectorAll('.member:checked').length;$('obsSummary').textContent=obsMode==='add'?'追加先 #'+o.id+' '+o.name+'：'+o.ids.length+'組 → '+count+'組':obsMode==='edit'?'グループ #'+o.id+'：'+o.ids.length+'組 → '+count+'組':'選択した'+count+'組を1件にまとめる';$('dialog').querySelector('[data-a=saveObs]').disabled=!count||obsMode==='add'&&count===o.ids.length}
 for(let el of document.querySelectorAll('.member'))el.onchange=update;update();
 function hints(){let q=$('species').value;if(!q.trim()){$('nameHints').innerHTML='';return}let list=[...GUIDE.keys()].filter(x=>matches(x,q));$('nameHints').innerHTML=small(list.length+'名称候補')+list.slice(0,8).map(x=>button(x,'nameHint',x,'small')).join(' ')}
 searchInput('species',hints);hints();
 if(obsMode==='add')for(let el of ['species','count','note'])$(el).disabled=true
}
function saveObs(){
 let ids=[...document.querySelectorAll('.member:checked')].map(x=>x.value);
 if(!ids.length||!$('count').checkValidity())return alert('写真を選び、個体数は正の整数または空欄にしてください');
 if(ids.some(id=>!group(id)||state.exclude[id]||db.obs.has(id)&&db.obs.get(id)!==editing))return flash('別の写真グループに登録済みです');
 let name=$('species').value.trim()||'名前不明',n=$('count').value;
 if(obsMode==='edit'&&ids.length<editing.ids.length&&!confirm('グループから'+(editing.ids.length-ids.length)+'組の写真を外します。元写真は残ります。'))return;
 let o=editing||{id:++state.counter};if(!editing)state.obs.push(o);
 Object.assign(o,obsMode==='add'?{ids}:{ids,name,species:GUIDE.get(name)||null,note:$('note').value,count:n?+n:null});
 change('写真グループを登録しました')
}
function observations(){
 $('left').innerHTML='<h2>絞り込み</h2><label>キノコ名・メモ<input id="oreg" value="'+esc(oreg)+'" placeholder="名前で検索"></label><label>撮影日<input id="oday" value="'+esc(oday)+'" placeholder="例　2026-10"></label><label>探索場所<select id="oplace"><option value="">すべて</option><option value="-1">場所不明（確認済み）</option><option value="none">場所未登録</option>'+state.places.map((p,i)=>'<option value="'+i+'">'+esc(p.name)+'</option>').join('')+'</select></label>'+button('絞り込みを解除','resetObs','','full');
 $('oplace').value=oplace;
 function refresh(){
  oreg=$('oreg').value;oday=$('oday').value;oplace=$('oplace').value;
  let list=state.obs.filter(o=>matches(o.name+' '+o.note,oreg)&&o.ids.some(id=>{let g=group(id);return g.day.includes(oday.replaceAll('/','-'))&&(oplace===''||placeId(g)===(oplace==='none'?null:+oplace))})).reverse();
  opage=Math.max(0,Math.min(opage,Math.max(0,Math.ceil(list.length/20)-1)));$('mid').innerHTML=line('<h1>写真グループ</h1>',badge(list.length+'件'))+'<p class="muted">同じ写真グループに含まれる複数写真は1件として集計します。</p>'+list.slice(opage*20,opage*20+20).map(o=>{
   let gs=o.ids.map(group),g=gs[0];return '<button class="result" data-a="openObs" data-v="'+g.id+'">'+img(g)+'<span>'+esc(o.name)+small([...new Set(gs.map(x=>fmt(x.day)))].join('・')+'　'+[...new Set(gs.map(x=>locationLabel(x)))].join('・'))+small(o.note)+'</span>'+badge(gs.length+'組')+badge((o.count??'不明')+' 個体','gray')+'</button>'
  }).join('')+(list.length?pager(opage,list.length,20):'<div class="empty">該当する記録がありません。</div>');lazy($('mid'))
 }
 for(let k of ['oplace','oday','oreg'])searchInput(k,()=>{opage=0;refresh()});refresh()
}
function editDay(move){
 let ids=move?selectionIds():dayGroups().map(g=>g.id);if(!need(ids))return;
 modal(move?'選択写真だけ別の日付に移動':'探索日全体の日付を修正','<p>'+ids.length+'組が対象です。既存の探索日を選ぶと統合します。元写真の撮影日時・Exifは変更されません。確認だけの場合は同じ日付を指定してください。</p>'+
 '<label>移動先<select id="dest"><option value="">新しい日付を指定</option>'+db.days.filter(d=>d!==current).map(d=>'<option>'+esc(d)+'</option>').join('')+'</select></label>'+
 '<label>新しい撮影日<input type="date" id="newDay" value="'+esc(current.slice(0,10))+'"></label><label><input id="separate" type="checkbox"> 同じ日に別の探索記録を作成</label><label><input type="checkbox" id="correct"> この日付が正しいことを確認しました</label><p class="muted">現在の各写真の場所を引き継ぎます。</p>'+button('変更する','applyDay',move?'move':'day','primary full'))
}
function applyDay(mode){
 let d=$('dest').value||$('newDay').value;if(!d)return alert('移動先を指定してください');
 if(!/^\d{4}-\d\d-\d\d(?: · \d+)?$/.test(d))return alert('有効な日付を指定してください');if($('separate').checked)d=d.slice(0,10)+' · '+(++state.counter);
 let ids=mode==='day'?dayGroups().map(g=>g.id):selectionIds();
 for(let id of ids){
 if(d!==current){let p=placeId(group(id));if(p!==(state.days[d]?.place??null)){state.placesByGroup[id]=p;state.placeSources[id]='日付移動で維持'}state.moves[id]=d}
 if($('correct').checked)state.corrected[id]=d;else if(d!==current)delete state.corrected[id]
 }
 if(ids.length===dayGroups().length&&current!==d){if(!state.days[d]&&state.days[current])state.days[d]=state.days[current];delete state.days[current]}
 current=d;page=0;resetTime();view='すべて';change('探索日を変更しました')
}
const indexDay=new Map();
for(let b of PUBLIC){if(!indexDay.has(b.day))indexDay.set(b.day,[]);indexDay.get(b.day).push(b)}
function suggestions(g,search=''){
 if(!search&&g.cached&&g.epoch===epoch)return g.cached;

 let p=g.p,d=g.day.slice(0,10),q=isDemo?demoFP[p.pic]:p.fp,denied=state.deny[g.id]||[];
 let map=new Map(),key=normalize(search).trim();
 if(isDemo){
  for(let b of refs){let m=compare(q,b);if(m.grade!=='不一致')map.set(b.id,{...b,...m})}
 }else{
  for(let b of refs){
    let m=compare(q||{sha:p.sha},b);if(m.grade!=='不一致')map.set(b.id,{...b,...m})
  }
  if(!dateAlert(g))for(let b of indexDay.get(d)||[])if(!map.has(b.id)&&!refs.some(x=>x.id===b.id)&&!b.fps)map.set(b.id,{...b,grade:'日付のみ',score:200})
  if(key)for(let b of PUBLIC)if(!map.has(b.id))map.set(b.id,{...b,grade:'手動検索',score:300})
 }
 const results=[...map.values()].filter(b=>!denied.includes(b.id)&&(!key||matches([b.name,b.alt,b.title,b.id,b.caseId,b.species,b.url].join(' '),key))).sort((x,y)=>x.score-y.score);
 if(!search){g.cached=results;g.epoch=epoch}return results
}
function comparePhotos(id,n=0,search=''){
 compareId=id;let g=group(id),p=g.p,link=state.links[id];candidates=suggestions(g,search);n=Math.max(0,Math.min(candidates.length-1,n));compareIndex=n;
 let b=candidates[n],amb=b&&candidates.some(x=>x!==b&&x.score<130&&Math.abs(x.score-b.score)<=6);
 modal('掲載写真を比較',
 '<div class="split"><div><h3>元写真</h3>'+img(g,'hero v')+small(p.file+'　'+fmt(g.day))+'</div><div>'+line('<h3>'+(isDemo?'合成の掲載見本':'掲載候補')+'</h3>',b?badge(amb?'複数候補':b.grade,'warn'):'')+
 (b?((b.preview?'<img class="hero v" src="'+b.preview+'">':'<div class="empty">掲載画像なし。比較には公開JPEGフォルダーを読み込んでください。</div>')+'<strong>'+esc(b.name)+'</strong>'+small(b.title||'')+small('図鑑ID '+(b.species||'なし')+'　研究室 '+(b.caseId||'なし'))+'<details><summary>出典・識別情報</summary><div class="wrap">'+esc([b.id,b.url,b.article,b.alt].filter(Boolean).join('　'))+'</div></details>'):'<p>候補はありません。</p>')+'</div></div>'+
 (isDemo?small('合成見本と比較しています。実際の公開写真との一致を示すものではありません。'):'<div class="row"><input placeholder="名前・ID・URLで検索" id="blogQuery" value="'+esc(search)+'">'+button('検索','query')+'</div>')+
 (link?'<p>紐づけ済み　'+esc(link.name)+' '+button('紐づけを解除する','unlink','','small')+'</p>':'')+
 '<p class="muted">名前や日付だけで同じ写真とは判断できません。画像照合の根拠がある候補だけ紐づけできます。名称候補をグループ作成時に利用できます。既存名は変更せず、グループ数も増えません。</p>'+
 '<div class="btns">'+(n?button('前へ','candidate',n-1):'')+badge((b?n+1:0)+' / '+candidates.length,'gray')+(n+1<candidates.length?button('次へ','candidate',n+1):'')+(b?button('別の写真なので候補から外す','reject')+(['完全一致','有力候補','類似・要確認'].includes(b.grade)&&b.preview?button('同じ写真として紐づける','approve','','primary'):small('画像照合の根拠がないため紐づけ不可')):'')+((state.deny[id]||[]).length?button('除外した候補を再表示する','resetDeny'):'')+'</div>',true)
}
function review(){
 let suspect=db.groups.filter(dateAlert),dups=db.groups.filter(g=>g.items.some(p=>p.dup)),bursts=db.groups.filter(g=>g.burst===g.id);
 $('left').innerHTML='<h2>読み込み結果</h2><div class="stack">'+[['元写真',rows.length],['JPEG',rows.filter(p=>p.kind==='JPEG').length],['RAW',rows.filter(p=>p.kind==='RAW').length],['RAW・JPEG候補',db.pairCount],['撮影グループ',db.groups.length],['写真グループ',state.obs.length]].map(([k,n])=>line(k,'<b>'+num(n)+'</b>')).join('')+'</div><p>個体数はグループ登録時に入力した値だけを使用します。</p>';
 $('mid').innerHTML='<h1>確認が必要な写真</h1>'+[ ['日時の確認',suspect,suspect.reduce((n,g)=>n+g.items.length,0)+'枚　撮影日は自動補正しません'],['重複候補',dups,db.duplicates+'枚の余剰候補　'+rows.filter(p=>!p.sha).length+'枚はハッシュ未調査'],['連写・深度合成候補',bursts,'撮影対象は自動確定しません'] ].map(([t,gs,detail])=>'<div class="box"><h2>'+t+'　'+gs.length+'組</h2>'+small(detail)+[...new Set(gs.map(g=>g.day))].map(d=>{let a=gs.filter(g=>g.day===d);return button(fmt(d)+'　'+a.length+'組','openObs',a[0].id,'v')}).join(' ')+'</div>').join('')+
 '<div class="box"><h3>公開データ索引</h3><p>掲載写真 '+PUBLIC.length+'件　図鑑 '+GUIDE.size+'種　研究室 '+new Set(PUBLIC.map(b=>b.caseId).filter(Boolean)).size+'ケース</p>'+small('画像URLは文字列として照合にだけ使います。自動ダウンロードはありません。')+'</div>'
}

