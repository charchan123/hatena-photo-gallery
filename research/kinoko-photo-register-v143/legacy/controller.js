'use strict';
const demoFP=[],publicFiles=new Map(),tick=()=>new Promise(resolve=>setTimeout(resolve,0));
let thumbQueue=[],running=false;
const observer=new IntersectionObserver(es=>{for(let e of es)if(e.isIntersecting){observer.unobserve(e.target);thumbQueue.push(e.target)}pump()},{rootMargin:'160px'});
function lazy(root){if(isDemo)return;for(let img of root.querySelectorAll('img[data-p]'))observer.observe(img)}
async function pump(){
 if(running)return;running=true;
 while(thumbQueue.length){
 let el=thumbQueue.shift(),p=db.rows.get(el.dataset.p),v=token;
 if(!el.isConnected||!p?.blob||p.kind!=='JPEG')continue;
 try{
 if(!thumbs.has(p.id)){let b=await bitmap(p.blob,420);if(v!==token){b.close();continue}
 let c=canvas(b.width,b.height);c.getContext('2d').drawImage(b,0,0);b.close();thumbs.set(p.id,c.toDataURL('image/jpeg',.82));if(thumbs.size>88)thumbs.delete(thumbs.keys().next().value)}
 el.src=thumbs.get(p.id)
 }catch{}
 }
 running=false
}
async function zoom(){
 let p=group(selected).p;modal(p.file,'<img class="fit" id="zoomed" src="'+(pics[p.pic]||thumbs.get(p.id)||placeholder)+'">',true);
 if(p.blob&&p.kind==='JPEG'){let target=$('zoomed');try{let b=await bitmap(p.blob,1600),c=canvas(b.width,b.height);c.getContext('2d').drawImage(b,0,0);b.close();target.src=c.toDataURL('image/jpeg',.93)}catch{flash('JPEGを開けませんでした')}}
}
function importMenu(){
 modal('写真を読み込む','<div class="notice warn"><strong>ローカル一時閲覧</strong><p>実データはこの画面を閉じると破棄します。位置情報は取り込まず、保存・送信・元写真の変更を行いません。今回は同梱の合成データだけでお試しください。</p></div>'+
 '<div class="stack">'+button('同梱 sample.csv を試す','sample')+button('調査結果を追加　Preview 3 SQLite / JSON / CSV','choose','datafile')+button('写真フォルダーを追加　JPEG / RAW','choose','directory')+
 (isDemo?'':button('公開済みJPEGを比較用に追加','choose','published')+button('全ファイルの重複・画像類似を調べる','scan')+button('一時データを破棄して合成データに戻る','demo'))+'</div>'+
 '<p>集計結果だけの場合は写真別に復元できません。調査結果を先に読み込み、元フォルダーを追加すると、ファイル名と親フォルダーの一致などから画像を表示します。</p>'+small('公開画像の自動取得なし。全件照合は容量に応じて時間がかかります。')+(isDemo?'<div class="block">'+button('Ver.1.0の合成編集を引き継ぐ（別領域へ）','migrate')+button('保存・復元','backup')+button('合成データの作業を初期化','reset','','danger')+'</div>':''))
}
function purge(){token++;thumbs.clear();refs.length=0;publicFiles.clear();observer.disconnect();thumbQueue=[];checks.clear();editing=null;candidates=[];draft=null;scopeIds=[];current=selected=undefined;term=oreg=oplace=oday=placeQuery=placeScope='';resetTime();filter=view='すべて';tab=page=opage=0}
function startDemo(reset=false){
 purge();isDemo=true;rows=demo();state=init();refs.push(...fixtures);
 if(reset){if(Private.data.shared.length){location.reload();return}Private.data.originals=null}
 let loaded=false;storageBlocked=false;
 if(Private.data.originals){state=Private.data.originals;loaded=true}
 if(!loaded){
  const a=organize(rows,state);let i=0;
  for(let [d,gs] of [...a.byDay].reverse()){if(++i%3===1||anomaly(d))continue;
    state.days[d]={place:i%3};for(let g of gs.slice(0,3)){state.obs.push({id:++state.counter,ids:[g.id],name:names[g.p.pic],count:null,note:'合成のグループ例',species:GUIDE.get(names[g.p.pic])||null})}
  }
 }
 current=state.selected;rebuild();goDay(current);if(reset)save()
}
async function runJob(fn){
 if(job)return;job=true;stop=false;closeDialog();$('app').inert=true;document.querySelector('header').inert=true;
 try{await fn();if(stop)flash('処理を中止しました')}catch(e){alert(e.message?.includes('集計')?e.message:'形式またはファイルを確認してください。処理を完了できませんでした。')}
 finally{job=false;progress('');$('app').inert=false;document.querySelector('header').inert=false;rebuild();render()}
}
const catalogFiles=new Map();for(let b of PUBLIC){let k=b.url.split('/').pop();if(!catalogFiles.has(k))catalogFiles.set(k,[]);catalogFiles.get(k).push(b)}
function attach(a,items){
 let byName=new Map(),ids=new Set(a.map(p=>p.path));
 for(let p of a){let k=p.file.toLowerCase();if(!byName.has(k))byName.set(k,[]);byName.get(k).push(p)}
 let counts=new Map();for(let p of items)counts.set(p.file.toLowerCase(),(counts.get(p.file.toLowerCase())||0)+1);
 for(let p of items){
  let k=p.file.toLowerCase(),old=byName.get(k)||[],matches=old.filter(v=>v.path===p.path||v.path.toLowerCase().endsWith('/'+p.path.toLowerCase())||p.path.toLowerCase().endsWith('/'+v.path.toLowerCase()));
  let v=matches.length===1?matches[0]:null;
  if(v&&!p.issue&&!v.issue&&(!v.offset||!p.offset||p.offset===v.offset)&&counts.get(k)===1&&!!p.blob!==!!v.blob&&(!p.date||!v.date||p.date===v.date)&&(!p.camera||!v.camera||p.camera===v.camera)){
   if(p.blob)v.blob=p.blob;
   for(let prop of ['date','camera','sha','subsec','offset','focus'])if(!v[prop])v[prop]=p[prop];continue
  }
  if(ids.has(p.path)&&old.some(v=>v.path===p.path&&v.issue===p.issue&&v.offset===p.offset&&v.date===p.date&&(!v.sha||!p.sha||v.sha===p.sha)&&(!p.blob||v.blob&&v.blob.size===p.blob.size)))continue;
  p.id='t'+a.length;a.push(p);ids.add(p.path)
 }
}
async function readFiles(kind,files){
 if(!files.length)return;
 if(kind==='published'){
  let ok=0,skipped=0,staged=[];
  for(let [i,f] of files.entries()){if(stop)return;let bs=catalogFiles.get(f.name);if(!bs||bs.length!==1||publicFiles.has(f.name)){skipped++;continue}
   progress('公開写真の索引を作成中 '+(i+1)+' / '+files.length);
   try{let fp=await fingerprint(f),b=await bitmap(f,340),c=canvas(b.width,b.height);c.getContext('2d').drawImage(b,0,0);b.close();staged.push({...bs[0],...fp,preview:c.toDataURL('image/jpeg',.78)});ok++}catch{skipped++}
  }
  for(let b of staged){let key=b.url.split('/').pop();if(!publicFiles.has(key)){publicFiles.set(key,true);refs.push(b);Object.assign(b,{loaded:true})}}
  flash('比較用 '+ok+'件、対象外・重複 '+skipped+'件。全件照合を実行してください');return
 }
 let items=[];
 if(kind==='datafile'){
  if(files[0].size>64*1024*1024)throw Error('large');items=files[0].name.toLowerCase().endsWith('.sqlite3')?preview3(await files[0].arrayBuffer()):manifest(await files[0].text())
 }else{
  let list=files.filter(f=>JPEG.test(f.name)||RAW.test(f.name));if(list.length>100000)throw Error('large');
  for(let [i,f] of list.entries()){if(stop)return;if(i%15===0){progress('撮影情報を確認中 '+i+' / '+list.length);await tick()}
   items.push({file:f.name,path:f.webkitRelativePath||f.name,kind:JPEG.test(f.name)?'JPEG':'RAW',blob:f,...await header(f)})
  }
 }
 if(!items.length)throw Error('empty');
 if(!isDemo&&rows.length+items.length>100000)throw Error('large');
 if(isDemo){purge();isDemo=false;state=init();rows=[]}
 // Keep reviewed groups stable if a partner appears in an additional folder.
 const prior=db.groups.filter(g=>!g.id.startsWith('d')&&(db.obs.has(g.id)||state.moves[g.id]||state.links[g.id]||g.id in state.placesByGroup||state.exclude[g.id]));
 attach(rows,items);rebuild();
 for(let g of prior)if(!group(g.id)){let paired=db.groups.find(x=>x.items.some(p=>p.id===g.id));if(paired)state.unpair[paired.key]=true}
 rebuild();goDay(current);const issues=items.filter(x=>x.issue?.startsWith('要確認'));
 if(issues.length)alert('撮影日時の要確認 '+issues.length+'枚。日時不明に分けました。明細を確認してから補正してください。'+[...new Set(issues.map(x=>x.issue))].join('、'));
 flash('一時閲覧中　'+num(rows.length)+'枚。日時不明 '+rows.filter(p=>!p.date).length+'枚')
}
async function scan(){
 let skipped=0;for(let [i,p] of rows.entries()){
  if(stop)break;if(i%8===0){progress('ローカル照合中 '+(i+1)+' / '+rows.length);await tick()}
  if(!p.blob){if(!p.sha)skipped++;continue}
  try{if(p.kind==='JPEG'&&!p.fp)p.fp=await fingerprint(p.blob);p.sha=p.fp?.sha||await hash(p.blob);if(!p.sha)skipped++}catch{skipped++}
 }
 flash('照合終了　未照合 '+skipped+'枚')
}
for(let kind of ['directory','datafile','published'])$(kind).onchange=e=>{let fs=[...e.target.files];e.target.value='';if(fs.length)runJob(()=>readFiles(kind,fs))};
$('read').disabled=true;$('read').onclick=()=>{if(Vault.active)importMenu()};
document.addEventListener('keydown',e=>{if(e.key==='Enter'&&e.target.matches('.card'))e.target.click()});
document.addEventListener('click',e=>{
 if(e.target.dataset.id){changeSelection(e.target.dataset.id);return}
 let b=e.target.closest('[data-a]');if(!b)return;let a=b.dataset.a,v=b.dataset.v,g=group(selected);
 if(job&&a!=='cancel')return;
 switch(a){
 case 'close':closeDialog();break;
 case 'guideSection':$('guide-'+v).scrollIntoView({block:'start'});break;
 case 'cancel':stop=true;break;
 case 'choose':if(confirm('選択するファイルをこの端末内で一時的に読み込むことを承認しますか？ 外部への送信・保存は行いません。'))$(v).click();break;
 case 'scan':runJob(scan);break;
 case 'demo':if(confirm('一時データと変更を破棄しますか？')){closeDialog();startDemo()}break;
 case 'reset':if(Private.data.shared.length){flash('共有した写真があるため初期化できません');break}if(confirm('合成データの編集をすべて初期化しますか？')){closeDialog();startDemo(true)}break;
 case 'tab':if(+v===4&&tab!==4)guideReturn={tab,opage,left:$('left').scrollTop,mid:$('mid').scrollTop,right:$('right')?.scrollTop||0};tab=+v;if(tab!==4)opage=0;render(true);if(tab===4)$('left').scrollTop=0;break;
 case 'guideBack':if(guideReturn){tab=guideReturn.tab;opage=guideReturn.opage;render(true);$('left').scrollTop=guideReturn.left;$('mid').scrollTop=guideReturn.mid;if($('right'))$('right').scrollTop=guideReturn.right}else{tab=0;render()}break;
 case 'filter':filter=v;dayLimit=50;render();break;
 case 'more':dayLimit+=50;dayList();break;
 case 'day':goDay(v);break;
 case 'page':if(tab===1)opage+=+v;else page+=+v;render();if(tab===0)$('mid').scrollTop+=$('topPager').getBoundingClientRect().top-$('mid').getBoundingClientRect().top;else $('mid').scrollTop=0;break;
 case 'view':view=v;checks.clear();page=0;render(true);break;
 case 'time':setTime(v);break;
 case 'resetView':view='すべて';setTime('all','00:00','23:59');break;
 case 'applyTime':if(!$('timeFrom').value||!$('timeTo').value||$('timeFrom').value>$('timeTo').value)return flash('開始時刻と終了時刻を確認してください');{let x=$('timeFrom').value,y=$('timeTo').value;closeDialog();setTime('custom',x,y)}break;
 case 'resetPlace':placeQuery=placeScope='';places();break;
 case 'placePhotos':showPlacePhotos(v);break;
 case 'openPlaceDay':{let [d,i]=JSON.parse(v);goDay(d,db.byDay.get(d).find(g=>placeId(g)===(i==='none'?null:+i))?.id);break}
 case 'addObs':addObs(v);break;
 case 'chooseObs':chooseObs(+v);break;
 case 'nameHint':$('species').value=v;$('species').dispatchEvent(new Event('input'));break;
 case 'sample':runJob(()=>readFiles('datafile',[new File([SAMPLE_CSV],'sample.csv',{type:'text/csv'})]));break;
 case 'migrate':migrateOld();break;
 case 'backup':closeDialog();Vault.manage();break;
 case 'send':{
  if(!isDemo||!Vault.active||!g)break;
  let d=Private.data;if(d.shared.includes(g.id)){flash('この組は共有済みです');break}
  if(!confirm(g.p.file+' と同じ組をブログ側に追加しますか？ 既存のグループは統合しません。'))break;
  d.shared.push(g.id);const k=placeId(g);
  if(k===-1||k>=0&&k<3&&k!==null&&state.places[k]?.name===init().places[k].name)d.edits.locations['raw-'+g.id]={place:k,basis:k===-1?'確認済み不明':'個別'};
  save();flash('共有しました。保存後にロックしブログ側を解除してください。');break}

 
 case 'select':selected=v;document.querySelector('.card.focus')?.classList.remove('focus');b.classList.add('focus');inspect();$('right').scrollTop=0;break;
 case 'zoom':zoom();break;
 case 'files':modal('撮影グループの明細',g.items.map(p=>'<div class="box wrap">'+esc(p.file)+small([p.kind,p.issue||p.date||'日時未取得',p.date?(p.offset||'時差なし・壁時計'):'',p.camera].join('　'))+small(p.dup?'同一ハッシュ候補 '+db.rows.get(p.dup)?.file:p.sha?'ハッシュあり':'未照合')+'</div>').join('')+(g.items.length>1?small('RAW・JPEGは表示上の候補です。元ファイルは変更しません。'):'')+button('この組の場所を変更','area','one')+(g.items.length>1?button('ペアを分ける','unpair'):''));break;
 case 'unpair':{if(isDemo&&Private.data.shared.includes(g.id)){flash('共有した組は分割できません');break}
   if(!confirm('RAWとJPEGを別の組にします。分けた後も場所と写真グループは維持します。'))break;
   (state.unpair??={})[g.key]=true;
   for(let p of g.items)if(p.id!==g.id){
    for(let field of ['placesByGroup','placeSources','moves','corrected','exclude'])if(g.id in state[field])state[field][p.id]=state[field][g.id];
    db.obs.get(g.id)?.ids.push(p.id)
   }
   change('ペアを分けました');break}
 case 'clear':checks.clear();render();break;
 case 'slot':pickSlot();break;
 
 case 'burst':{
  let gs=dayGroups(),i=gs.indexOf(g),id=g.burst||(g.stack?gs[i-1]?.burst:null);checks.clear();
  let allowed=new Set(visible().map(x=>x.id));for(let [j,x] of gs.entries())if(allowed.has(x.id)&&!state.exclude[x.id]&&(x===g||id&&(x.burst===id||x.stack&&gs[j-1]?.burst===id)))checks.add(x.id);
  render();flash('連写・完成写真の候補を選択しました。対象を確認してください');break}
 case 'area':if(v==='selection'&&!need(selectionIds()))break;area(v);break;
 case 'placeEdit':area('edit',+v);break;
 case 'assign':assign(+v);break;
 case 'newPlace':if(!draft.name||draft.x===null)return alert('地図上で範囲を選び、架空の名称を入力してください');
  if(+v>=0){state.places[+v]=draft;change('場所を更新しました')}else{let n=state.places.push(draft)-1;if(scopeIds.length)assign(n);else change('場所を追加しました')}break;
 case 'seePlace':oplace=v;tab=1;oday=oreg='';opage=0;render(true);break;
 case 'observe':observe(v);break;
 case 'saveObs':saveObs();break;
 case 'unobserve':if(confirm('グループ自体を解除しますか？ 全組がグループなしになります。 元写真はそのまま残ります。')){state.obs=state.obs.filter(o=>o!==editing);change()}break;
 case 'resetObs':oday=oplace=oreg='';opage=0;render();break;
 case 'openObs':goDay(group(v).day,v);break;
 case 'confirmDate':if(g&&g.day!=='日時不明'&&confirm('この組の登録上の日付 '+fmt(g.day)+' を確認済みにします。日付の移動・元写真の変更はありません。')){state.corrected[g.id]=g.day;change('撮影日を確認済みにしました')}break;
 case 'editDay':editDay(false);break;
 case 'move':editDay(true);break;
 case 'applyDay':applyDay(v);break;
 case 'exclude':if(!need(selectionIds()))break;if(selectionIds().some(id=>db.obs.has(id)))return flash('グループありの写真はグループから外してから除外してください');
 if(!confirm(selectionIds().length+'組を'+(view==='除外'?'整理対象へ戻します':'整理対象から除外します')+'。元写真は変更・削除しません。'))break;for(let id of selectionIds())if(view==='除外')delete state.exclude[id];else state.exclude[id]=true;change('除外設定を変更しました');break;
 case 'match':comparePhotos(g.id);break;
 case 'query':comparePhotos(compareId,0,$('blogQuery').value);break;
 case 'candidate':comparePhotos(compareId,+v,$('blogQuery')?.value);break;
 case 'approve':{
 let x=candidates[compareIndex];if(!x?.preview||!['完全一致','有力候補','類似・要確認'].includes(x.grade))return flash('画像照合の根拠が必要です');if(confirm('選択した写真との対応を確認しましたか？ '+x.name+' の掲載情報を登録します。')){
 if(isDemo&&Object.entries(state.links).some(([k,l])=>k!==compareId&&l.id===x.id))return flash('別の組と紐づけ済みです。先に確認してください');
 state.links[compareId]={id:x.id,name:x.name,url:x.url,article:x.article,title:x.title,species:x.species,caseId:x.caseId,grade:x.grade};change('掲載情報を登録しました')}break}
 case 'reject':if(state.links[compareId]?.id===candidates[compareIndex].id||state.deny[compareId]?.includes(candidates[compareIndex].id))return flash('紐づけまたは除外済みです');epoch++;(state.deny[compareId]??=[]).push(candidates[compareIndex].id);save();comparePhotos(compareId,0,$('blogQuery')?.value);break;
 case 'resetDeny':epoch++;delete state.deny[compareId];save();comparePhotos(compareId);break;
 case 'unlink':if(confirm('掲載写真との紐づけを解除します。写真グループと元写真は維持します。')){delete state.links[compareId];change()}break;
 }
});
const fixtures=[];
let bootStage='script';
function jpegFromURL(url){let raw=atob(url.split(',')[1]),a=new Uint8Array(raw.length);for(let i=0;i<a.length;i++)a[i]=raw.charCodeAt(i);return new Blob([a],{type:'image/jpeg'})}
async function boot(){bootStage='logo';
 let logo=$('logo').getContext('2d');logo.scale(2,2);logo.fillStyle='#18593f';logo.beginPath();logo.roundRect(0,0,44,44,13);logo.fill();logo.fillStyle='#fff8e7';logo.beginPath();logo.moveTo(7,23);logo.bezierCurveTo(7,2,36,1,37,23);logo.quadraticCurveTo(23,28,7,23);logo.fill();logo.beginPath();logo.moveTo(19,26);logo.lineTo(25,26);logo.lineTo(28,35);logo.quadraticCurveTo(21,39,16,35);logo.fill();logo.fillStyle='#317455';for(let [x,y] of [[15,18],[22,13],[29,19]]){logo.beginPath();logo.arc(x,y,2,0,7);logo.fill()}
 $('names').innerHTML=[...GUIDE.keys()].map(t=>'<option value="'+esc(t)+'"></option>').join('');
 let src=new Image();src.src=ATLAS;bootStage="atlas decode";await src.decode();
 for(let i=0;i<16;i++){
 let c=canvas(380,252);c.getContext('2d').drawImage(src,i%4*384+2,Math.floor(i/4)*256+2,380,252,0,0,380,252);
 bootStage="fixture "+i+" source";pics.push(c.toDataURL('image/jpeg',.94));let source=jpegFromURL(pics[i]);demoFP.push(await fingerprint(source));
 if(!Fixture.candidates.includes('fixture-'+i))continue;
 let b=canvas(270,179),ctx=b.getContext('2d');let cut=i%3===2?.1:0;
 ctx.filter=i%3===1?'brightness(1.1) saturate(1.2)':'none';ctx.drawImage(c,380*cut,252*cut,380*(1-2*cut),252*(1-2*cut),0,0,270,179);
 bootStage='fixture '+i+' reference';let f=i%3===0?source:jpegFromURL(b.toDataURL('image/jpeg',.78));
 fixtures.push({id:'fixture-'+i,name:names[i],species:GUIDE.get(names[i]),title:'架空記事　森の観察日記 '+(i+1),preview:i%3===0?pics[i]:b.toDataURL('image/jpeg',.78),...await fingerprint(f)})
 }
 bootStage='state';Private.install({apply(){ $('read').disabled=false;closeDialog();startDemo();bootStage='ready' }});
 $('read').disabled=true;$('app').innerHTML='<main><h2>元写真の整理</h2><p>ブログ側と同じ保存先を使います。先に他のタブでロックしてください。</p><button id="legacyUnlock">合成編集を開く</button></main>';$('legacyUnlock').onclick=Vault.gate;await Vault.gate()
}
boot().catch(e=>{$('status').textContent='起動できませんでした。ZIPを全展開し、ChromeまたはEdgeで開いてください。'})

