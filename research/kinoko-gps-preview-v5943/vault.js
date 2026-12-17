'use strict';
// This module never accepts user-supplied coordinates or arbitrary records for encryption.
// Only the internal synthetic capture function can supply a snapshot.
(() => {
 const DB='kinoko-gps-v5943-vault', STORE='records', SLOT='single', LEGACY='kinoko.preview592.synthetic.v1';
 const FORMAT='kinoko-demo-vault', ITER=600000, LIMIT=8*1024*1024;
 const enc=new TextEncoder(), dec=new TextDecoder('utf-8',{fatal:true});
 const dialog=$('vaultDialog'), pass=$('vaultPass'), repeat=$('vaultRepeat'), status=$('vaultState');
 const fields=['slot','format','version','kdf','iterations','salt','nonce','revision','cipher'];
 const hex=b=>Array.from(new Uint8Array(b),v=>v.toString(16).padStart(2,'0')).join('');
 const unhex=s=>Uint8Array.from(s.match(/../g),v=>parseInt(v,16));
 const random=n=>hex(crypto.getRandomValues(new Uint8Array(n)));
 const sha=async bytes=>hex(await crypto.subtle.digest('SHA-256',bytes));
 const fail=code=>{throw Error(code)};
 const keys=(o,expected)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).length===expected.length&&expected.every(k=>Object.prototype.hasOwnProperty.call(o,k));
 const finite=(v,min,max)=>Number.isFinite(v)&&v>=min&&v<=max;
 const time=v=>Number.isSafeInteger(v)&&v>=0&&v<=8640000000000000;
 const str=(s,n)=>typeof s==='string'&&s.length<=n;
 const ident=s=>typeof s==='string'&&/^[a-f0-9]{24}$/.test(s);
 const list=(a,n,f)=>Array.isArray(a)&&a.length<=n&&a.every(f);
 function pointOK(p){
  return keys(p,['x','y','lat','lon','time','alt','accuracy','demoMetres'])&&finite(p.x,-1000,1000)&&finite(p.y,-1000,1000)&&
   finite(p.lat,-.01,.01)&&finite(p.lon,-.01,.01)&&Math.abs(p.lat+p.y/R/rad)<1e-12&&Math.abs(p.lon-p.x/R/rad)<1e-12&&
   finite(p.time,0,20001)&&(p.alt===null||finite(p.alt,-1000,10000))&&finite(p.accuracy,0,35)&&finite(p.demoMetres,0,lengthM);
 }
 function validate(r){
  if(!keys(r,['schema','source','id','day','startedAt','endedAt','elapsed','metres','walked','problem','pauses','samples','start','end','track','altitudes','discoveries','savedAt','updatedAt','state'])||
   r.schema!==2||r.source!=='built-in-simulation-v1'||r.state!=='complete'||!ident(r.id)||!str(r.day,64)||
   ![r.startedAt,r.endedAt,r.savedAt,r.updatedAt].every(time)||r.startedAt>r.endedAt||r.endedAt>r.savedAt||r.savedAt>r.updatedAt||
   !finite(r.elapsed,0,20001)||!finite(r.metres,0,100000)||!finite(r.walked,0,lengthM)||!['','信号消失','精度低下','位置飛び'].includes(r.problem)||
   !pointOK(r.start)||!pointOK(r.end)||!list(r.samples,22000,pointOK)||!r.samples.length||
   !list(r.track,22000,s=>list(s,22000,pointOK)&&s.length)||!r.track.length||r.track.reduce((n,s)=>n+s.length,0)>22000||
   !list(r.altitudes,22000,a=>Array.isArray(a)&&a.length===2&&finite(a[0],0,20001)&&(a[1]===null||finite(a[1],-1000,10000)))||
   !list(r.pauses,2000,p=>keys(p,['pausedAt','resumedAt','elapsed'])&&time(p.pausedAt)&&time(p.resumedAt)&&p.pausedAt<=p.resumedAt&&finite(p.elapsed,0,r.elapsed))||
   !list(r.discoveries,2000,d=>keys(d,['id','point','name','kind','guideId','memo','foundAt'])&&ident(d.id)&&pointOK(d.point)&&str(d.name,64)&&
    ['キノコ','お気に入り','再訪候補','不明・候補名','目印'].includes(d.kind)&&(d.guideId===null||guide.has(d.guideId))&&str(d.memo,320)&&time(d.foundAt)))fail('format');
  if(new Set(r.discoveries.map(d=>d.id)).size!==r.discoveries.length)fail('format');
  const sig=p=>JSON.stringify(p), sampleSet=new Set(r.samples.map(sig));
  if(sig(r.start)!==sig(r.track[0][0])||!sampleSet.has(sig(r.end))||
     r.track.some(s=>s.some(p=>!sampleSet.has(sig(p))))||r.discoveries.some(d=>!sampleSet.has(sig(d.point))))fail('format');
  return r;
 }
 function header(v){
  if(!keys(v,fields)||v.slot!==SLOT||v.format!==FORMAT||v.version!==1||v.kdf!=='PBKDF2-SHA256'||v.iterations!==ITER||
   !/^[a-f0-9]{64}$/.test(v.salt)||!/^[a-f0-9]{24}$/.test(v.nonce)||!/^[a-f0-9]{32}$/.test(v.revision)||
   !(v.cipher instanceof ArrayBuffer)||v.cipher.byteLength<17||v.cipher.byteLength>LIMIT+16)fail('format');
  return v;
 }
 const aad=v=>enc.encode(JSON.stringify([FORMAT,SLOT,1,'PBKDF2-SHA256',ITER,v.salt,v.nonce,v.revision,'synthetic-only']));
 async function key(password,salt){
  const b=enc.encode(password);
  try{
   const base=await crypto.subtle.importKey('raw',b,'PBKDF2',false,['deriveKey']);
   return await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:unhex(salt),iterations:ITER},base,{name:'AES-GCM',length:256},false,['encrypt','decrypt']);
  }finally{b.fill(0)}
 }
 async function encrypt(r,password,old){
  validate(r);
  const v={slot:SLOT,format:FORMAT,version:1,kdf:'PBKDF2-SHA256',iterations:ITER,salt:random(32),nonce:random(12),revision:random(16)};
  // Fresh random salt means a fresh per-write key; also refuse a repeated IV/salt/revision.
  if(old&&(v.salt===old.salt||v.nonce===old.nonce||v.revision===old.revision))fail('random');
  const recordBytes=enc.encode(JSON.stringify(r));let plain;
  try{
   plain=enc.encode(JSON.stringify({record:r,sha256:await sha(recordBytes)}));
   if(plain.byteLength>LIMIT)fail('size');
   v.cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv:unhex(v.nonce),additionalData:aad(v),tagLength:128},await key(password,v.salt),plain);
   return header(v);
  }finally{recordBytes.fill(0);plain?.fill(0)}
 }
 async function decrypt(v,password){
  header(v);let plain;
  try{plain=new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:unhex(v.nonce),additionalData:aad(v),tagLength:128},await key(password,v.salt),v.cipher))}
  catch{fail('auth')}
  try{
   let wrapper;try{wrapper=JSON.parse(dec.decode(plain))}catch{fail('format')}
   if(!keys(wrapper,['record','sha256'])||!/^[a-f0-9]{64}$/.test(wrapper.sha256))fail('format');
   const r=validate(wrapper.record), bytes=enc.encode(JSON.stringify(r));
   try{if(await sha(bytes)!==wrapper.sha256)fail('format')}finally{bytes.fill(0)}
   return r;
  }finally{plain.fill(0)}
 }
 function dbOpen(){
  return new Promise((resolve,reject)=>{
   if(!isSecureContext||!crypto.subtle||!window.indexedDB){reject(Error('unsupported'));return}
   const req=indexedDB.open(DB,1);
   req.onupgradeneeded=()=>req.result.createObjectStore(STORE,{keyPath:'slot'});
   req.onerror=()=>reject(req.error);req.onblocked=()=>reject(Error('blocked'));
   req.onsuccess=()=>{const db=req.result;db.onversionchange=()=>db.close();resolve(db)};
  });
 }
 async function read(){
  const db=await dbOpen();
  try{return await new Promise((resolve,reject)=>{
   const tx=db.transaction(STORE,'readonly'),req=tx.objectStore(STORE).get(SLOT);
   tx.oncomplete=()=>resolve(req.result??null);tx.onabort=()=>reject(tx.error||Error('abort'));tx.onerror=()=>{};
  })}finally{db.close()}
 }
 function equal(a,b){
  if(a===null||a===undefined||b===null||b===undefined)return (a==null&&b==null);
  // Include all stored fields, not merely the unauthenticated revision identifier.
  if(Object.keys(a).sort().join()!==Object.keys(b).sort().join())return false;
  for(const k of Object.keys(a)){
   if(k==='cipher'&&a[k] instanceof ArrayBuffer&&b[k] instanceof ArrayBuffer){
    const x=new Uint8Array(a[k]),y=new Uint8Array(b[k]);if(x.length!==y.length||x.some((v,i)=>v!==y[i]))return false;
   }else if(JSON.stringify(a[k])!==JSON.stringify(b[k]))return false;
  }
  return true;
 }
 async function commit(expected,next,valid){
  const db=await dbOpen();
  try{return await new Promise((resolve,reject)=>{
   let tx;try{tx=db.transaction(STORE,'readwrite',{durability:'strict'})}catch{tx=db.transaction(STORE,'readwrite')}
   const store=tx.objectStore(STORE),req=store.get(SLOT);let reason;
   tx.oncomplete=()=>resolve();tx.onabort=()=>reject(reason||tx.error||Error('abort'));tx.onerror=()=>{};
   req.onsuccess=()=>{
    try{
     if(!valid())fail('cancel');
     if(!equal(req.result??null,expected))fail('conflict');
     if(next)store.put(header(next));else store.delete(SLOT);
    }catch(e){reason=e;tx.abort()}
   };
  })}finally{db.close()}
 }
 let action='', observed=null,busy=false,epoch=0,lockedTimer=0,channel=null;
 try{channel=new BroadcastChannel(DB)}catch{}
 function liveGuard(){return !live&&!document.hidden&&!window.kinokoPwaUpdateLock&&!window.kinokoMapBusy}
 const messages={auth:'パスフレーズが違うか、保存データが破損しています。どちらかを判別することはできません。',format:'保存データの形式が不正または非対応です。復元できません。',source:'合成探索の終了記録だけ保存できます。実GPSは保存しません。',conflict:'別のタブで記録が変更されました。閉じて開き直してください。',size:'記録が容量上限を超えています。',random:'乱数の重複を検出しました。保存せず停止しました。',cancel:'処理を中止しました。',blocked:'別のタブが保存領域を使用中です。',unsupported:'安全な保存に対応していない環境です。'};
 function error(e){return messages[e?.message]||(e?.name==='QuotaExceededError'?'保存容量が不足しています。既存記録は変更していません。':'保存領域を処理できません。既存記録を確認して再試行してください。')}
 function clearInputs(){pass.value=repeat.value=''}
 function setBusy(v){busy=v;window.kinokoVaultBusy=v;$('vaultSubmit').disabled=v;$('vaultErase').disabled=v;$('vaultLegacyErase').disabled=v;$('vaultClose').disabled=v;pass.disabled=repeat.disabled=v}
 function lock(){
  epoch++;clearInputs();clearTimeout(lockedTimer);lockVaultRecord();
  if(dialog.open)dialog.close();
  observed=null;action='';
 }
 function arm(){clearTimeout(lockedTimer);if(restoredRecord)lockedTimer=setTimeout(lock,300000)}
 for(const event of ['pointerdown','keydown'])document.addEventListener(event,arm,{passive:true});
 document.addEventListener('visibilitychange',()=>{if(document.hidden)lock()});
 window.addEventListener('pagehide',lock);document.addEventListener('freeze',lock);
 window.addEventListener('pageshow',e=>{if(e.persisted)lock()});
 if(channel)channel.onmessage=()=>{if(restoredRecord||dialog.open)lock()};
 dialog.addEventListener('cancel',e=>{if(busy)e.preventDefault();else lock()});
 dialog.addEventListener('close',()=>{clearInputs();if(!busy&&!dialog.open){observed=null;action=''}});
 $('vaultClose').onclick=()=>{if(!busy)lock()};
 async function open(which){
  if(busy||!liveGuard()||(which==='save'?(phase!=='done'||!demoEvidence.eligible()):phase!=='ready'))return;
  if($('book').open)$('book').close();
  action=which;const id=++epoch;clearInputs();
  $('vaultTitle').textContent=which==='save'?'記録を暗号化して保存':'保存済み記録・ロック中';
  status.textContent='保存領域を確認中…';$('vaultForm').hidden=true;$('vaultErase').hidden=true;
  try{$('vaultLegacy').hidden=!Object.keys(localStorage).includes(LEGACY)}catch{$('vaultLegacy').hidden=true}
  // Only test existence of legacy storage. Never parse, migrate or display its content.
  dialog.showModal();setBusy(true);
  try{
   const old=await read();if(id!==epoch)return;observed=old;
   $('vaultErase').hidden=!old;
   if(old){try{header(old)}catch(e){status.textContent=error(e)+' 削除だけできます。';return}}
   if(which==='restore'&&!old){status.textContent='保存済み記録はありません。';return}
   $('vaultForm').hidden=false;$('vaultRepeatLabel').hidden=!!old||which!=='save';
   $('vaultSubmit').textContent=which==='save'?'暗号化して保存':'ロック解除して復元';
   status.textContent=which==='save'?(old?'保存済みの1件を置き換えます。現在のパスフレーズが必要です。':'新しいパスフレーズを設定してください。'):'パスフレーズを入力してください。';
  }catch(e){if(id===epoch)status.textContent=error(e)}
  finally{setBusy(false)}
 }
 $('vaultForm').onsubmit=async e=>{
  e.preventDefault();if(busy||!dialog.open||!liveGuard()||!action)return;
  let password=pass.value, confirmation=repeat.value;clearInputs();
  const which=action,old=observed,id=epoch;
  if(password.length<16||password.length>256){status.textContent='16〜256文字のパスフレーズを入力してください。';return}
  if(which==='save'&&!old&&password!==confirmation){status.textContent='確認入力が一致しません。';return}
  confirmation='';
  if(which==='save'&&old&&!window.confirm('保存済みの1件を新しい合成探索に置き換えますか？'))return;
  const valid=()=>id===epoch&&dialog.open&&liveGuard()&&(which==='save'?phase==='done'&&demoEvidence.eligible():phase==='ready');
  setBusy(true);status.textContent=which==='save'?'暗号化・保存中…':'復号・完全性確認中…';
  try{
   if(which==='save'){
    if(!valid())fail('source');
    const r=demoEvidence.capture();
    if(old)await decrypt(old,password);
    const next=await encrypt(r,password,old);
    // Verify readable authenticated bytes before committing; no plaintext storage.
    const verified=await decrypt(next,password);
    if(JSON.stringify(r)!==JSON.stringify(verified))fail('format');
    if(!valid())fail('cancel');
    await commit(old,next,valid);
    channel?.postMessage('changed');
    if(id===epoch){dirty=false;reset();dialog.close();observed=null;action='';window.alert('暗号化保存が完了しました。「記録」→「保存済み記録」から復元できます。')}
    // If hidden immediately after commit, retain the unsaved in-memory view rather than lose it.
   }else{
    const r=await decrypt(old,password);
    if(!valid())fail('cancel');
    if(!equal(await read(),old)||!valid())fail('conflict');
    dialog.close();restoreVaultRecord(r);observed=null;action='';arm();
   }
  }catch(e){if(id===epoch)status.textContent=error(e)}
  finally{password='';setBusy(false);clearInputs()}
 };
 $('vaultErase').onclick=async()=>{
  if(busy||!observed||!liveGuard())return;
  if(!confirm('保存済み記録を永久に削除しますか？ パスフレーズを忘れた場合も復元できません。')||
     !confirm('本当に削除しますか？ この操作は取り消せません。'))return;
  const old=observed,id=epoch;setBusy(true);
  try{await commit(old,null,()=>id===epoch&&liveGuard()&&dialog.open);channel?.postMessage('changed');
   if(id===epoch){observed=null;dialog.close();action='';window.alert('保存済み記録を削除しました。')}
  }catch(e){if(id===epoch)status.textContent=error(e)}finally{setBusy(false)}
 };
 $('vaultLegacyErase').onclick=()=>{
  if(busy||!confirm('旧版の平文履歴だけを削除しますか？ 復元できません。'))return;
  try{localStorage.removeItem(LEGACY);$('vaultLegacy').hidden=true}catch{status.textContent='旧版の履歴を削除できません。'}
 };
 window.KinokoVault=Object.freeze({openSave:()=>open('save'),openRestore:()=>open('restore'),lock});
})();
