'use strict';
// No plaintext storage; new captures must originate in demoEvidence. Legacy data is read-only.
(() => {
 const DB='kinoko-gps-v5944-vault', STORE='vault', ROOT='catalog', LEGACY='kinoko.preview592.synthetic.v1';
 const OLD_DB='kinoko-gps-v5943-vault', SLOT='single', FORMAT='kinoko-demo-vault', ITER=600000, LIMIT=8*1024*1024;
 const NEW_FORMAT='kinoko-demo-history-v1', MAX_RECORDS=30, MAX_BYTES=32*1024*1024, MAX_NONCES=4096;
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
 function oldHeader(v){
  if(!keys(v,fields)||v.slot!==SLOT||v.format!==FORMAT||v.version!==1||v.kdf!=='PBKDF2-SHA256'||v.iterations!==ITER||
   !/^[a-f0-9]{64}$/.test(v.salt)||!/^[a-f0-9]{24}$/.test(v.nonce)||!/^[a-f0-9]{32}$/.test(v.revision)||
   !(v.cipher instanceof ArrayBuffer)||v.cipher.byteLength<17||v.cipher.byteLength>LIMIT+16)fail('format');
  return v;
 }
 const oldAAD=v=>enc.encode(JSON.stringify([FORMAT,SLOT,1,'PBKDF2-SHA256',ITER,v.salt,v.nonce,v.revision,'synthetic-only']));
 async function derive(password,salt){
  const b=enc.encode(password);
  try{
   const base=await crypto.subtle.importKey('raw',b,'PBKDF2',false,['deriveKey']);
   return await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:unhex(salt),iterations:ITER},base,{name:'AES-GCM',length:256},false,['encrypt','decrypt']);
  }finally{b.fill(0)}
 }
 async function decryptOld(v,password){
  oldHeader(v);let plain;
  try{plain=new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:unhex(v.nonce),additionalData:oldAAD(v),tagLength:128},await derive(password,v.salt),v.cipher))}
  catch{fail('auth')}
  try{
   let wrapper;try{wrapper=JSON.parse(dec.decode(plain))}catch{fail('format')}
   if(!keys(wrapper,['record','sha256'])||!/^[a-f0-9]{64}$/.test(wrapper.sha256))fail('format');
   const r=validate(wrapper.record), bytes=enc.encode(JSON.stringify(r));
   try{if(await sha(bytes)!==wrapper.sha256)fail('format')}finally{bytes.fill(0)}
   return r;
  }finally{plain.fill(0)}
 }
 const hexOK=(s,n)=>typeof s==='string'&&s.length===n&&/^[a-f0-9]+$/.test(s);
 const boxOK=(v,isIndex)=>keys(v,['slot','nonce','revision','cipher'])&&(isIndex?v.slot==='index':hexOK(v.slot,32))&&
  hexOK(v.nonce,24)&&hexOK(v.revision,32)&&v.cipher instanceof ArrayBuffer&&v.cipher.byteLength>=17&&v.cipher.byteLength<=(isIndex?MAX_BYTES:LIMIT+16);
 const byteSize=row=>row?row.index.cipher.byteLength+row.records.reduce((n,b)=>n+b.cipher.byteLength,0):0;
 function newHeader(row){
  if(!keys(row,['slot','format','version','kdf','iterations','salt','index','records'])||row.slot!==ROOT||row.format!==NEW_FORMAT||row.version!==1||
    row.kdf!=='PBKDF2-SHA256'||row.iterations!==ITER||!hexOK(row.salt,64)||!boxOK(row.index,true)||!list(row.records,MAX_RECORDS,b=>boxOK(b,false))||
    new Set(row.records.map(b=>b.slot)).size!==row.records.length||
    new Set([row.index.nonce,...row.records.map(b=>b.nonce)]).size!==row.records.length+1||
    row.index.cipher.byteLength+row.records.reduce((n,b)=>n+b.cipher.byteLength,0)>MAX_BYTES)fail('format');
  return row;
 }
 const auth=(salt,b)=>enc.encode(JSON.stringify([NEW_FORMAT,1,'PBKDF2-SHA256',ITER,salt,b.slot,b.nonce,b.revision,'synthetic-only']));
 function freshNonce(used){const n=random(12);if(used.includes(n)||used.length>=MAX_NONCES)fail('random');used.push(n);return n}
 async function seal(value,k,salt,slot,used,max){
  const b={slot,nonce:freshNonce(used),revision:random(16)};const bytes=enc.encode(JSON.stringify(value));
  try{if(bytes.byteLength>max)fail('size');b.cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv:unhex(b.nonce),additionalData:auth(salt,b),tagLength:128},k,bytes);return b}
  finally{bytes.fill(0)}
 }
 async function unseal(box,k,salt){
  let bytes;
  try{bytes=new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:unhex(box.nonce),additionalData:auth(salt,box),tagLength:128},k,box.cipher))}
  catch{fail('auth')}
  try{return JSON.parse(dec.decode(bytes))}catch{fail('format')}finally{bytes.fill(0)}
 }
 async function recordHash(r){const bytes=enc.encode(JSON.stringify(r));try{return await sha(bytes)}finally{bytes.fill(0)}}
 function thumb(r){
  // Never join separate segments in the thumbnail. At most 16 segments / 8 samples each.
  const segs=r.track,chosen=segs.length<=16?segs:Array.from({length:16},(_,i)=>segs[Math.floor(i*(segs.length-1)/15)]);
  return chosen.map(s=>s.length<=8?s.map(p=>[p.x,p.y]):Array.from({length:8},(_,i)=>{const p=s[Math.floor(i*(s.length-1)/7)];return [p.x,p.y]}));
 }
 function summary(r,b,hash){
  return {slot:b.slot,nonce:b.nonce,revision:b.revision,id:r.id,hash,day:r.day,startedAt:r.startedAt,elapsed:r.elapsed,metres:r.metres,
   discoveries:r.discoveries.map(d=>({name:d.name,kind:d.kind,memo:d.memo})),thumbnail:thumb(r)};
 }
 function baseMeta(m){const {mapStart,mapChoice,...base}=m;return base}
 function metaOK(m){
  if(!m||typeof m!=='object')return false;
  if(Object.hasOwn(m,'mapStart')&&!MapStore.referenceOK(m.mapStart)||Object.hasOwn(m,'mapChoice')&&!MapStore.referenceOK(m.mapChoice))return false;
  return keys(baseMeta(m),['slot','nonce','revision','id','hash','day','startedAt','elapsed','metres','discoveries','thumbnail'])&&
   hexOK(m.slot,32)&&hexOK(m.nonce,24)&&hexOK(m.revision,32)&&ident(m.id)&&hexOK(m.hash,64)&&str(m.day,64)&&time(m.startedAt)&&
   finite(m.elapsed,0,20001)&&finite(m.metres,0,100000)&&list(m.discoveries,2000,d=>keys(d,['name','kind','memo'])&&str(d.name,64)&&str(d.memo,320)&&['キノコ','お気に入り','再訪候補','不明・候補名','目印'].includes(d.kind))&&
   list(m.thumbnail,16,s=>list(s,8,p=>Array.isArray(p)&&p.length===2&&p.every(n=>finite(n,-1000,1000)))&&s.length)&&m.thumbnail.length;
 }
 function checkIndex(idx,row){
  if(!keys(idx,['schema','entries','used','migrations'])||idx.schema!==1||!list(idx.entries,MAX_RECORDS,metaOK)||
   !list(idx.used,MAX_NONCES,v=>hexOK(v,24))||new Set(idx.used).size!==idx.used.length||
   !list(idx.migrations,MAX_NONCES,m=>keys(m,['id','hash'])&&ident(m.id)&&hexOK(m.hash,64))||
   new Set(idx.migrations.map(m=>m.id)).size!==idx.migrations.length||
   idx.entries.length!==row.records.length||new Set(idx.entries.map(m=>m.id)).size!==idx.entries.length||
   new Set(idx.entries.map(m=>m.slot)).size!==idx.entries.length||!idx.used.includes(row.index.nonce)||
   idx.entries.some(m=>!idx.used.includes(m.nonce)||!row.records.some(b=>b.slot===m.slot&&b.nonce===m.nonce&&b.revision===m.revision)))fail('format');
  return idx;
 }
 async function openRecord(session,meta){
  const box=session.row.records.find(b=>b.slot===meta.slot);
  if(!box)fail('format');
  const wrapper=await unseal(box,session.key,session.row.salt);
  if(!keys(wrapper,['record','sha256'])||wrapper.sha256!==meta.hash)fail('format');
  const r=validate(wrapper.record),hash=await recordHash(r);
  if(hash!==meta.hash||!equal(summary(r,box,hash),baseMeta(meta)))fail('format');
  return r;
 }
 async function makeRow(s,idx,records){
  // Index nonce must be included in its own authenticated used-nonce ledger.
  const b={slot:'index',nonce:freshNonce(idx.used),revision:random(16)};
  const row={slot:ROOT,format:NEW_FORMAT,version:1,kdf:'PBKDF2-SHA256',iterations:ITER,salt:s.row.salt,index:b,records};
  const bytes=enc.encode(JSON.stringify(idx));
  try{if(bytes.byteLength>MAX_BYTES)fail('size');b.cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv:unhex(b.nonce),additionalData:auth(row.salt,b),tagLength:128},s.key,bytes)}
  finally{bytes.fill(0)}
  if(b.cipher.byteLength+records.reduce((n,r)=>n+r.cipher.byteLength,0)>MAX_BYTES)fail('size');
  newHeader(row);checkIndex(idx,row);
  const verified=checkIndex(await unseal(b,s.key,row.salt),row);if(!equal(verified,idx))fail('format');return row;
 }
 function equal(a,b){
  if(a===b)return true;if(a==null||b==null||typeof a!==typeof b)return false;
  if(a instanceof ArrayBuffer||b instanceof ArrayBuffer){if(!(a instanceof ArrayBuffer&&b instanceof ArrayBuffer)||a.byteLength!==b.byteLength)return false;const x=new Uint8Array(a),y=new Uint8Array(b);return !x.some((v,i)=>v!==y[i])}
  if(typeof a==='object'){if(Array.isArray(a)!==Array.isArray(b))return false;const ka=Object.keys(a),kb=Object.keys(b);return ka.length===kb.length&&ka.every(k=>Object.prototype.hasOwnProperty.call(b,k)&&equal(a[k],b[k]))}
  return false;
 }
 // DB v4.3 is never written or deleted. Missing DB is not created (creation transaction aborted).
 function dbOpen(old=false){
  return new Promise((resolve,reject)=>{
   if(!isSecureContext||!crypto.subtle||!window.indexedDB){reject(Error('unsupported'));return}
   const req=indexedDB.open(old?OLD_DB:DB,1);let absent=false,finished=false;
   req.onupgradeneeded=()=>{if(old){absent=true;req.transaction.abort()}else req.result.createObjectStore(STORE,{keyPath:'slot'})};
   req.onerror=()=>{if(absent)resolve(null);else reject(req.error);finished=true};
   req.onblocked=()=>{finished=true;reject(Error('blocked'))};
   req.onsuccess=()=>{const db=req.result;if(finished){db.close();return}db.onversionchange=()=>db.close();resolve(db)};
  });
 }
 async function read(old=false){
  const db=await dbOpen(old);if(!db)return null;
  try{return await new Promise((resolve,reject)=>{
   const tx=db.transaction(old?'records':STORE,'readonly'),q=tx.objectStore(old?'records':STORE).get(old?SLOT:ROOT);
   tx.oncomplete=()=>resolve(q.result??null);tx.onabort=()=>reject(tx.error||Error('abort'));tx.onerror=()=>{};
  })}finally{db.close()}
 }
 async function commit(expected,next,valid,checkpoint=null){
  if(live)fail('source');
  const db=await dbOpen();
  try{return await new Promise((resolve,reject)=>{
   let tx;try{tx=db.transaction(STORE,'readwrite',{durability:'strict'})}catch{tx=db.transaction(STORE,'readwrite')}
   const store=tx.objectStore(STORE),q=store.get(ROOT);let reason;
   tx.oncomplete=()=>resolve();tx.onabort=()=>reject(reason||tx.error||Error('abort'));tx.onerror=()=>{};
   q.onsuccess=()=>{try{if(live)fail('source');if(!valid())fail('cancel');if(!equal(q.result??null,expected))fail('conflict');store.put(newHeader(next));
    if(checkpoint){
     const c=store.get('checkpoint-463');
     c.onsuccess=()=>{if(!valid()||!equal(c.result,checkpoint)){reason=Error('conflict');tx.abort()}else store.delete('checkpoint-463')}
    }}catch(e){reason=e;tx.abort()}};
  })}finally{db.close()}
 }
 let session=null,observed=null,action='',epoch=0,busy=false,lockedTimer=0,channel=null,oldChannel=null,selecting=false,historyPage=0;
 const HISTORY_PAGE_SIZE=15;
 try{channel=new BroadcastChannel(DB);oldChannel=new BroadcastChannel(OLD_DB)}catch{}
 const messages={auth:'パスフレーズが違うか、保存データが破損しています。',format:'保存データの形式が不正か、整合性を確認できません。',source:'合成探索の終了記録だけ保存できます。実GPSは保存しません。',conflict:'別のタブで保存領域が変更されました。閉じて開き直してください。',size:'保存容量または記録サイズの上限です。元の記録は変更していません。',full:'最大30件です。必要な履歴を確認し、不要な履歴を削除してから保存してください。',duplicate:'同じ探索IDが既にあります。上書きはしません。',random:'乱数の重複または更新上限を検出し保存を停止しました。',cancel:'処理を中止しました。',blocked:'別のタブが保存領域を使用中です。',unsupported:'安全な保存に対応していない環境です。','pause-range':'休止時間が異常に長いため再生できません。記録は保持しています。'};
 const error=e=>messages[e?.message]||(e?.name==='QuotaExceededError'?'保存容量が不足しています。既存記録は変更していません。':'保存領域を処理できません。既存記録を確認して再試行してください。');
 function guard(){return !live&&!document.hidden&&!window.kinokoPwaUpdateLock&&!window.kinokoMapBusy}
 function clearInputs(){pass.value=repeat.value=$('migrationPass').value=''}
 function clearError(){$('vaultError').hidden=true;$('vaultError').textContent='';pass.removeAttribute('aria-invalid');repeat.removeAttribute('aria-invalid')}
 function formError(msg,field=pass){$('vaultError').textContent=msg;$('vaultError').hidden=false;field.setAttribute('aria-invalid','true');field.focus()}
 for(const field of [pass,repeat])field.addEventListener('input',clearError);
 function clearList(){
  $('historyRows').replaceChildren();$('vaultCount').textContent='';$('historyPages').hidden=true;delete $('historyPages').dataset.pages;$('historyPrev').disabled=$('historyNext').disabled=true;$('historyPage').textContent='';historyPage=0;HistorySearch.clear();clearError();
  $('historyFilters').open=false;$('migrationStatus').textContent='';$('migrationBox').hidden=true;$('vaultUnlocked').hidden=true;
 }
 function setBusy(v){
  busy=v;window.kinokoVaultBusy=v;
  for(const id of ['vaultSubmit','vaultLegacyErase','vaultPass','vaultRepeat','migrationPass','migrationGo'])$(id).disabled=v;
  for(const b of $('historyRows').querySelectorAll('button'))b.disabled=v;
 if(v){$('historyPrev').disabled=true;$('historyNext').disabled=true}else if(session&&dialog.open){const pages=Number($('historyPages').dataset.pages)||1;$('historyPrev').disabled=historyPage===0;$('historyNext').disabled=historyPage>=pages-1}
 }
 function dropSession(){
  epoch++;clearInputs();clearTimeout(lockedTimer);session=observed=null;window.kinokoVaultUnlocked=false;action='';clearList();status.textContent='';
  $('vaultTitle').textContent='保存済み記録・ロック中';$('vaultForm').hidden=true;
 }
 function lock(){
  if(window.Rescue?.active())Rescue.lock();
  dropSession();window.KinokoReplay?.clear();lockVaultRecord();
  if(dialog.open)dialog.close();
 }
 function arm(){clearTimeout(lockedTimer);if(session)lockedTimer=setTimeout(lock,300000)}
 for(const ev of ['pointerdown','keydown','input'])document.addEventListener(ev,arm,{passive:true});
 document.addEventListener('visibilitychange',()=>{if(document.hidden)lock()});window.addEventListener('pagehide',lock);document.addEventListener('freeze',lock);
 window.addEventListener('pageshow',e=>{if(e.persisted)lock()});
 if(channel)channel.onmessage=()=>{if(session||dialog.open||restoredRecord)lock()};
 if(oldChannel)oldChannel.onmessage=()=>{if(session||dialog.open)lock()};
 dialog.addEventListener('cancel',e=>{e.preventDefault();lock()});
 dialog.addEventListener('close',()=>{clearInputs();if(!selecting&&!restoredRecord&&session&&!dialog.open)dropSession()});
 $('vaultClose').onclick=lock;$('historyLock').onclick=lock;
 function legacyWarning(){try{$('vaultLegacy').hidden=!Object.keys(localStorage).includes(LEGACY)}catch{$('vaultLegacy').hidden=true}}
 async function open(which){
  if(busy||!guard()||(which==='save'?(phase!=='done'||!demoEvidence.eligible()):phase!=='ready'))return;
  if($('book').open)$('book').close();
  dropSession();action=which;const id=epoch;
  $('vaultTitle').textContent=which==='save'?'記録を暗号化して保存':'保存済み記録・ロック中';
  status.textContent='保存領域を確認中…';legacyWarning();if(!dialog.open)dialog.showModal();setBusy(true);
  try{
   const row=await read();if(id!==epoch)return;observed=row;
   if(row)newHeader(row);
   $('vaultForm').hidden=false;$('vaultRepeatLabel').hidden=!!row;
   $('vaultSubmit').textContent=row?(which==='save'?'解除して追加保存':'ロック解除'):(which==='save'?'保存領域を作成して保存':'保存領域を作成');
   status.textContent=row?'パスフレーズを入力してください。':'初回のみ、新しい保存領域のパスフレーズを設定します。旧4.3の確認は解除後に行えます。';
  }catch(e){if(id===epoch)status.textContent=error(e)}
  finally{setBusy(false)}
 }
 async function unlocked(s,id){
  if(id!==epoch)return;session=s;window.kinokoVaultUnlocked=true;observed=null;$('vaultForm').hidden=true;$('vaultUnlocked').hidden=false;
  $('vaultTitle').textContent='探索履歴';status.textContent='解除中・合成記録のみ';renderList();arm();
  try{const old=await read(true);if(id!==epoch||session!==s)return;$('migrationBox').hidden=!old;
   if(old)$('migrationStatus').textContent='旧4.3の暗号化記録を検出しました。旧データは変更・削除しません。コピーする場合だけ旧パスフレーズを入力してください。'
  }catch(e){if(id===epoch){$('migrationBox').hidden=false;$('migrationStatus').textContent='旧4.3の保存領域を確認できません。旧データは変更していません。'}}
 }
 async function add(s,r,valid,migration=false){
  if(live||r?.source!=='built-in-simulation-v1'||(!migration&&!demoEvidence.eligible()))fail('source');
  validate(r);const hash=await recordHash(r),existing=s.idx.entries.find(m=>m.id===r.id),receipt=s.idx.migrations.find(m=>m.id===r.id);
  if(receipt&&migration){if(receipt.hash!==hash)fail('duplicate');if(existing){const old=await openRecord(s,existing);if(!equal(old,r))fail('duplicate')}return {duplicate:true,deleted:!existing}}
  if(existing&&(!migration||existing.hash!==hash))fail('duplicate');
  if(existing&&migration){const check=await openRecord(s,existing);if(!equal(check,r))fail('duplicate')}
  if(!existing&&s.idx.entries.length>=MAX_RECORDS)fail('full');
  const idx=structuredClone(s.idx),records=s.row.records.slice();
  if(!existing){
   const slot=random(16);if(records.some(b=>b.slot===slot))fail('random');
   const b=await seal({record:r,sha256:hash},s.key,s.row.salt,slot,idx.used,LIMIT);
   const m=summary(r,b,hash);if(!migration)m.mapStart=demoEvidence.mapStart();idx.entries.push(m);records.push(b);
   const verified=await openRecord({row:{...s.row,records},key:s.key},m);if(!equal(verified,r))fail('format');
  }
  if(migration)idx.migrations.push({id:r.id,hash});
  const next=await makeRow(s,idx,records);if(!valid())fail('cancel');
  // Rewriting the bounded encrypted catalog may require temporary storage.
  // The estimate is only advisory; IDB transaction failure still rolls back.
  let available=null;try{const v=await navigator.storage?.estimate?.();if(Number.isFinite(v?.usage)&&Number.isFinite(v?.quota))available=Math.max(0,v.quota-v.usage)}catch{}
  if(available!==null&&available<byteSize(next)+8*1024*1024)fail('size');
  const checkpoint=migration?null:await Rescue.finishing();
  if(!valid())fail('cancel');await commit(s.expected,next,valid,checkpoint);
  if(!migration)Rescue.archived();
  channel?.postMessage('changed');
  return {session:{key:s.key,row:next,idx,expected:next}};
 }
 $('vaultForm').onsubmit=async e=>{
  e.preventDefault();if(busy||!dialog.open||!guard()||!action)return;
  let password=pass.value,confirmation=repeat.value;clearInputs();
  const which=action,row=observed,id=epoch;
  if(password.length<16||password.length>256){formError('16〜256文字のパスフレーズを入力してください。');return}
  if(!row&&password!==confirmation){formError('確認入力が一致しません。',repeat);return}
  confirmation='';
  const valid=()=>id===epoch&&dialog.open&&guard()&&(which==='save'?phase==='done'&&demoEvidence.eligible():phase==='ready');
  clearError();setBusy(true);status.textContent='鍵導出・完全性確認中…';
  try{
   if(!valid())fail('cancel');
   let s;
   if(row){newHeader(row);const k=await derive(password,row.salt);password='';const idx=checkIndex(await unseal(row.index,k,row.salt),row);s={key:k,row,idx,expected:row}}
   else {const salt=random(32),k=await derive(password,salt);password='';s={key:k,row:{salt,records:[]},idx:{schema:1,entries:[],used:[],migrations:[]},expected:null}}
   if(!valid()||!equal(await read(),row))fail('conflict');
   if(which==='save'){
    const r=demoEvidence.capture();
    const result=await add(s,r,valid);
    if(id===epoch){dirty=false;reset();lock();savedNotice=true;render();window.alert('暗号化履歴に追加保存しました。')}
   }else{
    if(!row){const idx=structuredClone(s.idx),next=await makeRow(s,idx,[]);if(!valid())fail('cancel');await commit(null,next,valid);s={key:s.key,row:next,idx,expected:next};channel?.postMessage('changed')}
    if(valid())await unlocked(s,id)
   }
  }catch(e){if(id===epoch){status.textContent='保存領域を変更していません。';setBusy(false);formError(error(e));}}
  finally{password='';setBusy(false);clearInputs()}
 };
 function renderThumb(c,m){
  const cx=c.getContext('2d'),points=m.thumbnail.flat(),xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
  const l=Math.min(...xs),r=Math.max(...xs),top=Math.min(...ys),bottom=Math.max(...ys),z=Math.min(136/Math.max(1,r-l),98/Math.max(1,bottom-top));
  const pos=p=>[82+(p[0]-(l+r)/2)*z,60+(p[1]-(top+bottom)/2)*z];
  cx.fillStyle='#e1ebd9';cx.fillRect(0,0,164,128);
  for(const seg of m.thumbnail){const line=seg.map(pos);path(cx,line,'#fff',5);path(cx,line,'#28744e',3);disc(cx,...line[0],3,'#28593f')}
 }
 function renderList(){
  if(!session||!dialog.open)return;
  const {idx}=session,q=HistorySearch.key($('historyQuery').value.trim()),date=$('historyDate').value,kind=$('historyKind').value;
  const dateKey=m=>{const parts=m.day.match(/(\d{4})[年/.-](\d{1,2})[月/.-](\d{1,2})/);if(parts)return parts[1]+'-'+parts[2].padStart(2,'0')+'-'+parts[3].padStart(2,'0');const d=new Date(m.startedAt);return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')};
  let tr,dr,valid=true;
  try{tr=HistorySearch.range('Time',60);dr=HistorySearch.range('Dist',1);$('historyFilterError').hidden=true;$('historyFilterError').textContent=''}
  catch(e){valid=false;$('historyFilterError').textContent=e.message;$('historyFilterError').hidden=false}
  const matches=v=>HistorySearch.key(v).includes(q);
  const hits=valid?idx.entries.filter(m=>(!date||dateKey(m)===date)&&(!kind||m.discoveries.some(d=>d.kind===kind))&&m.elapsed>=tr[0]&&m.elapsed<tr[1]&&m.metres>=dr[0]&&m.metres<dr[1]&&
   (!q||[m.day,dateKey(m),...m.discoveries.flatMap(d=>[d.name,d.kind,d.memo])].some(matches))).sort((a,b)=>b.startedAt-a.startedAt):[];

  $('vaultCount').textContent=hits.length+' / '+idx.entries.length+'件（上限'+MAX_RECORDS+'件）・'+(byteSize(session.row)/1024**2).toFixed(2)+' / 32 MiB';const list=$('historyRows');list.replaceChildren();
  const pages=Math.max(1,Math.ceil(hits.length/HISTORY_PAGE_SIZE));historyPage=Math.min(historyPage,pages-1);$('historyPages').dataset.pages=String(pages);$('historyPages').hidden=pages<=1;$('historyPage').textContent=(historyPage+1)+' / '+pages+'ページ';$('historyPrev').disabled=busy||historyPage===0;$('historyNext').disabled=busy||historyPage>=pages-1;
  if(!hits.length){list.append(el('p',idx.entries.length?'条件に合う履歴がありません。':'探索履歴はありません。合成探索を終了して保存してください。'));return}
  for(const m of hits.slice(historyPage*HISTORY_PAGE_SIZE,(historyPage+1)*HISTORY_PAGE_SIZE)){
   const group=el('div','','history-row'),open=btn('',()=>select(m.slot),'history-open'),c=document.createElement('canvas');c.width=164;c.height=128;c.setAttribute('aria-hidden','true');renderThumb(c,m);
   const txt=el('span','');txt.append(HistorySearch.mark(el('strong',''),m.day,q),el('span','　'+clock(m.elapsed)+'　発見 '+m.discoveries.length+'件','history-meta'),el('small',Math.round(m.metres)+' m'),HistorySearch.mark(el('small',''),[...new Set(m.discoveries.map(d=>d.name))].join('、').slice(0,90)||'発見なし',q));
   if(q){const matched=m.discoveries.filter(d=>[d.name,d.kind,d.memo].some(matches));for(const d of matched.slice(0,8))txt.append(HistorySearch.mark(el('small','','hit-detail'),d.name+'・'+d.kind+(d.memo?'：'+d.memo:''),q));if(matched.length>8)txt.append(el('small','ほか '+(matched.length-8)+'件（履歴詳細で確認）'))}
   open.append(c,txt);group.append(open,btn('削除',()=>remove(m.slot),'danger'));list.append(group);
  }
  for(const b of list.querySelectorAll('button'))b.disabled=busy;
 }
 for(const id of HistorySearch.ids)$(id).addEventListener('input',()=>{historyPage=0;renderList()});
 $('historyClear').onclick=()=>{historyPage=0;HistorySearch.clear();renderList()};
 $('historyPrev').onclick=()=>{if(!busy){historyPage=Math.max(0,historyPage-1);renderList();$('historyRows').scrollIntoView({block:'start'})}};
 $('historyNext').onclick=()=>{if(!busy){historyPage++;renderList();$('historyRows').scrollIntoView({block:'start'})}};
 async function select(slot){
  if(busy||!session||!guard()||phase!=='ready')return;
  const s=session,id=epoch,m=s.idx.entries.find(m=>m.slot===slot);if(!m)return;
  setBusy(true);status.textContent='記録を復号中…';
  try{
   const r=await openRecord(s,m);
   const mapReview=await KinokoMaps.prepareReview(m);
   if(id!==epoch||!dialog.open||!guard())fail('cancel');
   if(!equal(await read(),s.row)||id!==epoch||!guard())fail('conflict');
   // First show restored source exactly; then initialize read-only playback from its beginning.
   selecting=true;dialog.close();clearList();restoreVaultRecord(r,mapReview);
   try{window.KinokoReplay.start(r)}catch(e){lockVaultRecord(true);throw e}
   arm();
  }catch(e){if(id===epoch){if(!dialog.open){dialog.showModal();$('vaultUnlocked').hidden=false;renderList()}status.textContent=error(e)}}
  finally{selecting=false;setBusy(false)}
 }
 // Explicit reassociation modifies only one entry in the authenticated catalog.
 // Existing entry ciphertexts, historical mapStart and migration receipts stay byte-identical.
 async function bindMap(){
  if(busy||!session||!guard()||!restoredRecord||!$('mapManager').open)return false;
  const s=session,id=epoch,r=restoredRecord,ref=KinokoMaps.bindingCandidate();
  if(ref===undefined||!MapStore.referenceOK(ref))return false;
  if(!confirm('この探索履歴1件の地図の紐づけを変更しますか？ 元の探索記録・他の履歴・通常の探索地図は変更しません。'))return false;
  const idx=structuredClone(s.idx),m=idx.entries.find(m=>m.id===r.id);
  if(!m)return false;
  m.mapChoice=ref;
  const valid=()=>id===epoch&&session===s&&guard()&&restoredRecord===r&&$('mapManager').open&&equal(ref,KinokoMaps.bindingCandidate());
  setBusy(true);
  try{
   const current=await MapStore.region(ref.regionId);
   if(!current||current.active?.status!=='complete'||!MapStore.samePlan(ref,MapStore.reference(current)))fail('conflict');
   if(!valid())fail('cancel');
   const next=await makeRow(s,idx,s.row.records.slice());
   let available=null;try{const v=await navigator.storage?.estimate?.();if(Number.isFinite(v?.usage)&&Number.isFinite(v?.quota))available=Math.max(0,v.quota-v.usage)}catch{}
   if(available!==null&&available<byteSize(next)+8*1024*1024)fail('size');
   if(!valid())fail('cancel');await commit(s.row,next,valid);channel?.postMessage('changed');
   if(id===epoch&&session===s){session={key:s.key,row:next,idx,expected:next};KinokoMaps.bindingChanged(m);arm();return true}
   return false
  }catch(e){if(id===epoch)$('mNotice').textContent=error(e);return false}
  finally{setBusy(false)}
 }
 function returnList(){
  if(!session||busy)return;
  lockVaultRecord(true);$('vaultTitle').textContent='探索履歴';$('vaultForm').hidden=true;$('vaultUnlocked').hidden=false;
  if(!dialog.open)dialog.showModal();unlocked(session,epoch);
 }
 async function remove(slot){
  if(busy||!session||!guard()||!confirm('選んだ履歴1件を永久に削除しますか？ 旧4.3の記録は削除しません。')||!confirm('削除を確定します。復元できません。'))return;
  const s=session,id=epoch,idx=structuredClone(s.idx),records=s.row.records.filter(b=>b.slot!==slot);
  idx.entries=idx.entries.filter(m=>m.slot!==slot);
  if(records.length===s.row.records.length)return;
  const valid=()=>id===epoch&&dialog.open&&guard()&&session===s;setBusy(true);
  try{const next=await makeRow(s,idx,records);if(!valid())fail('cancel');await commit(s.row,next,valid);channel?.postMessage('changed');
   if(id===epoch){session={key:s.key,row:next,idx,expected:next};status.textContent='選択した履歴を削除しました。';renderList();arm()}
  }catch(e){if(id===epoch)status.textContent=error(e)}finally{setBusy(false)}
 }
 $('migrationForm').onsubmit=async e=>{
  e.preventDefault();if(busy||!session||!guard()||!dialog.open)return;
  let password=$('migrationPass').value;clearInputs();
  if(password.length<16||password.length>256){$('migrationStatus').textContent='旧4.3のパスフレーズを入力してください。';return}
  if(!confirm('旧4.3の暗号化記録を確認し、新領域へコピーします。旧記録は変更も削除もしません。'))return;
  const s=session,id=epoch,valid=()=>id===epoch&&dialog.open&&guard()&&session===s;setBusy(true);
  try{
   const old=await read(true);if(!old)fail('format');const r=await decryptOld(old,password);password='';
   if(!valid()||!equal(await read(true),old)||!equal(await read(),s.row))fail('conflict');
   const result=await add(s,r,valid,true);
   if(id!==epoch)return;
   if(result.duplicate){$('migrationStatus').textContent=result.deleted?'この旧記録は移行済みで、新領域から削除されています。再追加しません。':'すでに同じ記録が移行されています。重複追加しません。';return}
   session=result.session;$('migrationStatus').textContent='コピー移行完了・全項目一致。旧4.3暗号文はそのまま保持しています。';renderList();arm();
  }catch(e){if(id===epoch)$('migrationStatus').textContent=error(e)+' 旧4.3記録は変更していません。'}
  finally{password='';setBusy(false);clearInputs()}
 };
 $('vaultLegacyErase').onclick=()=>{if(busy||!confirm('旧版の平文履歴だけを削除しますか？ 復元できません。'))return;try{localStorage.removeItem(LEGACY);$('vaultLegacy').hidden=true}catch{status.textContent='旧版の平文履歴を削除できません。'}};
 async function authorize(password,row,valid){
  if(!valid()||!equal(await read(),row))fail('conflict');
  if(row){
   newHeader(row);const k=await derive(password,row.salt);
   checkIndex(await unseal(row.index,k,row.salt),row);
  }else{
   const salt=random(32),k=await derive(password,salt);
   const next=await makeRow({key:k,row:{salt}},{schema:1,entries:[],used:[],migrations:[]},[]);
   if(!valid())fail('cancel');await commit(null,next,valid);channel?.postMessage('changed')
  }
 }
 installRecovery({dbOpen,read,authorize,random,hexOK,unhex,enc,dec,equal,error,ident,time,finite,list,str});
 window.KinokoVault=Object.freeze({bindMap,openSave:()=>open('save'),openRestore:()=>open('restore'),lock,dropSession,returnList,limits:Object.freeze({records:MAX_RECORDS,total:MAX_BYTES,record:LIMIT}),storageUsage:async()=>{const row=await read();if(row)newHeader(row);return {bytes:byteSize(row)}}});
})();
