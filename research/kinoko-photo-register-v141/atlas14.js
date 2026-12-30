'use strict';
const Field=(()=>{
 let key='motosu',practice=false,subset=[],draw=null,shown=[],take=24,filtered=[],starMode=false;
 const geo=()=>Private.data.geo;
 const catalog=()=>isSynthetic?geo().maps:Geo.init().maps;
 const places=()=>isSynthetic?geo().places:[];
 const byId=id=>places().find(p=>p.id===id);
 const options=(xs,k)=>xs.map(([id,v])=>'<option value="'+esc(id)+'" '+(k===id?'selected':'')+'>'+esc(v)+'</option>').join('');
 const mapOptions=()=>options(catalog().filter(m=>m.enabled).map(m=>[m.id,m.name]),key);
 const picture=p=>p.demo?'<img loading="lazy" src="thumbs/'+p.thumbKey+'.jpg" alt="'+esc(label(p))+'">':img(p);
 const source=()=>practice?PUBLIC_ROWS.map(p=>({...p,id:'demo-'+p.id,demo:true})):rows().filter(p=>!isSynthetic||!edit().excluded.includes(p.id));
 const entry=p=>!isSynthetic?null:(p.demo?geo().practice:edit().locations)[p.id];
 const title=p=>{const id=entry(p)?.place;return id===undefined?'場所未登録':id===-1?'場所不明（確認済み）':byId(id)?.name||FIXED_PLACES[id]||'未対応'};
 function reset(){practice=false;key=isSynthetic?geo().choices.at(-1)||'motosu':'motosu';subset=[];shown=[];filtered=[];draw=null;starMode=false}
 function record(action,total,ref=null){
  geo().changes.push({action,total,ref,at:new Date().toISOString()});geo().changes=geo().changes.slice(-200);
  saveSynth()
 }
 function choose(k){
  key=k;if(isSynthetic){geo().choices=[...geo().choices,k].slice(-20);saveSynth()}
 }
 function missing(){return isSynthetic&&geo().maps.some(m=>(!m.enabled||!Terrain.available(m.id))&&places().some(p=>p.map===m.id))}
 function editor(ps,basis,old=null){
  if(!isSynthetic||!Vault.active||(!ps.length&&!old))return;
  const baseSerial=Vault.serial;
  let prior=old||byId(entry(ps[0])?.place);
  let area=prior?.map||key;
  const usable=k=>catalog().some(m=>m.id===k&&m.enabled)&&Terrain.available(k);
  if(!usable(area))area=catalog().find(m=>usable(m.id))?.id;
  let pts=prior?.map===area?clone(prior.points):[],kind=prior?.kind||'point',redraw,matched=null;
  const count=ps.filter(entry).length;
  const common=ps.length?'<div class="target14"><b>'+esc(basis)+'　'+ps.length+'枚</b>　登録済み・不明 '+count+'枚<div class="sample14">'+ps.slice(0,10).map(picture).join('')+'</div>'+(count?'<label><input type="checkbox" id="skip14" '+(ps.length>1?'checked':'')+'> 登録済み・不明を除く</label>':'')+'</div>':'<p>お気に入りだけを更新し、過去の写真の名称・範囲は保持します。</p>';
  const refs=[...places()].reverse().sort((a,b)=>Number(geo().stars.includes(b.id))-Number(geo().stars.includes(a.id)));
  openDialog(old?'お気に入りを編集':'場所を登録・変更　｜　架空の場所だけ', '<div class="workspace14"><div><div class="line"><select id="area14">'+options(catalog().filter(m=>m.enabled).map(m=>[m.id,m.name]),area)+'</select><b>練習用・実際の発見場所ではありません</b></div><div id="draft14" class="terrain14"></div><div class="line"><span id="tip14"></span><button id="undo14">1点戻す</button><button id="reset14">描き直す</button></div></div><div class="form14">'+common+
   (old?'':'<label>お気に入り・以前の場所<select id="reuse14"><option value="">新しく指定</option>'+options(refs.map(p=>[p.id,(geo().stars.includes(p.id)?'★ ':'')+p.name+' ・ '+Geo.kinds[p.kind]+' #'+p.id.slice(1)]))+'</select></label>')+
   '<label>登録方法<select id="kind14">'+options(Object.entries(Geo.kinds).filter(([id])=>!old||id!=='unknown'),kind)+'</select></label><label id="radiusRow">半径（20〜3000 m）<input id="radius14" type="number" min="20" max="3000" value="'+(prior?.radius||300)+'"></label>'+
   '<div id="named14"><label>架空の場所名<input id="name14" maxlength="40" placeholder="例　練習の森" value="'+esc(prior?.name||'')+'"></label><label>練習メモ<input id="memo14" maxlength="120" placeholder="実際の情報は入力しない" value="'+esc(prior?.note||'')+'"></label>'+(old?'':'<label><input id="star14" type="checkbox"> お気に入りに追加</label>')+'</div><small id="error14" role="alert"></small><button class="primary full" id="apply14">'+(old?'お気に入りを更新':'内容を確認して登録')+'</button>'+
   (old?'':(count?'<button class="full" id="remove14">写真の場所登録を解除</button>':'')+'<details><summary>旧版の架空の場所</summary>'+FIXED_PLACES.map((p,i)=>B((edit().favorites.includes(i)?'★ ':'')+p,'applyPlace',i,'small')+B('☆切替','favorite',i,'small')).join('')+B('場所不明として確認済みにする','applyPlace',-1,'small')+'</details>')+'</div></div>',true);
  $('dialog').classList.add('edit14');$('dialog').scrollTop=0;
  const draft=()=>({id:'m'+(places().length+1),map:kind==='region'?null:area,points:['region','unknown'].includes(kind)?[]:pts,kind,radius:kind==='circle'?Number($('radius14').value):null,name:$('name14').value.trim(),note:$('memo14').value.trim(),accuracy:Geo.accuracy[kind],date:new Date().toISOString(),source:'synthetic-manual',confirmed:true,origin:old?.origin||'m'+(places().length+1)});
  function status(){
   let locate=!['region','unknown'].includes(kind);
   $('radiusRow').hidden=kind!=='circle';$('named14').hidden=kind==='unknown';
   $('undo14').hidden=kind!=='polygon';$('reset14').hidden=!locate;
   $('tip14').textContent=kind==='polygon'?'順に3〜40点をクリック（現在 '+pts.length+'点）':!locate?'座標は登録しません。':kind==='circle'?'中心をクリック。範囲全体を登録します。':'クリックで地点を指定。ドラッグで移動。';
   $('error14').textContent='';redraw?.()
  }
  function show(){
   redraw=null;$('draft14').textContent='地図管理で試験図を有効にしてください。';
   if(usable(area))redraw=Terrain.board($('draft14'),area,{markers:()=>{let p=draft();return p.points.length&&p.radius>=0&&p.radius<=3000?[{...p,draft:true}]:[]},choose:q=>{if(kind==='polygon'){if(pts.length<40)pts.push(q)}else pts=[q];matched=null;status()}});
   status()
  }
  $('kind14').onchange=e=>{kind=e.target.value;pts=[];matched=null;status()};
  $('area14').onchange=e=>{area=e.target.value;pts=[];matched=null;show()};
  $('undo14').onclick=()=>{pts.pop();matched=null;status()};$('reset14').onclick=()=>{pts=[];matched=null;status()};
  for(let id of ['name14','radius14','memo14'])$(id).oninput=()=>{matched=null;status()};
  if(!old)$('reuse14').onchange=e=>{
   const p=matched=byId(e.target.value);if(!p){pts=[];$('name14').value=$('memo14').value='';status();return}
   area=p.map||area;$('area14').value=area;kind=$('kind14').value=p.kind;pts=clone(p.points);$('radius14').value=p.radius||300;$('name14').value=p.name;$('memo14').value=p.note;show()
  };
  function assign(v,change='set',fresh=null){
   if(baseSerial!==Vault.serial||!Vault.active){$('error14').textContent='編集が変わりました。開き直してください。';return}
   const targets=ps.filter(p=>change==='clear'?entry(p):!$('skip14')?.checked||!entry(p));
   if(!targets.length){$('error14').textContent='対象がありません。除外のチェックを確認してください。';return}
   const n=targets.filter(entry).length;
   if(!confirm(targets.length+'枚の場所を'+(change==='clear'?'解除し、未登録に戻します':(fresh?.name||byId(v)?.name||FIXED_PLACES[v]||'場所不明')+' に設定します')+'。既存の変更 '+n+'枚。元写真は変更しません。'))return;
   if(fresh)geo().places.push(fresh);
   if(typeof v==='string'&&$('star14').checked&&!geo().stars.includes(v))geo().stars.push(v);
   for(const p of targets){
    const dest=p.demo?geo().practice:edit().locations;
    if(change==='clear')delete dest[p.id];
    else dest[p.id]={place:v,basis:p.demo?'模擬':v===-1?'確認済み不明':basis};
   }
   if(typeof v==='string'&&byId(v)?.map){key=byId(v).map;geo().choices=[...geo().choices,key].slice(-20)}
   record(change,targets.length,typeof v==='string'?v:null);close();render();toast(targets.length+'枚に反映しました')
  }
  if($('remove14'))$('remove14').onclick=()=>assign(null,'clear');
  $('apply14').onclick=()=>{
   if(baseSerial!==Vault.serial||!Vault.active){$('error14').textContent='編集が変わりました。開き直してください。';return}
   if(kind==='unknown')return assign(-1);
   if(places().length>=5000||(!old&&$('star14').checked&&geo().stars.length>=500)){$('error14').textContent='試験版の件数上限です。';return}
   const p=matched||draft();
   try{Geo.valid(p);check(!p.map||usable(p.map)&&$('draft14').querySelector('canvas')?.dataset.ready===p.map)}
   catch{$('error14').textContent='地図の読込、場所名、点数・交差、半径を確認してください。';return}
   if(old){
    if(!confirm('お気に入りを更新します。既存の写真に登録した内容は変わりません。'))return;
    geo().places.push(p);geo().stars=geo().stars.map(i=>i===old.id?p.id:i);record('edit',0,p.id);close();render()
   }else assign(p.id,'set',matched?null:p)
  };
  for(let el of $('dialog').querySelectorAll('[data-act=applyPlace],[data-act=favorite]')){
   if(ps[0]?.demo){el.closest('details').hidden=true;continue}
   el.onclick=e=>{e.stopPropagation();let i=+el.dataset.arg;
    if(el.dataset.act==='applyPlace')assign(i);
    else{edit().favorites=edit().favorites.includes(i)?edit().favorites.filter(x=>x!==i):[...edit().favorites,i];saveSynth();el.previousElementSibling.textContent=(edit().favorites.includes(i)?'★ ':'')+FIXED_PLACES[i]}
   }
  }
  show()
 }
 function statistics(ps){
  const ds=[...new Set(ps.map(p=>p.date).filter(Boolean))].sort();
  return ps.length+'枚 ・ '+ds.length+'日'+(ds.length?'　'+ds[0]+' 〜 '+ds.at(-1):'')
 }
 function list(){
  if(!isSynthetic)return '';
  let ps=source(),g=geo();
  return '<div class="box"><div class="line"><h2>お気に入りの場所</h2><small>'+(practice?'公開写真の練習':'合成写真')+'</small><button data-field="favmap">地図から選ぶ</button></div>'+sm('★を外しても写真と過去の範囲は残ります。更新前の登録は別の版として保持します。')+
   [...places()].reverse().sort((a,b)=>Number(g.stars.includes(b.id))-Number(g.stars.includes(a.id))).map(p=>{
    let fav=g.stars.includes(p.id),photos=ps.filter(v=>byId(entry(v)?.place)?.origin===p.origin);
    return '<div class="item14"><b>'+esc(p.name)+'　'+flag(Geo.kinds[p.kind])+'</b>'+sm((MAPS[p.map]?.title||'座標なし')+' #'+p.id.slice(1)+'　'+p.note)+sm('同じお気に入りの全版　'+statistics(photos))+
     '<button data-field="view" value="'+p.id+'">観察履歴</button><button data-field="star" value="'+p.id+'">'+(fav?'★ お気に入りから削除':'☆ お気に入りに追加')+'</button>'+(fav?'<button data-field="edit" value="'+p.id+'">名前・範囲を編集</button>':'')+'</div>'
   }).join('')+(!places().length?'<p>場所の登録時に「お気に入りに追加」を選んでください。</p>':'')+'</div>'
 }
 function management(){
  openDialog('オフライン地図管理','<p>同梱の公開試験図のみ。取得先への通信はありません。削除は一覧から外す操作です。別画面で地図を準備するには同梱の prepare.html を開きます。配布元の地図と写真の登録は残ります。</p>'+
   catalog().map(m=>{
    const p=MAPS[m.id];
    return '<div class="item14"><b>'+esc(p.title)+'</b>　'+flag(!m.enabled?'一覧から削除済み':!Terrain.available(m.id)?'ファイルなし':'オフライン収録')+'　'+(p.bytes/1024).toFixed(1)+' KiB　Z'+p.z+'　'+p.w*p.h+'枚　2026-12-30 版'+sm('西・南・東・北　'+p.bounds.join(' / '))+'<input maxlength="40" id="nm-'+m.id+'" value="'+esc(m.name)+'" '+(!isSynthetic?'disabled':'')+'>'+(isSynthetic?'<button data-field="rename" value="'+m.id+'">名前を変更</button><button data-field="toggle" value="'+m.id+'">'+(m.enabled?'一覧から削除':'一覧に戻す')+'</button>':'')+'<button data-field="check" value="'+m.id+'">照合</button></div>'
   }).join('')+'<label>試験図を検査して読み込む（.kmap）<input type="file" id="import14" accept=".kmap"></label><p id="result14" role="status">同じ版を再指定できます。ファイル名は保存しません。別途読み込んだ地図本体はこの起動中のみ利用できます。</p><details><summary>範囲と容量を見積もる</summary>表示中心は地図中央。指定した半径を囲むタイル数の概算です。取得は行いません。<br>半径 m <input id="estimate14" type="number" value="1500" min="100" max="5000"><select id="level14">'+[12,13,14,15,16].map(z=>'<option>Z'+z+'</option>').join('')+'</select><p id="size14"></p></details>',true);
  function estimate(){
   let r=+$('estimate14').value,z=+$('level14').value.slice(1),m=MAPS[key],lat=(m.bounds[1]+m.bounds[3])/2;
   let count=(Math.ceil(2*r/(40075016.686*Math.cos(lat*Math.PI/180)/2**z))+1)**2;
   $('size14').textContent=r>=100&&r<=5000?m.title+'　最大約 '+count+'枚 ・ 50 KiB/枚なら '+(count*50/1024).toFixed(1)+' MiB（標高と旧版を除く）':'100〜5000 m'
  }
  $('estimate14').oninput=$('level14').onchange=estimate;estimate();
  $('import14').onchange=async e=>{
   const out=$('result14'),file=e.target.files[0];e.target.value='';if(!file)return;out.textContent='地図を照合中…';e.target.disabled=true;
   try{let k=await Terrain.importFile(file);if(!out.isConnected)return;
    out.textContent=MAPS[k].title+' の全画像と標高を照合しました。'+(catalog().find(m=>m.id===k).enabled?'':'「一覧に戻す」で有効にします。');render()
   }catch{out.textContent='読み込み拒否。破損・未承認版・容量・形式を確認してください。旧版は保持しています。'}finally{e.target.disabled=false}
  }
 }

 function screen(){
  const s=source(),dates=[...new Set(s.map(p=>p.date).filter(Boolean))].sort().reverse();
  if(!catalog().some(m=>m.enabled&&m.id===key))key=catalog().find(m=>m.enabled)?.id||'motosu';
  const sel=(id,t,items)=>'<select aria-label="'+t+'" id="'+id+'"><option value="">'+t+'</option>'+options(items)+'</select>';
  return '<main class="mapmain"><div class="line"><h1>写真付き地図</h1><select aria-label="試験図" id="map14">'+mapOptions()+'</select><button data-field="manage">地図管理</button>'+(isSynthetic?'<button data-field="practice">'+(practice?'合成写真に戻る':'公開写真で練習')+'</button>':B('合成編集を試す','switch'))+'</div><div class="demo14">'+(practice?'公開写真を使った練習です。位置はすべて架空です。':isSynthetic?'合成写真・架空の位置だけで練習できます。':'公開写真の閲覧中。実際の撮影位置は表示しません。')+'　● 地点　▱ 範囲　数字は枚数</div><div id="board14" class="terrain14"></div><small id="bounds14"></small><small>国内詳細図　黄＝主要道、白＝一般道等、茶破線＝作業道等、赤破線＝歩道等、青＝水系。Map services and data available from U.S. Geological Survey, National Geospatial Program.</small></main>'+
  '<aside class="panel14"><div class="line"><h2>写真を探す</h2><button data-field="reset">絞り込み解除</button></div><div id="filters14"><input type="search" id="word14" placeholder="キノコ名・場所名で検索"><div class="line">'+
  sel('fstate','登録状況',[['set','場所登録済み'],['none','未登録'],['unknown','場所不明'],['flat','地図に出ない写真']])+sel('fdate','撮影日',dates.map(v=>[v,v]))+
  '</div><details><summary>年・月・期間・地域・お気に入りなど</summary><div class="sub14">'+sel('fy','年',[...new Set(dates.map(d=>d.slice(0,4)))].map(y=>[y,y+'年']))+sel('fm','月',Array.from({length:12},(_,i)=>[String(i+1).padStart(2,'0'),(i+1)+'月']))+'<label>開始<input type="date" id="ffrom"></label><label>終了<input type="date" id="fto"></label>'+sel('fkind','精度',Object.entries(Geo.accuracy))+sel('fregion','地域',Object.entries(MAPS).map(([k,p])=>[k,p.title]))+
  sel('fstar','お気に入り',isSynthetic?geo().stars.map(k=>[byId(k).origin,byId(k).name]):[])+sel('fsource','写真の種類',[['blog','ブログ掲載写真'],['raw','元写真']])+sel('fgroup','写真グループ',isSynthetic&&!practice?edit().groups.map(g=>[g.id,g.name]):[])+'</div></details></div><div id="matches14"></div></aside>'
 }
 const group=p=>p.demo?null:membership(p);
 function match(p,f){
  const v=entry(p),l=byId(v?.place),d=p.date||'',raw=!p.articles.length||isSynthetic&&!p.demo&&Object.values(edit().links).includes(p.id);
  return (!f.word14||NORM(label(p)+' '+title(p)).includes(f.word14))&&(!f.fdate||d===f.fdate)&&(!f.fy||d.startsWith(f.fy))&&(!f.fm||d.slice(5,7)===f.fm)&&(!f.ffrom||d>=f.ffrom)&&(!f.fto||d&&d<=f.fto)&&
   (!f.fstate||({set:v&&v.place!==-1,none:!v,unknown:v?.place===-1,flat:!l?.map||l.map!==key})[f.fstate])&&(!f.fregion||l?.map===f.fregion)&&(!f.fkind||(l?.kind||(v?.place===-1?'unknown':v?'region':''))===f.fkind)&&(!f.fsource||(f.fsource==='blog'?p.articles.length:raw))&&(!f.fgroup||group(p)?.id===f.fgroup)&&(!f.fstar||l?.origin===f.fstar)
 }
 function markers(){
  const counts=new Map();for(let p of filtered){let id=entry(p)?.place;if(id)counts.set(id,(counts.get(id)||0)+1)}
  return places().filter(p=>starMode?geo().stars.includes(p.id):counts.has(p.id)).map(p=>({...p,total:counts.get(p.id)||0}))
 }
 function results(){
  let f={};for(let e of $('filters14').querySelectorAll('input,select'))f[e.id]=NORM(e.value.trim());
  filtered=source().filter(p=>match(p,f));draw?.();
  shown=filtered.filter(p=>!subset.length||subset.includes(entry(p)?.place));
  const gs=new Set(shown.map(p=>group(p)?.id).filter(Boolean)),dates=[...new Set(shown.map(p=>p.date).filter(Boolean))].sort();
  const history=subset.map(byId).filter(Boolean);
  const details=history.map(p=>'<div class="place14"><b>'+esc(p.name)+'</b>　'+flag(Geo.kinds[p.kind])+' '+esc(p.accuracy)+(p.radius?' '+p.radius+' m':'')+sm(p.note)+'<button data-field="star" value="'+p.id+'">'+(geo().stars.includes(p.id)?'★ お気に入りから削除':'☆ お気に入りに追加')+'</button></div>').join('');
  $('matches14').innerHTML=(starMode?'<p>お気に入りの図形を選択してください。</p>':'')+
   (history.length?'<button data-field="all">← 全場所へ</button>'+details+'<h3>観察履歴</h3>':'')+'<div class="numbers14"><strong>'+shown.length+'枚</strong>　'+gs.size+'グループ　撮影 '+dates.length+'日</div>'+
   (history.length?sm('初回 '+(dates[0]||'不明')+' ／ 最終 '+(dates.at(-1)||'不明'))+sm('同日は同一行程とは限りません。記録なしは未発生を意味しません。'):'')+
   (isSynthetic&&shown.length?'<div class="line"><button data-field="batch">この'+shown.length+'枚に登録</button><button data-field="unchecked">未登録だけに登録</button></div>':'')+
   (shown.length?'':'<p>該当する写真はありません。</p>')+
   Object.entries(shown.slice(0,take).reduce((a,p)=>{(a[pday(p)]??=[]).push(p);return a},{})).sort((a,b)=>b[0].localeCompare(a[0])).map(([date,ps])=>'<h3>'+esc(date)+'</h3><div class="photo14">'+ps.map(p=>'<button data-field="detail" value="'+esc(p.id)+'">'+picture(p)+'<b>'+esc(label(p))+'</b>'+sm(title(p))+sm(group(p)?.name||'')+'</button>').join('')+'</div>').join('')+(shown.length>take?'<button class="full" data-field="more">さらに表示</button>':'')
 }
 function mount(){
  if(!catalog().some(m=>m.enabled&&m.id===key)){$('board14').textContent='表示できる地図がありません。地図管理で一覧に戻してください。';draw=null}
  else draw=Terrain.board($('board14'),key,{markers,inspect:ids=>{subset=ids;take=24;results()}});
  $('bounds14').textContent='収録範囲（西・南・東・北） '+MAPS[key].bounds.join(' / ')+'　Z'+MAPS[key].z+'　ドラッグで移動';
  $('map14').onchange=e=>{choose(e.target.value);subset=[];mount()};
  $('filters14').oninput=e=>{if(!e.isComposing){take=24;starMode=false;results()}};
  $('filters14').oncompositionend=()=>results();results()
 }
 function detail(p){
  const a=new Map((p.demo?PUBLIC_HEAD:S().snapshot).articles.map(v=>[v.id,v])),v=byId(entry(p)?.place);
  openDialog(label(p)+'　｜　'+pday(p),'<div class="demo14">'+(isSynthetic?'練習用の架空登録':'公開情報のみ')+'　'+esc(title(p))+'</div>'+picture(p)+sm(v?Geo.kinds[v.kind]+' ・ '+v.accuracy+' ／ 手動確認 ｜ '+v.note:'地図の座標なし')+sm(group(p)?.name||'グループなし')+
  p.articles.map(l=>a.get(l.articleId)).filter(Boolean).map(t=>t.url&&articleSafe(t.url)?'<button data-field="article" value="'+esc(t.id)+'">'+esc(t.title)+' ・ URLを表示</button>':sm(t.title)).join('')+
  (p.guideId?'<button data-field="guide">図鑑のURLを表示</button>'+sm('図鑑ID　'+p.guideId):'')+
  (isSynthetic?'<button data-field="single" value="'+esc(p.id)+'" class="primary">この写真の場所を変更</button>':''));
  $('dialog').classList.add('detail14')
 }
 document.addEventListener('click',async e=>{
  let b=e.target.closest('[data-field]');if(!b||b.disabled)return;
  let id=b.value,act=b.dataset.field,p=byId(id);
  if(act==='article'||act==='guide'){
   if(!e.isTrusted)return;
   let url=act==='guide'?'https://charchan123.github.io/hatena-photo-gallery/':(practice?PUBLIC_HEAD:S().snapshot).articles.find(a=>a.id===id)?.url;
   if(act==='guide'||articleSafe(url))b.textContent=url;return
  }
  if(act==='manage')return management();
  if(act==='check'){const msg=$('result14');try{await Terrain.verify(id);msg.textContent='照合済み　'+MAPS[id].title}catch{msg.textContent='地図なし・破損のため利用できません。'}return}
  if(act==='detail')return detail(shown.find(q=>q.id===id));
  if(act==='reset'){subset=[];starMode=false;take=24;render();return}
  if(act==='more'){take+=24;results();return}
  if(act==='all'){subset=[];starMode=false;results();return}
  if(!isSynthetic||!Vault.active)return;
  if(act==='practice'){practice=!practice;take=24;subset=[];starMode=false;render()}
  if(act==='single'){const q=shown.find(a=>a.id===id);close();editor([q],'個別')}
  if(act==='batch'||act==='unchecked'){
   let ps=shown.filter(q=>act==='batch'||!entry(q));
   if(!ps.length)return toast('未登録の写真はありません');
   editor(ps,'個別')
  }
  if(act==='group'){practice=false;const g=edit().groups.find(x=>x.id===id);editor(g.ids.map(get).filter(q=>q&&!edit().excluded.includes(q.id)),'個別')}
  if(act==='favmap'){subset=[];starMode=true;setTab(6)}
  if(act==='view'){subset=places().filter(q=>q.origin===p.origin).map(q=>q.id);if(p.map)choose(p.map);starMode=false;setTab(6)}
  if(act==='edit')editor([],'個別',p);
  if(act==='star'){
   let remove=geo().stars.includes(id);if(remove&&!confirm('お気に入りから削除します。登録済みの写真や範囲は残ります。'))return;
   if(!remove&&geo().stars.length>=500)return toast('お気に入りの上限です');
   geo().stars=remove?geo().stars.filter(k=>k!==id):[...geo().stars,id];record(remove?'delete':'favorite',0,id);render()
  }
  if(act==='rename'||act==='toggle'){
   const m=catalog().find(q=>q.id===id);
   if(act==='rename'){let s=$('nm-'+id).value.trim();if(!s||!str(s,40))return;m.name=s}
   else{if(m.enabled&&!confirm('一覧から外します。写真と登録範囲、同梱地図は残ります。'))return;m.enabled=!m.enabled}
   record('map',0);render();management()
  }
 });
 return {screen,mount,editor,list,title,reset,missing,match,statistics}
})();
