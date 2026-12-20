'use strict';
(() => {
 const S=MapStore,M=MapRender,L=S.LIMIT;
 const el=id=>document.getElementById(id),dlg=el('mapManager'),fmt=n=>n<1024?Math.round(n)+' B':n<1024**2?(n/1024).toFixed(1)+' KiB':(n/1024**2).toFixed(2)+' MiB';
 const btn=(name,fn,klass='')=>{const b=document.createElement('button');b.type='button';b.textContent=name;b.className=klass;b.onclick=fn;return b};
 const node=(tag,text='',klass='')=>{const n=document.createElement(tag);n.textContent=text;n.className=klass;return n};
 const date=value=>value?new Date(value).toLocaleString('ja-JP'):'—';
 const explain={
  PLAN:'範囲・縮尺が不正、または保存上限を超えています。',BOUNDS:'指定範囲が元地図の外に出ています。中心や半径を変更してください。',
  QUOTA:'必要容量を確保できません。不要な地域を削除するか範囲・縮尺を小さくしてください。',
  FILE_SIZE:'ファイルサイズが不正または128 MiBを超過しています。',FILE_FORMAT:'対応する .kmap ファイルではありません。',FILE_INDEX:'地図の索引が不正です。',FILE_DUP:'索引に同じタイルが重複しています。',
  SOURCE_MISSING:'元地図に必要タイルがありません。',SOURCE_MISMATCH:'保存を開始した時と同じファイルを選択してください。',BAD_TILE:'256×256の対応ラスター画像ではありません。',HASH:'ハッシュ不一致または欠損を検出しました。',
  READ_FAILED:'ファイルの読み込みまたは保存が失敗しました。元ファイルを再選択してください。',BUSY:'別画面で地図保存処理中です。',LOCK_UNSUPPORTED:'このブラウザでは安全な地図書き込みロックを使用できません。',
  REGION_LIMIT:'保存できる地域は最大32件です。',JOB_EXISTS:'進行中の保存があります。再開するか中断データを破棄してください。',REGION_MISSING:'地域が削除されたか、見つかりません。',JOB_MISSING:'再開対象がありません。'
 };
 const message=(text='')=>{el('mNotice').textContent=text};
 const err=e=>message(explain[e.code]||(e.name==='QuotaExceededError'?explain.QUOTA:'地図の操作に失敗しました。ブラウザの保存領域を確認してください。'));
 let source=S.sample('topo'),pack=null,center=[.5,.5],previewCenter=[.5,.5],previewSpan=4200/S.WORLD,revision=0,planning=0,planTimer=0,plan=null,capacity=null,editing=null,editingZoom=null,paused=false,selectedId=null,opened=null,filesVerified=false;
 window.kinokoMapBusy=false;
 const canWrite=()=>phase==='ready'&&!window.kinokoPwaUpdateLock&&!window.kinokoMapBusy;
 function modeGuard(){if(!canWrite()){message('地図の保存・編集は探索開始前の初期状態で行ってください。');return false}return true}
 function busy(flag){
  window.kinokoMapBusy=flag;
  el('mClose').disabled=flag;el('mListTab').disabled=flag;el('mPlanTab').disabled=flag;
  el('mList').hidden=flag||el('mListTab').getAttribute('aria-selected')!=='true';
  el('mPlan').hidden=flag||el('mPlanTab').getAttribute('aria-selected')!=='true';
  el('mProgress').hidden=!flag;el('mPause').disabled=false;
 }
 function tab(which){
  if(window.kinokoMapBusy)return;
  const isList=which==='list';
  el('mListTab').setAttribute('aria-selected',String(isList));el('mPlanTab').setAttribute('aria-selected',String(!isList));
  el('mList').hidden=!isList;el('mPlan').hidden=isList;
  if(isList)refreshList();else{setZoomOptions(false);drawPlanner();queuePlan()}
 }
 function open(which='list'){
  if(window.kinokoPwaUpdateLock)return;
  if(el('pwaDialog').open)el('pwaDialog').close();
  if(!dlg.open){mapPage=0;dlg.showModal();}
  message(phase==='ready'?'':'探索中・記録表示中は地図の保存や変更を一部制限します。');
  tab(which)
 }
 el('mapManagerOpen').onclick=()=>open();
 el('pwaMaps').onclick=()=>open();
 el('mClose').onclick=()=>{if(!window.kinokoMapBusy)dlg.close()};
 dlg.addEventListener('cancel',e=>{if(window.kinokoMapBusy){e.preventDefault();paused=true}});
 el('mListTab').onclick=()=>tab('list');
 el('mPlanTab').onclick=()=>{if(modeGuard()){editing=null;editingZoom=null;tab('plan')}};
 function setZoomOptions(reset){
  if(!source)return;
  for(const [id,preferred] of [['mMin',14],['mMax',17]]){
   const select=el(id),old=Number(select.value);select.replaceChildren();
   for(let z=source.min;z<=source.max;z++){const option=node('option','z'+z);option.value=String(z);select.append(option)}
   select.value=String(!reset&&old>=source.min&&old<=source.max?old:Math.max(source.min,Math.min(source.max,preferred)));
  }
  if(Number(el('mMax').value)<Number(el('mMin').value))el('mMax').value=el('mMin').value
 }
 function setSource(s,reset=true){
  source=s;plan=null;capacity=null;el('mSave').disabled=true;
  if(!s){el('mSourceInfo').textContent='地図ファイルを選択してください。';drawPlanner();queuePlan();return}
  el('mSourceInfo').textContent=s.title+' ｜ '+s.attribution+' ｜ '+s.revision+(s.demoAnchor?' ｜ 合成GPS重ね合わせ可（実経路ではない）':'');
  if(reset){
   center=s.planCenter?[...s.planCenter]:s.demoAnchor?[...s.demoAnchor]:[(s.bounds[0]+s.bounds[2])/2,(s.bounds[1]+s.bounds[3])/2];previewCenter=[...center];
   previewSpan=s.kind==='sample'?4200/S.WORLD:Math.max(s.bounds[2]-s.bounds[0],(s.bounds[3]-s.bounds[1])*16/9)*1.05;
   if(editing===null)el('mName').value=s.kind==='sample'?'こならの森（合成）':s.title.slice(0,40);
   const available=Math.min((s.bounds[2]-s.bounds[0]),(s.bounds[3]-s.bounds[1]))*S.WORLD*Math.cos(S.latlon(...center)[0]*Math.PI/180)/2;
   el('mRadius').value=String((s.planRadius?Math.floor(s.planRadius/100)*100:s.demoRadius?Math.floor(s.demoRadius/100)*100:0)||Math.max(100,Math.min(1000,Math.floor(available/200)*100)));
  }
  setZoomOptions(reset);drawPlanner();queuePlan()
 }
 el('mSource').onchange=()=>{
  const opt=el('mSource').value;el('mFileBlock').hidden=opt!=='file';el('mRights').checked=false;
  if(opt==='file')setSource(pack);else setSource(S.sample(opt),editing===null);
 };
 el('mFile').onchange=async()=>{
  const f=el('mFile').files[0];pack=null;el('mRights').checked=false;filesVerified=false;message('ファイル索引を確認中…');
  try{pack=await S.parsePack(f);setSource(pack,editing===null);if(editingZoom){el('mMin').value=String(Math.max(pack.min,Math.min(pack.max,editingZoom[0])));el('mMax').value=String(Math.max(pack.min,Math.min(pack.max,editingZoom[1])));queuePlan()}message('ファイルを確認しました。提供元の条件を確認し、保存範囲を選択してください。')}
  catch(e){setSource(null);err(e)}
 };
 el('mRights').onchange=queuePlan;
 const draft=()=>({center:[...center],radius:Number(el('mRadius').value),min:Number(el('mMin').value),max:Number(el('mMax').value)});
 let plannerGeom=null;
 function rectFor(c,ctr,span){
  const ratio=c.height/c.width,h=span*ratio;
  return {left:ctr[0]-span/2,top:ctr[1]-h/2,w:span,h};
 }
 function grid(c){
  const g=c.getContext('2d');g.fillStyle='#eaf0e7';g.fillRect(0,0,c.width,c.height);
  g.strokeStyle='#d4dfd2';g.lineWidth=1;for(let x=0;x<c.width;x+=40){g.beginPath();g.moveTo(x,0);g.lineTo(x,c.height);g.stroke()}for(let y=0;y<c.height;y+=40){g.beginPath();g.moveTo(0,y);g.lineTo(c.width,y);g.stroke()}
  return g
 }
 function overlay(c,g,geo,b){
  const px=v=>(v-geo.left)/geo.w*c.width,py=v=>(v-geo.top)/geo.h*c.height;
  const x=px(b[0]),y=py(b[1]),w=px(b[2])-x,h=py(b[3])-y;
  g.strokeStyle='#285d41';g.lineWidth=3;g.fillStyle='#368b4e28';g.fillRect(x,y,w,h);g.strokeRect(x,y,w,h);
  g.fillStyle='#286247';g.strokeStyle='#fff';g.lineWidth=2;g.beginPath();g.arc(x+w/2,y+h/2,6,0,Math.PI*2);g.fill();g.stroke()
 }
 async function preview(c,src,geo,token,valid,fetchImage){
  const g=grid(c);if(!src)return;
  const desired=Math.round(Math.log2(c.width/(256*geo.w)));let z=Math.max(src.min,Math.min(src.max,desired)),n=2**z;
  const range=()=>[Math.max(0,Math.floor(geo.left*n)),Math.min(n-1,Math.floor((geo.left+geo.w)*n)),Math.max(0,Math.floor(geo.top*n)),Math.min(n-1,Math.floor((geo.top+geo.h)*n))];
  let [l,r,t,b]=range();while((r-l+1)*(b-t+1)>24&&z>src.min){z--;n=2**z;[l,r,t,b]=range()}
  if((r-l+1)*(b-t+1)>36)return;
  for(let x=l;x<=r;x++)for(let y=t;y<=b;y++){
   if(!valid(token))return;
   let bitmap=null;
   try{
    if(src.kind==='sample'&&!fetchImage)bitmap=M.sampleCanvas(z,x,y,src.style);
    else{
     let item=fetchImage?fetchImage(z,x,y):null;
     if(fetchImage){if(!item)continue;const rec=await S.tile(item.key);if(!await S.validRecord(rec,item))continue;bitmap=await createImageBitmap(rec.blob)}
     else{const e=src.index.get(S.coord(z,x,y));if(!e)continue;const blob=await S.packBlob(src,e);await S.validateBlob(blob,e.sha256,e.length,false);bitmap=await createImageBitmap(blob)}
    }
    if(valid(token)&&bitmap.width===256&&bitmap.height===256){
     const dx=(x/n-geo.left)/geo.w*c.width,dy=(y/n-geo.top)/geo.h*c.height,side=c.width/(geo.w*n);g.drawImage(bitmap,dx,dy,side+.4,side+.4)
    }
   }catch{}finally{bitmap?.close?.()}
  }
 }
 async function drawPlanner(){
  const c=el('mCanvas'),token=++revision,geo=rectFor(c,previewCenter,previewSpan);plannerGeom=geo;
  const s=source;await preview(c,s,geo,token,v=>v===revision);
  if(token!==revision||!s)return;
  const d=draft(),distance=d.radius/(S.WORLD*Math.cos(S.latlon(...d.center)[0]*Math.PI/180));
  const b=[d.center[0]-distance,d.center[1]-distance,d.center[0]+distance,d.center[1]+distance];
  overlay(c,c.getContext('2d'),geo,b);
  el('mPreviewLabel').textContent=s.kind==='sample'?'合成地形・中心をタップ':s.demoAnchor?'公開実地形・中心をタップ':'元地図・中心をタップ';
 }
 el('mCanvas').onclick=e=>{
  if(!source||!plannerGeom||!canWrite())return;
  const b=e.currentTarget.getBoundingClientRect();
  center=[plannerGeom.left+(e.clientX-b.left)/b.width*plannerGeom.w,plannerGeom.top+(e.clientY-b.top)/b.height*plannerGeom.h];
  drawPlanner();queuePlan()
 };
 const zoomPreview=k=>{if(!source)return;previewCenter=[...center];previewSpan=Math.max(250/S.WORLD,Math.min(40000/S.WORLD,previewSpan*k));drawPlanner()};
 el('mPrevOut').onclick=()=>zoomPreview(1.65);el('mPrevIn').onclick=()=>zoomPreview(.61);
 el('mRadius').oninput=()=>{el('mRadiusValue').textContent=(Number(el('mRadius').value)/1000).toFixed(1)+' km';queuePlan();clearTimeout(planTimer);planTimer=setTimeout(drawPlanner,130)};
 el('mMin').onchange=()=>{if(Number(el('mMax').value)<Number(el('mMin').value))el('mMax').value=el('mMin').value;queuePlan()};
 el('mMax').onchange=()=>{if(Number(el('mMin').value)>Number(el('mMax').value))el('mMin').value=el('mMax').value;queuePlan()};
 function queuePlan(){
  const seq=++planning;plan=null;capacity=null;el('mSave').disabled=true;
  el('mRadiusValue').textContent=(Number(el('mRadius').value)/1000).toFixed(1)+' km';
  el('mEstimate').textContent='計算中…';el('mEstimateHint').textContent='';
  setTimeout(async()=>{
   if(seq!==planning)return;
   try{
    if(!source)throw Object.assign(Error('source'),{code:'FILE_FORMAT'});
    const p=S.plan(source,center,...[Number(el('mRadius').value),Number(el('mMin').value),Number(el('mMax').value)]);
    if(p.over){el('mEstimate').textContent='保存上限超過：'+p.count+'枚以上';el('mEstimateHint').textContent='範囲・縮尺を小さくしてください。';return}
    if(p.missing){el('mEstimate').textContent=p.count+'枚中 '+p.missing+'枚が元地図にありません';el('mEstimateHint').textContent='全タイルが揃う範囲・縮尺を指定してください。';return}
    const [c,regions]=await Promise.all([S.capacity(p.items),S.list()]);if(seq!==planning)return;plan=p;capacity=c;const full=!editing&&regions.length>=L.regions;
    el('mEstimate').textContent=p.count+'枚 ｜ '+(source.kind==='sample'?'新規保存上限 ':'追加見込み ')+fmt(c.required);
    el('mEstimateHint').textContent='保存済み '+fmt(c.used)+'／256 MiB・ブラウザ推定残り '+(c.available==null?'取得不能':fmt(c.available))+'。'+(c.ok?'':' 容量不足。')+(full?' 地域数上限です。':'')+(source.kind==='sample'?' 地図画像は生成時に圧縮します。':' 元ファイル内の画像サイズから算定。');
    el('mSave').disabled=full||!c.ok||!canWrite()||(source.kind!=='sample'&&!el('mRights').checked);
    el('mSave').textContent=editing?'更新を保存（旧版を保持）':'この範囲を保存';
   }catch(e){if(seq!==planning)return;el('mEstimate').textContent=explain[e.code]||'保存容量を確認できません。'}
  },100)
 }
 el('mSave').onclick=async()=>{
  if(!modeGuard()||!plan||!capacity?.ok||!source)return;
  if(source.kind!=='sample'&&!el('mRights').checked)return;
  if(!confirm('指定範囲を端末内に保存します。'+plan.count+'枚、追加'+fmt(capacity.required)+'以下。外部への通信はありません。よろしいですか？'))return;
  const s=source,p=plan,d=draft(),id=editing,name=el('mName').value;
  message('');busy(true);
  try{const r=await S.createOrStage({id,name,source:s,plan:p,draft:d});editing=null;editingZoom=null;await run(r.id,s)}
  catch(e){busy(false);err(e);tab('list')}
 };
 async function findSource(r){
  if(r.job.source.kind==='sample')return S.sample(r.job.source.style);
  if(pack?.id===r.job.source.id&&el('mRights').checked)return pack;
  message('再開するには「地図を準備」で同じ .kmap ファイルを選択・権利確認し、保存済み一覧から再開してください。');
  editing=null;el('mSource').value='file';el('mFileBlock').hidden=false;tab('plan');setSource(pack);return null
 }
 async function run(id,s){
  paused=false;busy(true);el('mProgressTitle').textContent='地図データを保存中';el('mBar').value=0;el('mBar').max=1;el('mCounts').textContent='準備中…';
  try{
   const result=await S.run(id,s,M.sourceBlob,progress=>{const total=progress.total||progress.done+progress.failed;el('mBar').max=Math.max(1,total);el('mBar').value=progress.done;el('mCounts').textContent='成功 '+progress.done+'／'+total+' 枚　失敗 '+progress.failed+'　'+fmt(progress.bytes)},()=>paused);
   if(result.job){message(result.job.status==='paused'?'保存を中断しました。保存済み一覧から再開できます。':('保存失敗：'+(explain[result.job.error]||'再開してください。')))}
   else{message('保存完了・すべてのタイルの整合性を確認しました。');if(result.id===selectedId)M.install(result)}
  }catch(e){err(e)}
  finally{busy(false);tab('list')}
 }
 el('mPause').onclick=()=>{paused=true;el('mPause').disabled=true;el('mProgressTitle').textContent='中断処理中…'};
 async function resume(r){if(!modeGuard())return;const s=await findSource(r);if(s)await run(r.id,s)}
 let listToken=0,savedToken=0,mapPage=0;const MAP_PAGE_SIZE=10;
 el('mPrevPage').onclick=()=>{mapPage=Math.max(0,mapPage-1);refreshList()};
 el('mNextPage').onclick=()=>{mapPage++;refreshList()};
 async function refreshList(){
  const token=++listToken;
  try{
   const [rows,c,persistent]=await Promise.all([S.list(),S.capacity([]),navigator.storage?.persisted?.().catch(()=>null)]);if(token!==listToken)return;
   el('mUsage').textContent=rows.length+'／'+L.regions+'地域 ｜ '+fmt(c.used)+'／'+fmt(L.totalBytes)+'（共有重複除外）\nブラウザ推定残量 '+(c.available==null?'取得不能':fmt(c.available))+'（本体空き容量ではありません）\n保存維持: '+(persistent===true?'許可済み':persistent===false?'未許可':'確認不可')+'・端末内でも地図は未暗号化';
   const list=el('mRegions');list.replaceChildren();
   if(!rows.length)list.append(node('p','保存済みの地図はまだありません。「地図を準備」から合成等高線地図を保存してみましょう。','m-caption'));
   const pages=Math.max(1,Math.ceil(rows.length/MAP_PAGE_SIZE));mapPage=Math.min(mapPage,pages-1);el('mPages').hidden=pages<=1;el('mPage').textContent=(mapPage+1)+' / '+pages+'ページ';el('mPrevPage').disabled=mapPage===0;el('mNextPage').disabled=mapPage>=pages-1;
   for(const r of rows.slice(mapPage*MAP_PAGE_SIZE,(mapPage+1)*MAP_PAGE_SIZE)){
    const a=r.active,j=r.job,ver=a||j,card=node('article','','m-region');card.dataset.region=r.id;card.dataset.selected=String(selectedId===r.id);
    const header=node('div','','m-region-head'),title=node('strong',r.name),state=node('span',j?(j.status==='failed'?'保存失敗・再開可':'保存途中・再開可'):a?.status==='complete'?'保存完了':a?'欠損あり':'未保存','m-state');state.dataset.bad=String(!!j||a?.status!=='complete');header.append(title,state);
    const regionLabel=ver.source.kind==='local'?S.latlon(...ver.center).map(n=>n.toFixed(4)).join(' / '):'架空地域';
    card.append(header,node('p',ver.source.title+' ｜ '+regionLabel+' ｜ '+(ver.radius*2/1000).toFixed(1)+' km 四方\n縮尺 z'+ver.min+'–'+ver.max+' ｜ '+(a?fmt(a.bytes):'未完了')+' ｜ '+(a?a.done+'/'+a.items.length:0)+'枚\n保存：'+date(a?.saved)+'　更新：'+date(a?.updated)+'\n'+(a?.status==='complete'?'オフライン利用可能（確認時点）':'整合性確認または修復が必要')+(j?' ／ 作業 '+j.done+'/'+j.items.length+'枚':'')+'\n出典：'+ver.source.attribution));
    card.querySelector('p').style.whiteSpace='pre-line';
    const buttons=node('div','','m-row');card.append(buttons);
    if(a){
     buttons.append(btn('開く',()=>showSaved(r),'primary'));
     const use=btn(selectedId===r.id?'選択中':'探索で使う',()=>selectRegion(r,true));use.disabled=selectedId===r.id;buttons.append(use);
     const check=btn('整合性確認',async()=>{if(!modeGuard())return;busy(true);el('mProgressTitle').textContent='地図の整合性を確認中';el('mPause').disabled=true;try{const v=await S.audit(r.id,p=>{el('mCounts').textContent='正常 '+p.done+' 枚・不良 '+p.failed+' 枚';el('mBar').max=Math.max(1,a.items.length);el('mBar').value=p.done+p.failed});if(selectedId===r.id)M.install(v);message(v.active.failed?'不足・破損 '+v.active.failed+' 枚を検出しました。':'全タイルの整合性を確認しました。')}catch(e){err(e)}finally{busy(false);tab('list')}});check.disabled=!canWrite();buttons.append(check)
    }
    if(j){
     const b=btn('再開・再試行',()=>resume(r));b.disabled=!canWrite();buttons.append(b);
     const cancel=btn('途中データを破棄',async()=>{if(modeGuard()&&confirm('途中の保存を破棄します。以前の完成地図がある場合は保持します。'))try{await S.cancelJob(r.id);await reloadSelected();refreshList()}catch(e){err(e)}});cancel.disabled=!canWrite();buttons.append(cancel)
    }else if(a){
     const update=btn('更新',()=>edit(r));update.disabled=!canWrite();buttons.append(update);
     const repair=btn('不足データ再取得',async()=>{if(!modeGuard())return;try{const v=await S.repair(r.id);await resume(v)}catch(e){err(e)}});repair.disabled=!canWrite();buttons.append(repair)
    }
    const rename=btn('名称変更',async()=>{if(!modeGuard())return;const name=prompt('地域名（端末内のみ）',r.name);if(name===null||!name.trim())return;try{await S.rename(r.id,name);await reloadSelected();refreshList()}catch(e){err(e)}});rename.disabled=!canWrite();buttons.append(rename);
    const del=btn('削除',async()=>{if(!modeGuard()||!confirm('この地域の保存地図を削除します。アプリ本体やほかの地域は削除しません。'))return;try{await S.remove(r.id);if(selectedId===r.id)await selectRegion(null,false);el('mSavedView').hidden=true;message('地域を削除しました。');refreshList()}catch(e){err(e)}},'m-delete');del.disabled=!canWrite();buttons.append(del);
    list.append(card)
   }
  }catch(e){err(e)}
 }
 async function selectRegion(r,close){
  if(window.kinokoMapBusy)return;
  try{if(r){r=await S.region(r.id);if(!r?.active)throw Object.assign(Error('missing'),{code:'REGION_MISSING'})}selectedId=r?.id||null;await S.setPref('selected',selectedId);M.install(r);
   if(close){dlg.close();if(r&&!M.matchesMode(live)){el('mapStatus').hidden=false;el('mapStatus').textContent='地図は別モード用・切替は探索設定から'}}else refreshList()
  }catch(e){err(e)}
 }
 async function reloadSelected(){if(selectedId){const r=await S.region(selectedId);if(r?.active)M.install(r);else await selectRegion(null,false)}}
 el('mNone').onclick=()=>selectRegion(null,true);el('mReloadList').onclick=refreshList;
 async function showSaved(r){
  opened=r;el('mSavedView').hidden=false;el('mSavedTitle').textContent=r.name;el('mSavedMeta').textContent='保存地図プレビュー（現在地は使用しません）｜ '+r.active.source.attribution;
  const c=el('mSavedCanvas'),v=r.active,geo=rectFor(c,v.center,Math.max(v.bounds[2]-v.bounds[0],(v.bounds[3]-v.bounds[1])*16/9)*1.08),token=++savedToken;
  const idx=new Map(v.items.map(i=>[S.coord(i.z,i.x,i.y),i]));
  await preview(c,{...v.source,min:v.min,max:v.max},geo,token,t=>t===savedToken,(z,x,y)=>idx.get(S.coord(z,x,y)));
  if(token!==savedToken)return;overlay(c,c.getContext('2d'),geo,v.bounds);el('mSavedView').scrollIntoView({block:'nearest'});
 }
 el('mUse').onclick=()=>{if(opened)selectRegion(opened,true)};
 function edit(r){
  if(!modeGuard())return;editing=r.id;const v=r.active;editingZoom=[v.min,v.max];el('mName').value=r.name;center=[...v.center];previewCenter=[...center];previewSpan=Math.max(v.bounds[2]-v.bounds[0],(v.bounds[3]-v.bounds[1])*16/9)*1.25;el('mRadius').value=String(v.radius);
  if(v.source.kind==='sample'){el('mSource').value=v.source.style;el('mFileBlock').hidden=true;setSource(S.sample(v.source.style),false)}
  else{el('mSource').value='file';el('mFileBlock').hidden=false;el('mRights').checked=false;setSource(null,false);message('新しい版の適法な .kmap ファイルを選択してください。旧地図は完成まで保持します。')}
  tab('plan');if(source){el('mMin').value=String(v.min);el('mMax').value=String(v.max)}queuePlan();drawPlanner()
 }
 setSource(source,false);
 S.pref('selected').then(async id=>{selectedId=id||null;await reloadSelected()}).catch(()=>{});
 window.KinokoMaps=Object.freeze({open,refreshList,selected:()=>selectedId});
})();
