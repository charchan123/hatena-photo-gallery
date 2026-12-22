'use strict';
// Installed once from vault.js. Neither the catalog key nor a decryption key is retained.
function installRecovery({dbOpen,read,authorize,random,hexOK,unhex,enc,dec,equal,error,ident,time,finite,list,str}){
 const SLOT='checkpoint-463',DOMAIN='kinoko/demo/checkpoint/v1',MAX=8*1024**2;
 const dlg=$('rescue'),pass=$('rescueKey'),again=$('rescueAgain'),result=$('rescueResult'),bar=$('safety');
 let owner=null,pending=false,epoch=0,unlocked=null,busy=false,queue=Promise.resolve(),timer,opening=false;
 let notice='',reload=performance.getEntriesByType('navigation')[0]?.type==='reload'||!!document.wasDiscarded;
 const fail=(msg='format')=>{throw Error(msg)};
 const available=()=>!!owner||pending;
 const active=()=>!!owner&&!live&&!restoredRecord&&owner.id===activeSession;
 const writable=()=>!live&&!restoredRecord&&!document.hidden&&!window.kinokoPwaUpdateLock&&!window.kinokoMapBusy&&!window.kinokoVaultBusy;
 const clear=()=>{pass.value=again.value='';unlocked=null;result.textContent='';$('rescueInfo').textContent='';$('rescueChoices').hidden=true;epoch++;busy=false};
 function close(){clear();if(dlg.open)dlg.close()}
 function status(){
  const msg=restoredRecord?'':live?(phase==='paused'?'測位停止中・再開まで欠測／再読込で消失':'実GPSは保存されません。再読込で消失します')
   :active()?owner.message:phase==='ready'?notice||(pending?'中断された探索があります ›':reload?'再読込後は合成GPSです。実GPSは復元不可 ›':'合成GPSで起動・前回の実GPSは復元不可 ›')
   :phase==='done'?'':'合成GPS・途中保存なし';
  bar.hidden=!msg;bar.textContent=msg;bar.disabled=live||(!active()&&phase!=='ready');
  bar.classList.toggle('bad',!!owner?.failed||!!notice||live);
 }
 function detach(){owner=null;clearTimeout(timer);if(dlg.open)close()}
 async function slot(){
  const db=await dbOpen();
  try{return await new Promise((ok,no)=>{
   const tx=db.transaction('vault'),q=tx.objectStore('vault').get(SLOT);
   tx.oncomplete=()=>ok(q.result??null);tx.onabort=()=>no(tx.error||Error('abort'))
  })}finally{db.close()}
 }
 // Serialize against other tabs using one read/compare/write transaction, including both generations.
 async function replace(expected,next,valid){
  const db=await dbOpen();
  try{await new Promise((ok,no)=>{
   let t;try{t=db.transaction('vault','readwrite',{durability:'strict'})}catch{t=db.transaction('vault','readwrite')}
   const s=t.objectStore('vault'),q=s.get(SLOT);let reason;
   q.onsuccess=()=>{try{
    if(live||!valid())fail('cancel');
    if(!equal(q.result??null,expected))fail('conflict');
    if(next)s.put(next);else s.delete(SLOT)
   }catch(e){reason=e;t.abort()}};
   t.oncomplete=ok;t.onabort=()=>no(reason||t.error||Error('abort'))
  })}finally{db.close()}
 }
 async function key(password,salt,usage){
  const bytes=enc.encode(password);
  try{
   const k=await crypto.subtle.importKey('raw',bytes,'PBKDF2',false,['deriveKey']);
   return await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',iterations:600000,salt:enc.encode(DOMAIN+'/'+salt)},k,{name:'AES-GCM',length:256},false,[usage])
  }finally{bytes.fill(0)}
 }
 const params=b=>({name:'AES-GCM',iv:unhex(b.iv),additionalData:enc.encode(JSON.stringify([DOMAIN,SLOT,b.salt,b.iv,b.rev])),tagLength:128});
 async function decrypt(b,password){
  if(!b||!hexOK(b.rev,32)||!hexOK(b.salt,64)||!hexOK(b.iv,24)||!(b.cipher instanceof ArrayBuffer)||b.cipher.byteLength>MAX+16)fail();
  const k=await key(password,b.salt,'decrypt');
  const bytes=new Uint8Array(await crypto.subtle.decrypt(params(b),k,b.cipher));
  try{return check(JSON.parse(dec.decode(bytes)))}finally{bytes.fill(0)}
 }
 function check(r){
  if(!r||r.schema!==1||r.source!=='built-in-simulation-v1'||!ident(r.id)||!str(r.day,64)||
    !time(r.startedAt)||!time(r.savedAt)||!['running','paused','done'].includes(r.phase)||
    (r.phase==='done'?!time(r.endedAt):r.endedAt!==null)||typeof r.gap!=='boolean'||
    !['normal','bad','lost','noalt','jump','still'].includes(r.mode)||![1,5,20,60,120].includes(r.speed)||
    ![0,3600,10800,18000].includes(r.simLimit)||!finite(r.elapsed,0,20001)||r.lastSample!==Math.floor(r.elapsed)||
    !finite(r.metres,0,100000)||!finite(r.walked,0,lengthM)||!['','位置飛び','信号消失','精度低下'].includes(r.problem)||
    !(r.localChoice===null||Array.isArray(r.localChoice)&&r.localChoice.length===2&&ident(r.localChoice[0])&&/^pack-[0-9a-f]{64}$/.test(r.localChoice[1]))||
    !MapStore.referenceOK(r.mapChoice)||!MapStore.referenceOK(r.mapStart)||
    !list(r.samples,22000,a=>Array.isArray(a)&&a.length===6&&a.every((x,i)=>Number.isFinite(x)||i===4&&x===null))||
    !list(r.altitudes,24000,a=>Array.isArray(a)&&a.length===2&&finite(a[0],0,r.elapsed)&&(a[1]===null||finite(a[1],-1000,10000)))||
    !list(r.pauses,2000,p=>time(p.pausedAt)&&finite(p.elapsed,0,r.elapsed)&&(p.open===true?p.resumedAt===null:time(p.resumedAt)&&p.resumedAt>=p.pausedAt)))fail();
  const valid=i=>Number.isInteger(i)&&i>=0&&i<r.samples.length;
  if(!list(r.track,22000,s=>list(s,22000,valid)&&s.length)||r.track.flat().length>22000||
    (r.samples.length?(!valid(r.start)||r.start!==r.track[0]?.[0]||!valid(r.end)):r.start!==null||r.end!==null)||
    !list(r.discoveries,2000,d=>ident(d.id)&&valid(d.point)&&str(d.name,64)&&str(d.memo,320)&&time(d.foundAt)&&
      (d.guideId===null||guide.has(d.guideId))&&['キノコ','お気に入り','再訪候補','不明・候補名','目印'].includes(d.kind))||
      new Set(r.discoveries.map(d=>d.id)).size!==r.discoveries.length)fail();
  return r
 }
 function save(){
  if(!active()||owner.closing)return queue;
  const o=owner;
  const attempt=++o.attempt;
  let bytes,at;
  try{
   const r=check(demoEvidence.checkpoint());at=clock(r.elapsed);
   bytes=enc.encode(JSON.stringify(r));if(bytes.length>MAX)fail('size');
  }catch(e){bytes?.fill(0);o.failed=true;o.message='途中保存できません・記録を確認';status();return queue}
  o.message='途中保存中…';status();
  // New random salt + new key per unlock. Allocate IV synchronously, even aborted writes consume it.
  const seq=++o.counter;
  let box;
  try{box={salt:o.salt,rev:random(16),iv:o.prefix+seq.toString(16).padStart(8,'0')}}
  catch{bytes.fill(0);o.failed=true;o.message='乱数生成失敗・途中保存できません';status();return queue}
  queue=queue.then(async()=>{
   try{
    if(seq>0xffffffff||o.conflict)fail('conflict');
    box.cipher=await crypto.subtle.encrypt(params(box),o.key,bytes);
    const next={slot:SLOT,current:box,previous:o.good};
    await replace(o.expected,next,()=>!o.conflict);
    o.expected=next;o.good=box;if(attempt===o.attempt){o.failed=false;o.message='途中保存済み '+at+'  ›'}
    if(o===owner)pending=true
   }catch(e){
    if(e.message==='conflict')o.conflict=true;
    o.failed=true;o.message=o.conflict?'別タブと競合・途中保存停止':e.name==='QuotaExceededError'?'容量不足・途中保存失敗':'途中保存失敗・再試行してください'
   }finally{bytes.fill(0);status()}
  });
  return queue
 }
 function arm(){
  clearTimeout(timer);
  if(owner||unlocked)timer=setTimeout(lock,300000)
 }
 function lock(){
  close();
  if(!active())return;
  const o=owner;
  if(phase==='running'){demoEvidence.pause();phase='paused'}
  save();pending=true;
  for(const d of document.querySelectorAll('dialog[open]'))d.close();
  reset();window.KinokoMaps?.leaveReview();status();
  queue.then(()=>{
   if(o.failed)notice='最後の保存に失敗。保存済み分を確認してください';
   if(!document.hidden)probe()
  })
 }
 async function probe(){
  if(live||owner||restoredRecord||phase!=='ready'||opening||dlg.open)return;
  try{
   await queue;const r=await slot();pending=!!r;
   if(pending&&!document.hidden&&!owner&&!live&&phase==='ready'&&!document.querySelector('dialog[open]'))await show(false)
  }catch{notice='途中記録を確認できません。保存領域を確認してください'}
  status()
 }
 function disable(v){
  busy=v;
  for(const b of dlg.querySelectorAll('button:not(#rescueClose),input'))b.disabled=v;
 }
 async function show(starting){
  if(!writable()||dlg.open||opening||(!owner&&phase!=='ready'))return;
  clear();const id=epoch;opening=true;
  for(const k of ['rescueSkip','rescueForm','rescueDelete','rescueSave','rescueLock'])$(k).hidden=true;
  $('rescueTitle').textContent='合成探索の途中保存';$('rescueInfo').textContent='保存領域を確認中…';dlg.showModal();disable(true);
  try{
   await queue;
   if(id!==epoch)return;
   if(active()){
    $('rescueInfo').textContent=owner.message+'。非表示・5分無操作でロック。復元には履歴のパスフレーズが必要です。';
    $('rescueSave').hidden=$('rescueLock').hidden=false;return
   }
   const [r,catalog]=await Promise.all([slot(),read()]);
   if(id!==epoch||!writable())return;
   pending=!!r;
   $('rescueTitle').textContent=r?'中断された探索があります':'合成探索の途中保存';
   $('rescueInfo').textContent=r?'最後に保存できた合成探索を確認します。実GPSは保存されていません。':
    '15秒ごとと発見登録時などに暗号化します。非表示・5分無操作でロックします。合成データだけを入力してください。'+(catalog?'':'初回は16〜256文字で履歴のパスフレーズを設定します。');
   $('rescueAgainLabel').hidden=!!catalog||!!r;$('rescueForm').hidden=false;
   $('rescueSkip').hidden=!!r||!starting;
   $('rescueUnlock').textContent=r?'解除して確認':'自動保存を有効にして開始';
   $('rescueForm').onsubmit=e=>{e.preventDefault();unlock(id,r,catalog)};
  }catch{if(id===epoch){result.textContent='保存領域の読み込みに失敗しました。';$('rescueSkip').hidden=!starting}}
  finally{opening=false;if(id===epoch)disable(false);status()}
 }
 async function unlock(id,r,catalog){
  if(busy||id!==epoch||!writable())return;
  const valid=()=>id===epoch&&dlg.open&&writable()&&phase==='ready';
  let pw=pass.value;const matches=pw===again.value;pass.value=again.value='';
  if(pw.length<16||pw.length>256||(!catalog&&!r&&!matches)){result.textContent='16〜256文字で入力し、確認欄も合わせてください。';return}
  disable(true);result.textContent='鍵と記録を確認中…';
  try{
   if(r&&!catalog)fail('format');
   await authorize(pw,catalog,valid);
   if(!valid())return;
   let record=null,good=null,fallback=false,map=null;
   if(r){
    for(const b of [r.current,r.previous]){
     if(!b)continue;
     try{record=await decrypt(b,pw);good=b;break}catch{fallback=true}
    }
    if(!valid())return;
    if(!record){
     result.textContent='復号できる世代がありません。元データは保持しています。';
     if(catalog){unlocked={expected:r};$('rescueDelete').hidden=false;arm()}
     return
    }
    const rows=await MapStore.list();
    map=MapStore.resolveReference(record.mapChoice,rows);
    if(record.localChoice&&!record.mapChoice){
     const [id,source]=record.localChoice;
     map.region=rows.find(x=>x.id===id&&x.active?.source.kind==='local'&&x.active.source.id===source&&x.active.status==='complete')||null
    }
   }
   const salt=random(32),k=await key(pw,salt,'encrypt');
   if(!valid())return;
   if(!equal(await slot(),r))fail('conflict');
   if(!valid())return;
   unlocked={expected:r,record,good,map,key:k,salt,attempt:0,counter:0,prefix:random(8),failed:false,message:'途中保存を準備中'};
   if(!r){activate('start');return}
   $('rescueForm').hidden=true;$('rescueChoices').hidden=false;$('rescueDelete').hidden=false;
   $('rescueContinue').hidden=$('rescueEnd').hidden=record.phase==='done';
   $('rescueInfo').textContent=record.day+'　'+clock(record.elapsed)+' ／ '+Math.round(record.metres)+' m ／ 発見 '+record.discoveries.length+'件';
   result.textContent=(fallback?'最新記録に異常。前の正常な保存時点です。':'')+
    ({paused:'一時停止中',running:'探索中に中断',done:'終了済み・履歴未保存'})[record.phase]+
    '。'+((record.localChoice||record.mapChoice)&&!map.region?'同じ地図が見つかりません。':'')+'中断中の経路は補いません。';
   arm()
  }catch(e){if(id===epoch)result.textContent=error(e)}
  finally{pw='';if(id===epoch)disable(false)}
 }
 function activate(which){
  if(!writable()||!unlocked||phase!=='ready')return;
  const o=unlocked,r=o.record;
  if(r){
   try{demoEvidence.recover(r,o.map.region)}catch{result.textContent='復元できません。記録を保持します。';return}
  }
  close();notice='';reload=false;o.id=activeSession;owner=o;delete o.record;delete o.map;
  arm();o.message='途中記録を復元済み ›';
  if(which==='start'||which==='continue')begin();
  else if(which==='end'){finishDemo();view='auto';render()}
  else render()
 }
 async function discardActive(callback){
  if(!owner){callback();return}
  const o=owner;o.closing=true;
  try{
   await queue;
   if(owner!==o)return;
   if(o.expected)await replace(o.expected,null,()=>owner===o);
   if(owner===o){pending=false;detach();callback()}
  }catch(e){o.closing=false;window.alert(error(e))}
 }
 async function finishing(){
  if(!owner)return null;
  const o=owner;await queue;
  if(o!==owner||!active()||o.conflict)fail('conflict');
  return o.expected
 }
 $('rescueSave').onclick=()=>{close();save()};
 $('rescueClose').onclick=close;dlg.oncancel=e=>{e.preventDefault();close()};
 $('rescueSkip').onclick=()=>{if(writable()&&!busy&&!pending&&phase==='ready'){close();begin()}};
 $('rescueLock').onclick=lock;
 $('rescueInspect').onclick=()=>activate('inspect');
 $('rescueContinue').onclick=()=>activate('continue');
 $('rescueEnd').onclick=()=>{if(confirm('保存された地点で合成探索を終了しますか？'))activate('end')};
 $('rescueDelete').onclick=async()=>{
  if(!unlocked||busy||!confirm('この途中記録の両世代を破棄しますか？ 復元できません。'))return;
  const o=unlocked;disable(true);
  try{await replace(o.expected,null,()=>unlocked===o&&writable());pending=false;notice='';close();status()}
  catch(e){if(o===unlocked){result.textContent=error(e);disable(false)}}
 };
 $('protectMenu').onclick=()=>show(false);
 bar.onclick=()=>available()?show(false):$('settingsOpen').click();
 for(const ev of ['pointerdown','keydown','input'])document.addEventListener(ev,arm,{passive:true});
 document.addEventListener('visibilitychange',()=>document.hidden?lock():probe());
 window.addEventListener('pagehide',lock);document.addEventListener('freeze',lock);
 window.addEventListener('freeze',lock);document.addEventListener('resume',probe);
 window.addEventListener('pageshow',e=>{if(e.persisted)probe()});
 setInterval(()=>{if(active()&&phase==='running'&&!document.hidden)save()},15000);
 window.Rescue=Object.freeze({active,available,start:()=>show(true),save,detach,discardActive,finishing,status,lock,
  archived:()=>{pending=false;notice='';detach()}});
 probe()
}
