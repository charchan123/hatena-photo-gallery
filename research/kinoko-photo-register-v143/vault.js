'use strict';
// Local file storage. No network code. The editing lock lives only in the current document.
const Vault=(()=>{
 const enc=new TextEncoder(), dec=new TextDecoder('utf-8',{fatal:true});
 const rand=n=>crypto.getRandomValues(new Uint8Array(n));
 const must=b=>{if(!b)throw Error('invalid')};
 const pack=b=>{let t='';for(let i=0;i<b.length;i+=8192)t+=String.fromCharCode(...b.subarray(i,i+8192));return btoa(t)};
 const bytes=(x,max)=>{must(typeof x==='string'&&x.length<=max);let a=Uint8Array.from(atob(x),c=>c.charCodeAt(0));must(pack(a)===x);return a};
 const id=x=>document.getElementById(x);
 const password=async p=>{must(typeof p==='string'&&p.length>=12&&p.length<=256&&p.trim().length>=12);let b=enc.encode(p);try{return await crypto.subtle.importKey('raw',b,'PBKDF2',false,['deriveKey'])}finally{b.fill(0)}};
 const derive=(key,salt)=>crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',iterations:600000,salt},key,{name:'AES-GCM',length:256},false,['encrypt','decrypt']);
 const opts=(h,iv)=>({name:'AES-GCM',iv,tagLength:128,additionalData:enc.encode(JSON.stringify(h))});
 let cfg,db,key,head,release,active=false,dirty=false,saving=false,busy=false,closing=false,serial=0,last=0,hidden=0,dialog,bar,latest,ready;
 const shape=(purpose,ts,seq,salt,iv)=>({format:'kinoko-142',v:1,scope:cfg.scope,purpose,created:ts,seq,kdf:'pbkdf2-sha256-600000',cipher:'aes-256-gcm',salt,iv});
 async function seal(data,k,purpose,seq){
  const salt=rand(32),iv=rand(12),h=shape(purpose,new Date().toISOString(),seq,pack(salt),pack(iv));
  const raw=enc.encode(JSON.stringify(data));must(raw.length<=10000000);
  try{return {...h,body:pack(new Uint8Array(await crypto.subtle.encrypt(opts(h,iv),await derive(k,salt),raw)))}}finally{raw.fill(0)}
 }
 // Detect duplicate object keys (including escaped spellings) before JSON.parse can overwrite them.
 function parse(text){
  const stack=[];let tokens=0;
  for(let i=0;i<text.length;i++){
   const c=text[i];
   if(c==='{'||c==='['){must(stack.length<24&&++tokens<=250000);stack.push(c==='{'?new Set():null)}
   else if(c==='}'||c===']'){must(stack.length);stack.pop()}
   else if(c==='"'){
    const start=i;
    while(++i<text.length&&text[i]!=='"')if(text[i]==='\\')i++;
    must(i<text.length);let j=i+1;
    while(j<text.length&&/\s/.test(text[j]))j++;
    if(text[j]===':'){
     const k=JSON.parse(text.slice(start,i+1)),keys=stack.at(-1);
     must(k.length<=512&&keys&&!keys.has(k)&&keys.size<30000);keys.add(k)
    }
   }
  }
  must(!stack.length);return JSON.parse(text)
 }
 async function readBox(box,k,purpose){
  const {created,seq,salt,iv,body}=box,h=shape(purpose,created,seq,salt,iv);
  if(['kinoko-13','kinoko-141'].includes(box.format)&&['backup','rescue'].includes(purpose))h.format=box.format;
  must(Number.isSafeInteger(seq)&&seq>0&&typeof created==='string'&&new Date(created).toISOString()===created);
  must(Object.keys(box).length===Object.keys(h).length+1&&Object.keys(h).every(a=>box[a]===h[a]));
  const s=bytes(salt,44),i=bytes(iv,16),b=bytes(body,13400000);must(s.length===32&&i.length===12&&b.length>=16);
  const raw=new Uint8Array(await crypto.subtle.decrypt(opts(h,i),await derive(k,s),b));
  try{
   if(raw.byteLength>10000000)throw Error('size');
   const d=parse(dec.decode(raw));
   if(h.format==='kinoko-141'){
    strict(d,['line','id','ancestors','generation','maps','doc']);
    return validate({...d,area:areaInfo('旧版',d.generation),catalog:Fixed142.revision})
   }
   if(h.format==='kinoko-13'){must(purpose==='backup');return initial(cfg.validate(d))}
   return validate(d)
  }finally{raw.fill(0)}
 }
 const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y);
 const uid=()=>crypto.randomUUID(),validID=x=>typeof x==='string'&&/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(x);
 const maps=()=>Object.entries(MAPS).map(([id,m])=>[id,m.sha]);
 const nowISO=()=>new Date().toISOString();
 const areaInfo=(origin,generation,areaId=space)=>({origin,generation,areaId,name:'',born:nowISO(),pin:null});
 const initial=doc=>({area:areaInfo('基本',1),catalog:Fixed142.revision,line:uid(),id:uid(),ancestors:[],generation:1,maps:maps(),doc});
 const MAX=Number.MAX_SAFE_INTEGER;
 const limit=t=>Math.max(t?.generation||0,head?.current?.seq||0);
 const editable=()=>active&&!closing&&limit(tip)<MAX&&!(limit(tip)===MAX-1&&(dirty||busy));
 function advance(t,doc){
  if(limit(t)>=MAX)throw Error('limit');
  return {...t,id:uid(),generation:t.generation+1,ancestors:[t.id,...t.ancestors].slice(0,512),doc}
 }
 function validate(t){
  strict(t,['line','id','ancestors','generation','maps','doc','catalog','area']);
  must(t.catalog===Fixed142.revision);
  const m=t.area;
  strict(m,['origin','generation','areaId','name','born','pin']);
  must(['基本','通常版','緊急版','旧版','旧JSON','保護世代','直前'].includes(m.origin)&&
    Number.isSafeInteger(m.generation)&&m.generation>0&&m.generation<=t.generation&&
    (m.areaId==='pair'||validID(m.areaId))&&str(m.name,32)&&stamp(m.born)&&m.born);
  if(m.pin!==null){
   strict(m.pin,['at','why']);must(stamp(m.pin.at)&&m.pin.at&&['目録操作前','追加復元前'].includes(m.pin.why))
  }
  must(t.line!==t.id&&validID(t.line)&&validID(t.id)&&Number.isSafeInteger(t.generation)&&t.generation>=1&&same(t.maps,maps()));
  must(Array.isArray(t.ancestors)&&t.ancestors.length<=Math.min(t.generation-1,512)&&!t.ancestors.includes(t.line)&&t.ancestors.every(validID)&&new Set([t.id,...t.ancestors]).size===1+t.ancestors.length);
  must(cfg.validate(t.doc)===t.doc);return t
 }
 async function checked(t,k,purpose,seq){
  const box=await seal(validate(t),k,purpose,seq);
  must(same(t,await readBox(box,k,purpose)));return box
 }
 let space='pair',tip,protect=false,failure='',draftID,warning='',rescueState='',lastArea='',near=false;
 const journal=new Notices();
 let pending=null,incident=null,selected=null,proof=null;
 const stages={pending:'中断の可能性',failed:'保存失敗',sent:'緊急版の出力開始・完了未確認',verified:'緊急版の読戻し一致',added:'別領域へ追加・照合未完了',matched:'別領域へ復元・照合一致（未統合）',loss:'損失の可能性を確認済み',recovered:'回収確認済み（未統合）'};
 function inspect(){
  const {rows,legacy}=journal.list();
  const open=rows.filter(x=>!journal.closed(x)&&x.id!==pending?.id);
  const here=open.filter(x=>x.area===space).length;
  warning=(open.length?'未回収 '+open.length+'件（選択領域 '+here+'件）。保存・復元で個別確認。':'')+
   (legacy?' 旧版の中断通知 '+legacy+'件（詳細不明・未解決）。旧版の控えを確認。':'')+
   (journal.fault?' 警告の読書き不能または破損。次回表示は保証できません。別媒体へ退避してください。':'')
 }
 function noticeList(){
  const {rows}=journal.list();inspect();
  return '<section class="attention"><b>未回収の編集と確認履歴</b><p>'+warning+'</p>'+
   rows.reverse().map(x=>'<div class="vbox"><b>'+label(x.area)+' ／ '+clock(x.at)+'</b><br>事象 '+x.id+'<br>'+stages[x.state]+
    (x.dest?'<br>復元先 '+label(x.dest):'')+
    (journal.closed(x)?'':x.area!==space?'<p>この事象の元領域を開いてください。</p>':dirty?'':btn('review/'+x.id,'この1件を確認'))+'</div>').join('')+'</section>'
 }
 function reviewOne(id){
  const x=journal.list().rows.find(x=>x.id===id&&x.area===space&&!journal.closed(x));must(x&&clean());selected=x;
  panel('未回収の1件を確認','<p>'+title()+' ／ '+clock(x.at)+'<br>'+x.id+'<br>'+stages[x.state]+'</p>'+
   '<p>緊急版をお持ちなら閉じて「内容を検査して復元」へ。対象ファイルの照合と別領域への復元後に、回収内容を確認できます。</p>'+
   '<p class="warning">緊急版がない場合、失われた内容は特定できません。現在の確定内容と控えを比較してください。'+cfg.summary(tip.doc)+'</p>'+
   '<label><input id="acceptLoss" type="checkbox"> 未回収の差分が失われた可能性を理解し、この1件の通知だけを解決します</label>'+btn('loss','損失の可能性を承認して解決'))
 }
 function conclude(x,evidence){
  if(!journal.resolve(x,evidence)){inspect();throw Error('notice')}
  inspect();proof=selected=null;
  panel('1件を解決しました','通知のみ更新しました。別領域の編集は統合されません。')
 }
 async function acknowledge(a){
  must(active&&clean()&&!closing);
  if(a==='loss'){
   must(selected?.area===space&&id('acceptLoss')?.checked);
   if(!confirm('回収できていない可能性があります。事象 '+selected.id+' のみ解決しますか？')){say('取り消しました');return}
   conclude(selected,null)
  }else{
   const e=proof;must(e&&e.dest===space&&id('acceptCopy')?.checked);
   const snapshot=await read();
   must(!closing&&clean()&&same(snapshot,head)&&same(await readBox(snapshot.current,key,'local'),tip)&&
     !closing&&e===proof&&e.token===token()&&tip.id===e.id&&dialog.open);
   conclude(e.event,e)
  }
 }
 const label=s=>s==='pair'?'基本領域':'コピー '+s;
 const escapeName=n=>n.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
 const title=()=>label(space)+(tip?.area.name?'　'+escapeName(tip.area.name):'');
 const lastKey='kinoko143-last';
 let memoryNotice='';
 function remember(){
  try{
   const prev=localStorage.getItem(lastKey);
   lastArea=prev==='pair'||validID(prev)?label(prev):'記録なし';
   localStorage.setItem(lastKey,space)
  }catch{lastArea='確認不能'}
 }
 async function rename(){
  if(limit(tip)>=MAX)throw Error('limit');const name=id('areaName').value.trim(),guard=token();
  must(str(name,32)&&name!==tip.area.name&&clean());
  const t={...advance(tip,tip.doc),area:{...tip.area,name}};
  const current=await checked(t,key,'local',head.current.seq+1);
  must(guard===token()&&clean());
  await commit({current,previous:head.current});tip=t;serial++;capacity(sizeOf(head)*3);receipt=null;dismiss();status()
 }
 const token=()=>[space,tip?.id,serial].join('/');
 const clean=()=>active&&!dirty&&!saving&&!closing;
 const reason=e=>/^links:\d+$/.test(e?.message)?'練習用掲載先の不整合 '+e.message.split(':')[1]+'件（候補外・重複・孤立・矛盾等）':e.message==='limit'?'世代上限。編集できません。原本を保管してください': /^practice:\d+$/.test(e?.message)?'練習欄の未収録写真ID '+e.message.split(':')[1]+'件。固定938枚と不一致':
  e.message==='size'?'復号本文が上限を超えています':
  e.message==='date:place'?'場所の登録日時が無効です':e.message==='date:change'?'場所の変更日時が無効です':e.message==='date:history'?'編集履歴の日時が無効です':e?.message==='history'?'履歴不整合。世代と共有履歴を確認できないため停止しました':e?.name==='QuotaExceededError'?'容量不足':/Security|NotAllowed|Permission/.test(e?.name)?'権限不足':e?.message==='conflict'?'別の保存を検出':'検査・暗号化または書込失敗';
 function connect(){return new Promise((ok,no)=>{
  let r=indexedDB.open('kinoko143-'+cfg.scope,1);
  r.onupgradeneeded=()=>{for(let s of ['vault','protected'])r.result.createObjectStore(s)};
  r.onerror=r.onblocked=()=>no(Error('storage'));r.onsuccess=()=>{db=r.result;db.onversionchange=()=>{db.close();lock(true)};ok()}
 })}
 function query(store,method,arg){return new Promise((ok,no)=>{
  const t=db.transaction(store),r=t.objectStore(store)[method](arg);
  t.oncomplete=()=>ok(r.result);t.onabort=()=>no(t.error||Error('read'))
 })}
 const read=(s=space)=>query('vault','get',s);
 async function anchors(){
  const keys=await query('protected','getAllKeys',IDBKeyRange.bound(space+'/',space+'/~'));
  must(keys.every(k=>typeof k==='string'&&k.startsWith(space+'/')&&/^\d{16}-/.test(k.split('/')[1])&&validID(k.slice(space.length+18))));
  return keys
 }
 // The copy, its source guard and protected checkpoint share one strict transaction.
 function commit(pair,{dest=space,pin=false,rekey=[],guard=serial}={}){return new Promise((ok,no)=>{
  const src=space,expected=head,candidate=preview,t=db.transaction(['vault','protected'],'readwrite',{durability:'strict'});
  const s=t.objectStore('vault'),a=t.objectStore('protected'),r=s.get(src);
  let conflict=false;
  r.onsuccess=()=>{
   try{
    must(!closing&&same(r.result,expected)&&space===src&&head===expected);
    if(dest!==src)must(!closing&&guard===serial&&preview);
    if(pin)a.add(pin,src+'/'+String(expected.current.seq).padStart(16,'0')+'-'+uid());
    for(const [name,box,original] of rekey){
     const old=a.get(name);old.onsuccess=()=>{if(!same(old.result,original))t.abort()};
     a.put(box,name)
    }
    if(rekey.length){
     const keys=a.getAllKeys(IDBKeyRange.bound(src+'/',src+'/~'));
     keys.onsuccess=()=>{if(!same(keys.result,rekey.map(x=>x[0])))t.abort()}
    }
    if(dest===src)s.put(pair,src);else{
     must(candidate===preview&&candidate&&Date.now()<candidate.until);
     if(candidate.anchor){
      const [k,want]=candidate.anchor,q=a.get(k);
      q.onsuccess=()=>{if(!same(q.result,want))t.abort()}
     }
     s.add(pair,dest)
    }
    const verify=s.get(dest);
    verify.onsuccess=()=>{if(closing||!same(verify.result,pair)||dest!==src&&candidate!==preview)t.abort()}
   }catch(e){conflict=e.message==='invalid';try{t.abort()}catch{}no(conflict?Error('conflict'):e)}
  };
  t.onabort=()=>no(conflict?Error('conflict'):t.error||Error('write'));
  t.oncomplete=()=>{if(dest===src)head=pair;ok()}
 })}
 function claim(){return new Promise((ok,no)=>{navigator.locks.request('kinoko143-'+cfg.scope,{ifAvailable:true},async l=>{
  if(!l||closing){no(Error('tab'));return}await new Promise(end=>{release=end;ok()})
 }).catch(no)})}
 function relinquish(){release?.();release=null}
 const clock=t=>new Date(t).toLocaleString('ja-JP',{hour12:false});
 const btn=(n,t,c='')=>'<button class="small '+c+'" type="button" data-vault="'+n+'">'+t+'</button>';
 const pass=(name,label)=>'<label>'+label+'<input id="'+name+'" type="password" maxlength="256" autocomplete="off" spellcheck="false"></label>';
 function status(){
  bar.hidden=!active;if(!active||closing)return;
  const bound=limit(tip),stop=bound>=MAX;
  for(const el of document.querySelectorAll('header,#app')){
   if(stop||bound===MAX-1&&dirty){el.inert=true;el.dataset.limit='1'}
   else if(el.dataset.limit){el.inert=false;delete el.dataset.limit}
  }
  bar.className=dirty&&!saving?'unsaved':'';
  bar.innerHTML=(stop?'<b class="alert">世代上限・読取専用。暗号化バックアップを保存してください。</b>':bound===MAX-1?'<b class="alert">残り1世代。次の保存後は編集停止</b>':'')+'<strong role="status">'+(saving?'未保存・暗号化して保存中…':dirty?'未保存 ｜ 保存失敗・'+failure+'。再試行か別媒体へ退避してください':'保存済み ・ 第'+tip.generation+'世代　'+clock(head.current.created))+'　'+title()+'</strong>'+
  (dirty&&!saving?btn('retry','再試行')+btn('manage','緊急暗号化バックアップ','primary'):btn('manage','保存・復元'))+btn('lock','ロック')+((dirty||warning||space!=='pair'||memoryNotice)?'<small>'+(space!=='pair'?'復元コピーを開いています。基本領域と別管理です。':'')+memoryNotice+(dirty?rescueState+'。'+(near?'まもなくロック。退避していない編集は失われます。':''):'')+warning+'</small>':'')
 }
 function say(s){if(id('vaultMsg')){id('vaultMsg').textContent=s;if(s&&!s.startsWith('処理中'))dialog.scrollTop=0}}
 function panel(title,copy){
  dialog.innerHTML='<div class="line"><h2>'+title+'</h2>'+btn('exit','閉じる','quiet')+'</div><p role="alert" id="vaultMsg"></p>'+copy;
  if(!dialog.open)dialog.showModal();if(!active)id('vp')?.focus({preventScroll:true});dialog.scrollTop=0
 }
 let preview=null,expiry;
 function clearPreview(){clearTimeout(expiry);if(preview&&!active)relinquish();preview=null}
 function dismiss(){proof=selected=null;clearPreview();dialog.close();dialog.replaceChildren()}
 async function gate(){
  if(active){manage();return}
  await ready;
  if(!db||!crypto.subtle||!navigator.locks){panel('保存機能が利用できません','Chrome / Edge の通常ウィンドウで保存設定をご確認ください。編集は停止しています。');return}
  try{
   const list=(await query('vault','getAllKeys')).filter(x=>x==='pair'||validID(x));
   if(!list.includes(space))space='pair';
   const saved=await read(),keys=await anchors();
   inspect();
   panel(saved?'ロックを解除':'初回設定',
    (warning?'<p class="warning">'+warning+'</p>':'')+
    '<p>'+cfg.label+' ｜ 合成データ専用</p>'+
    (list.length>1?'<label>開く領域<select id="space">'+list.map(s=>'<option value="'+s+'" '+(space===s?'selected':'')+'>'+label(s)+'</option>').join('')+'</select></label>':'')+
    (saved?'<p>選択した領域のパスワードを入力してください。</p>':'<p>12文字以上の長いパスワードを設定し、安全に保管してください。移行時も先に新規設定します。</p>')+
    pass('vp','パスワード')+(saved?'':pass('vp2','もう一度入力'))+btn(saved?'unlock':'init',saved?'ロックを解除':'設定して始める','primary full')+
    recoveryButtons(saved,keys)+'<p class="muted">未操作15分、非表示5分でロック。未保存分は失われます。実際の場所・写真・GPSは使わないでください。</p>');
   if(id('space'))id('space').onchange=async e=>{if(!busy){busy=true;space=e.target.value;try{await gate()}finally{busy=false}}}
  }catch{panel('読み込み失敗','データは変更していません。保存領域を確認してください。')}
 }
 function recoveryButtons(h,keys){
  return (h?.previous?btn('recover','1つ前の保存状態に戻す'):'')+
   (keys.length?'<label>重要操作前の保護世代<select id="savedPoint">'+keys.map((k,i)=>[k,i]).sort((a,b)=>b[1]-a[1]).map(([k,i])=>'<option value="'+k+'">保存番号 '+Number(k.split('/')[1].slice(0,16))+' ・ 保護 '+k.slice(-8)+'</option>').join('')+'</select></label>'+btn('anchor','保護世代と比較')+(active?btn('exportPin','選択した保護世代をダウンロード'):''):'')
 }
 function activate(t,k){
  if(closing)return;
  receipt=null;remember();inspect();key=k;tip=t;active=true;last=Date.now();hidden=document.hidden?last:0;
  serial++;memoryNotice="容量確認中";capacity(sizeOf(head)*3);document.querySelector('.safetyNotice')?.remove();dismiss();cfg.apply(structuredClone(t.doc));status()
 }
 async function enter(a){
  const p=id('vp').value;id('vp').value='';if(a==='init'){const same=id('vp2').value===p;id('vp2').value='';must(same)}
  const k=await password(p);await claim();
  try{
   head=await read();let t;
   if(a==='init'){must(head===undefined);t=initial(cfg.validate(cfg.initial()));const current=await checked(t,k,'local',1);await commit({current,previous:null})}
   else if(a==='recover'||a==='anchor'){await compare(k,a);return}
   else {t=await readBox(head.current,k,'local');must(t.area.areaId===space&&t.area.pin===null)}
   activate(t,k)
  }catch(e){active=false;key=null;relinquish();throw e}
 }
 async function protection(t,k,why){
  const old=await readBox(head.current,k,'local');
  must(same(t,old)&&old.area.areaId===space);
  return checked({...old,area:{...old.area,pin:{why,at:nowISO()}}},k,'local',head.current.seq)
 }
 async function flush(){
  if(saving||!active||!dirty)return;
  saving=true;status();
  try{while(dirty){
   const attempt=pending;pending=null;incident=attempt||incident;
   const n=serial,pin=protect,t=validate(advance(tip,structuredClone(latest)));
   if(pin){
    // A catalog change cannot replace any private field.
    if(n===draftID)must(same({...t.doc,revision:tip.doc.revision},tip.doc))
   }
   const current=await checked(t,key,'local',head.current.seq+1);
   capacity(sizeOf(current)*(pin?4:3));
   const checkpoint=pin?await protection(tip,key,'目録操作前'):false;
   must(!closing&&active);await commit({current,previous:head.current},{pin:checkpoint});tip=t;protect=false;capacity(sizeOf(head)*3);
   journal.end(attempt,true);incident=null;inspect();if(serial===n){dirty=false;latest=null;rescueState=''}
  }}catch(e){journal.end(incident,false);if(pending){incident=pending;pending=null;journal.end(incident,false)}inspect();failure=reason(e);dirty=true}finally{saving=false;status();if(closing)finishLock()}
 }
 function save(data,operation){
  if(!editable())throw Error('limit');
  latest=structuredClone(data);serial++;dirty=true;
  if(operation){protect=true;draftID=serial}
  pending=pending||journal.begin(space,uid());inspect();rescueState='緊急退避未実施';
  flush();status()
 }
 function finishLock(force=false){
  if(!force&&(saving||busy))return;
  active=false;key=tip=latest=head=null;relinquish();dirty=false;
  document.body.replaceChildren();location.reload()
 }
 function lock(force=false){
  if(!active||closing)return;
  if(!force&&dirty&&!confirm('未保存分は失われます。退避せずロックしますか？'))return;
  closing=true;clearPreview();document.body.style.visibility='hidden';document.querySelectorAll('dialog').forEach(d=>d.close());
  setTimeout(()=>finishLock(true),2000);finishLock()
 }
 const sizeOf=x=>x?enc.encode(JSON.stringify(x)).length:0;
 const fmt=n=>n.toLocaleString('ja-JP')+' B';
 let estimateId=0;
 async function capacity(need){
  const g=token(),order=++estimateId;
  let hint='容量推定不能。別媒体の控えを確認してください。',summary='ブラウザーの容量は確認不能です',timeout;
  try{
   const {quota,usage}=await Promise.race([navigator.storage.estimate(),new Promise((_,reject)=>{timeout=setTimeout(reject,4000)})]);
   if(!Number.isFinite(quota)||!Number.isFinite(usage)||quota<0||usage<0)throw Error();
   const free=quota-usage;
   hint=free<need?'空き容量僅少・書込困難の恐れ。退避推奨。':free<Math.max(10*need,10485760)?'空き容量少・退避推奨。':'推定容量に余裕あり。';
   summary='ブラウザー推定　使用 '+fmt(usage)+' ／ 割当 '+fmt(quota)
  }catch{}finally{clearTimeout(timeout)}
  if(!closing&&active&&g===token()&&order===estimateId){
   memoryNotice=hint+'（推定・保証なし） ';status();
   if(id('quotaNote'))id('quotaNote').textContent=memoryNotice
  }
  return summary
 }
 // Stream values rather than holding all encrypted generations in memory.
 function measure(){
  return new Promise((ok,no)=>{
   const t=db.transaction(['vault','protected']),all=new Map();
   for(const name of ['vault','protected']){
    const r=t.objectStore(name).openCursor();
    r.onsuccess=()=>{
     const c=r.result;if(!c)return;
     const k=String(c.key).split('/')[0];
     const v=all.get(k)||{current:0,previous:0,pins:0,count:0};
     if(name==='vault'){v.current=sizeOf(c.value?.current);v.previous=sizeOf(c.value?.previous)}
     else{v.pins+=sizeOf(c.value);v.count++}
     all.set(k,v);c.continue()
    }
   }
   t.oncomplete=()=>ok(all);t.onabort=()=>no(Error('read'))
  })
 }
 async function inventory(){
  const start=token(),all=await measure(),estimate=await capacity(sizeOf(head)*3);
  let total=0,copies=0,rows='',base=null;
  if(space!=='pair')try{base=await readBox((await read('pair')).current,key,'local');must(base.area.areaId==='pair')}catch{base=null}
  for(const [k,v] of all){
   const bytes=v.current+v.previous+v.pins;total+=bytes;if(k!=='pair')copies+=bytes;
   const name=k===space?title()+'（編集中）':k==='pair'||validID(k)?label(k):'不明';
   rows+='<div class="vbox"><b>'+name+'　'+fmt(bytes)+'</b><p>現行 '+fmt(v.current)+' ／ 直前 '+fmt(v.previous)+'<br>保護 '+v.count+'件　'+fmt(v.pins)+'</p></div>'
  }
  must(!closing&&token()===start);
  panel('領域と容量','<div class="identity">全領域 '+fmt(total)+' ／ コピー '+(all.size-1)+'件 '+fmt(copies)+'</div><p>'+estimate+'。割当は目安で、書込成功を保証しません。</p>'+
   (space==='pair'?'':'<p class="warning">基本領域から見た編集中のコピー　'+(base?compareHistory(base,tip):'比較不能（別の鍵または読込不可）')+'</p>')+
   rows+'<small>暗号文の概算。管理領域や一時領域を除きます。別領域の名前は各領域の認証後に確認してください。</small>')
 }
 let pageAt=0;
 async function points(action){
  const g=token(),keys=(await anchors()).reverse();
  pageAt=action==='points'?0:Math.max(0,pageAt+(action==='older'?5:-5));
  let rows='';
  for(const n of keys.slice(pageAt,pageAt+5)){
   must(!closing&&token()===g);
   const box=await query('protected','get',n);
   let detail='検証できません。元の暗号文を保持しています。';
   try{
    const t=await readBox(box,key,'local'),m=t.area;
    must(m.areaId===space&&m.pin);
    const rel=relation(tip,t);
    detail=clock(m.pin.at)+' ／ '+m.pin.why+'<br>第'+t.generation+'世代 ・ '+rel+' ／ 認証・内容確認済み'
   }catch{}
   rows+='<div class="vbox"><b>保護 '+n.slice(-8)+' ・ '+fmt(sizeOf(box))+'</b><p>'+detail+'</p></div>'
  }
  must(!closing&&g===token());
  panel('保護世代一覧','<p>'+title()+' ／ '+keys.length+'件。復元・退避は「保存・復元」で同じ保護番号を選択してください。</p>'+rows+
   (pageAt?btn('newer','前の5件'):'')+(pageAt+5<keys.length?btn('older','次の5件'):'')+'<p>保護世代は自動削除しません。別媒体にも保存してください。</p>')
 }

 const directWrite=false; // Only the isolated mock test build enables the picker.
 let receipt=null;
 const sha=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
 function kind(t,tag){
  return t.area.pin?'保護世代バックアップ':tag==='rescue'?'緊急バックアップ':'通常バックアップ'
 }
 function describe(t,tag,now=tip){
  return kind(t,tag)+' ／ 対象 第'+t.generation+'世代 ／ 現在 '+(now?'第'+now.generation+'世代':'確認不能')+(t.area.pin?'（保護時点の控え）':'')
 }
 async function verifyExport(){
  const file=id('checkFile').files[0],r=receipt;
  if(!r||!file||file.size!==r.size)throw Error('verify');
  const raw=new Uint8Array(await file.arrayBuffer());
  if(await sha(raw)!==r.hash)throw Error('verify');
  const box=parse(dec.decode(raw)),data=await readBox(box,key,r.tag);
  must(!closing&&r===receipt&&data.area.areaId===space&&data.id===r.id);
  const current=r.token===token();
  if(r.tag==='rescue'&&current&&dirty&&same(data.doc,latest)){journal.stage(incident,'verified',r.hash);inspect();rescueState='緊急版の読戻し一致・通常保存未完了'}
  say(describe(data,r.tag)+' ／ 再選択したファイルの全バイト、認証と内容が一致。第'+data.generation+'世代 ／ '+(current?'':'出力後に編集あり。')+'別媒体での保管・別環境の復元は別途確認してください。')
 }
 function backupButtons(){
  return '<div class="vbox"><b>'+(dirty?'緊急暗号化バックアップ':'暗号化バックアップ')+'</b><p>'+(dirty?'最新の未保存分を含みます。通常保存は未完了です。ロック前に別媒体へ退避してください。':'今のパスワードで復元できます。毎回新しい名前で保存します。')+'</p>'+
   (directWrite&&window.showSaveFilePicker?btn('picker','保存先を指定してバックアップ','primary')+'<small>新しいファイルを選びます。書き込み後に読み返して照合します。</small>':'')+
   btn('download','バックアップをダウンロード')+'<small>保存先はブラウザー設定に従います。ダウンロード後の完了は確認できません。同期・共有の対象外に新規保存し、既存名を選ばないでください。指定保存は実機確認まで停止中です。</small><p id="proof"></p><label>直近の出力を再選択<input type="file" id="checkFile" accept=".kinoko"></label>'+btn('verify','読戻しを確認')+'</div>'
 }
 async function manage(){
  if(!active||busy||closing||typeof job!=='undefined'&&job)return;
  if(saving){panel('保存中','保存が完了したら開き直してください。');return}
  let listFailed=false;const g=token(),keys=dirty?[]:await anchors().catch(()=>{listFailed=true;return []});
  if(closing||g!==token()||busy)return;
  capacity(sizeOf(head)*3);const notices=noticeList();
  panel(dirty?'未保存の編集を救出':'保存・復元','<small id="quotaNote">'+memoryNotice+'</small><div class="identity"><b>'+title()+' ・ 第'+tip.generation+'世代</b><br>前回の領域　'+lastArea+'（最新とは限りません）<br>'+tip.area.origin+' ・ 開始時 第'+tip.area.generation+'世代 ／ 系列 '+tip.line.slice(0,8)+'<br>作成 '+clock(tip.area.born)+' ／ 確定 '+clock(head.current.created)+'</div>'+
   (dirty?'<p class="warning">通常保存は未完了です。自動ロックで編集が失われます。今すぐ退避してください。</p>':btn('inventory','領域・容量を確認')+btn('points',listFailed?'保護一覧の取得失敗・再試行':'保護世代一覧（'+keys.length+'件）'))+backupButtons()+(warning||journal.list().rows.length?notices:'')+(dirty?'':recoveryButtons(head,keys)+
   '<div class="vbox"><b>ファイルから別の領域に復元</b><input id="vfile" type="file" accept=".kinoko,.json">'+pass('backPass','作成時のパスワード')+btn('restore','内容を検査して復元')+btn('importOld','旧版の合成JSONを移行')+'</div>'+
   '<label>この領域の名前（32文字以内）<input autocomplete="off" spellcheck="false" id="areaName" maxlength="32" value="'+escapeName(tip.area.name)+'"></label>'+btn('rename','領域名を保存')+
   '<p>切替時はロック後に「開く領域」で番号を選び、再認証してください。地図本体と公開画像はバックアップに含みません。</p><details><summary>この領域のパスワードを変更</summary>'+pass('currentPass','現在のパスワード')+pass('nextPass','新しいパスワード（12文字以上）')+pass('again','新しいパスワードを再入力')+btn('rotate','変更を確定')+'</details><p>別領域や外部ファイルには元のパスワードが必要です。</p>'));
  if(receipt)id('proof').textContent=receipt.info;
  id('checkFile').onchange=()=>say(receipt?'選択したファイルは未照合です。照合対象 '+receipt.info:'この領域で出力してから再選択してください。');
  dialog.querySelector('input[type=password]')?.blur();
  const details=dialog.querySelector('details');if(details)details.ontoggle=()=>{if(!details.open)details.querySelectorAll('input').forEach(i=>i.value='')}
 }
 async function exportBox(picker,protectedRecord){
  must(!picker||directWrite);
  const rescue=dirty,tag=rescue?'rescue':'backup',stamp=token();
  const data=protectedRecord||(rescue?advance(tip,structuredClone(latest)):tip);
  const name='kinoko-'+(protectedRecord?'protected':tag)+'-'+Date.now()+'-'+space.slice(0,8)+'-g'+data.generation+'-'+uid()+'.kinoko';
  const handle=picker?await window.showSaveFilePicker({suggestedName:name}):null;
  if(handle&&(await handle.getFile()).size!==0)throw Error('occupied');
  const box=await checked(data,key,tag,head.current.seq+(rescue?1:0));
  const text=JSON.stringify(box),raw=enc.encode(text),hash=await sha(raw);
  const valid=()=>must(!closing&&active&&stamp===token()&&rescue===dirty);
  valid();
  if(picker)await writeFresh(handle,text,valid);
  else{
   const url=URL.createObjectURL(new Blob([text],{type:'application/octet-stream'})),link=document.createElement('a');
   link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),30000)
  }
  valid();
  const info=describe(data,tag)+' ／ '+clock(box.created)+' ／ '+label(space)+' ／ 第'+data.generation+'世代 ／ '+raw.length+' B ／ SHA-256 '+hash;
  if(rescue){journal.stage(incident,"sent",hash);inspect()}
  receipt={info,hash,size:raw.length,id:data.id,token:stamp,tag};
  id('proof').textContent=info;
  if(rescue)rescueState=picker?'緊急退避済み・通常保存未完了':'緊急退避の保存完了未確認';say(describe(data,tag)+(rescue?'（通常保存は未完了）':'')+(picker?'を保存し、読戻し一致を確認しました。':'のダウンロードを開始しました。保存完了は未確認です。'))
 }
 async function writeFresh(handle,text,valid){
  const empty=async()=>{
   const file=await handle.getFile();
   if(file.size!==0)throw Error('occupied');
   valid()
  };
  await empty();
  const writer=await handle.createWritable({mode:'exclusive',keepExistingData:true});
  try{
   await empty();
   await writer.write(text);
   await empty();
   await writer.close()
  }catch(e){try{await writer.abort()}catch{}throw e}
  const file=await handle.getFile();
  valid();if(file.size!==text.length||await file.text()!==text)throw Error('verify')
 }
 async function rotate(){
  const old=await password(id('currentPass').value),next=id('nextPass').value;must(next===id('again').value&&next!==id('currentPass').value);
  const k=await password(next),rekey=[];
  async function convert(b){const t=await readBox(b,old,'local');must(t.area.areaId===space);return checked(t,k,'local',b.seq)}
  capacity(3*(sizeOf(head)+rekey.length));const current=await convert(head.current),previous=head.previous?await convert(head.previous):null;
  for(const name of await anchors()){must(!closing);const original=await query('protected','get',name);rekey.push([name,await convert(original),original])}
  capacity(3*(sizeOf(head)+rekey.reduce((n,r)=>n+sizeOf(r[1]),0)));must(!closing&&clean());await commit({current,previous},{rekey});key=k;serial++;capacity(sizeOf(head)*3);receipt=null;if(id('proof'))id('proof').textContent='';say('この領域と保護世代のパスワードを変更しました。外部バックアップを作成してください。')
 }
 function relation(now,next){
  validate(next);if(now)validate(now);
  const result=compareHistory(now,next);
  if(result==='履歴不整合')throw Error('history');
  return result
 }
 function difference(x,y){
  if(!x)return '最新の編集と比較できません。復旧後は別媒体のバックアップも確認してください。';
  const groups={'目録':d=>d.revision,'写真グループ':d=>d.edits.groups,'場所・根拠':d=>d.edits.locations,
   'お気に入り':d=>[d.edits.favorites,d.geo.stars],'除外':d=>d.edits.excluded,'関連付け':d=>[d.shared,d.edits.links,d.edits.supplement],
   '地図・範囲・メモ':d=>d.geo,'元写真・補正日':d=>d.originals,'履歴':d=>[d.history,d.trail,d.edits.counter]};
  const absent=x.edits.groups.filter(g=>!y.edits.groups.some(z=>z.id===g.id)).length;
  const changed=Object.entries(groups).filter(([,get])=>!same(get(x),get(y))).map(([title])=>title);
  return '候補にない現行グループID '+absent+'件。内容が異なる項目　'+(changed.join('、')||'なし')
 }
 function propose(k,current,next,source,box){
  must(!closing&&!document.hidden&&!dirty);
  clearTimeout(expiry);
  if(current)must(current.area.areaId===space);
  const result=relation(current,next),frozen=JSON.stringify(next);
  preview={k,current,next,frozen,result,source,from:Date.now(),until:Date.now()+120000,serial};
  expiry=setTimeout(()=>{if(preview&&!busy)dismiss()},120000);
  const row=(name,t,b)=>'<div class="vbox"><b>'+name+'</b><p>'+(t?(b?clock(b.created)+' ｜ ':'')+'第'+t.generation+'世代 ・ 系列 '+t.line.slice(0,8)+'<br>'+cfg.summary(t.doc):'認証できません')+'</p></div>';
  panel('復元前の比較',row('現行 ・ '+label(space),current,head.current)+row(source+(box?.format==='kinoko-142'?' ／ '+label(next.area.areaId)+' '+escapeName(next.area.name)+(next.area.pin?'（保護世代）':''):''),next,box)+
   (source.includes('合成')?'<div class="identity">'+(next.doc.originals?'元写真側の旧編集のみ。掲載写真側のグループ・場所・お気に入りは空。':'掲載写真側の旧編集のみ。元写真側は未登録。')+' 地図・星・共有は初期状態、履歴は移行の1件のみ。現在の編集を引き継ぎません。</div>':'')+
   '<p class="warning"><b>'+result+'</b><br>'+difference(current?.doc,next.doc)+'</p>'+
   '<p>候補には後の編集が含まれない場合があります。元の領域はそのまま残し、現在の解除用パスワードで別コピーを作ります。自動統合はしません。</p>'+
   (next.generation===MAX?'<p class="warning">世代上限・読取専用。次の保存ができないため追加を停止します。元の暗号化ファイルを保管し、別の正常な控えも確認してください。</p>':btn('confirmCopy','別の領域に復元','primary'))+btn('exit','取り消す'))
 }
 async function compare(k,a){
  const name=a==='anchor'?id('savedPoint').value:null;
  if(a==='anchor')must((await anchors()).includes(name));
  const box=name?await query('protected','get',name):head.previous;
  const next=await readBox(box,k,'local');must(next.area.areaId===space&&Boolean(next.area.pin)===Boolean(name));let current=null;
  try{current=await readBox(head.current,k,'local')}catch{}
  propose(k,current,next,name?describe(next,'backup',current)+' ／ '+name.slice(-8):'直前の保存',box);if(name)preview.anchor=[name,box]
 }
 async function fromFile(a){
  const f=id('vfile').files[0];must(f&&f.size>0&&f.size<=14000000);
  const buffer=await f.arrayBuffer(),raw=parse(dec.decode(buffer)),digest=await sha(buffer);
  let next,source;
  if(a==='importOld'){
   next=initial(cfg.validate(cfg.migrate(raw)));source='旧版の合成JSON'
  }else{
   must(['backup','rescue'].includes(raw.purpose));
   next=await readBox(raw,await password(id('backPass').value),raw.purpose);
   must(!(next.area.pin&&raw.purpose==='rescue'));source=(raw.format==='kinoko-13'?'旧版の移行（系列なし）':raw.format==='kinoko-141'?'旧版1.4.1 ・ ':'')+describe(next,raw.purpose)
  }
  propose(key,tip,next,source,a==='restore'?raw:null);if(raw.purpose==='rescue'&&a==='restore')preview.hash=digest
 }
 async function restoreCopy(){
  const p=preview,dest=uid();
  const valid=()=>must(p&&p===preview&&!closing&&!document.hidden&&p.serial===serial&&!dirty&&Date.now()>=p.from&&Date.now()<p.until);
  valid();if(p.next.generation>=MAX)throw Error('limit');
  if(p.current)must(same(p.current,await readBox(head.current,p.k,'local')));
  must(JSON.stringify(p.next)===p.frozen&&relation(p.current,p.next)===p.result);
  const origin=p.next.area.pin?'保護世代':p.source.includes('合成')?'旧JSON':p.source.includes('緊急')?'緊急版':p.source.startsWith('旧版')?'旧版':p.source.startsWith('保護')?'保護世代':p.source.startsWith('直前')?'直前':'通常版';
  const next={...p.next,area:areaInfo(origin,p.next.generation,dest)};
  const current=await checked(next,p.k,'local',1);
  valid();
  capacity(sizeOf(current)*4);const checkpoint=p.current?await protection(p.current,p.k,'追加復元前'):false;
  valid();await commit({current,previous:null},{pin:checkpoint,dest,guard:p.serial});
  const event=p.hash&&space===p.next.area.areaId&&journal.find(p.hash,p.next.area.areaId);
  if(event)journal.stage(event,'added',p.hash,dest);
  let copy;
  try{copy=await read(dest);
  must(same(copy.current,current)&&same(next,await readBox(copy.current,p.k,'local')));
  valid()}catch{clearPreview();throw Error('added')}
  const old=label(space);space=dest;head=copy;activate(next,p.k);
  if(event&&journal.stage(event,'matched',p.hash,dest))proof={event,dest,token:token(),hash:p.hash,id:next.id};
  inspect();
  panel(p.source.startsWith('旧版')?'移行完了':'復元完了','<p>'+p.source+' ／ 復元後 第'+next.generation+'世代</p><p>読戻し一致。復元先は <b>'+label(space)+'</b> です。</p><p>'+old+' は保持しています。ロック後に「開く領域」で戻れます。</p><p>'+cfg.summary(tip.doc)+'</p>'+(proof?'<div class="identity">事象 '+event.id+' ／ 元 '+label(event.area)+'<br>対象緊急版と復元本文の照合一致。元領域には統合されません。<label><input type="checkbox" id="acceptCopy"> 比較した内容と復元先を確認しました</label>'+btn('recovered','この1件の回収を確認')+'</div>':'')+(p.current?'':'<p class="warning">最新分が読めないため後の編集が欠けている可能性があります。</p>'))
 }
 async function action(a){
  if(busy||closing||a==='picker'&&!directWrite)return;
  if(a==='exit'){dismiss();return}
  if(a==='lock'){lock();return}
  if(a==='retry'){flush();return}
  if(a==='manage'){manage();return}
  if(saving||dirty&&!['download','picker','verify'].includes(a)){say('未保存です。緊急退避か再試行を行ってください。');return}
  busy=true;dialog.querySelectorAll('button,select').forEach(b=>b.disabled=true);say('処理中… 暗号化と内容を確認しています');
  try{
   if(!active&&!preview){await enter(a);return}
   if(a.startsWith('review/'))reviewOne(a.slice(7));
   else if(a==='loss'||a==='recovered')await acknowledge(a);
   else if(a==='confirmCopy')await restoreCopy();
   else if(a==='recover'||a==='anchor')await compare(key,a);
   else if(a==='rename')await rename();
   else if(a==='exportPin'){
    const n=id('savedPoint').value;must((await anchors()).includes(n));
    const r=await readBox(await query('protected','get',n),key,'local');
    must(r.area.areaId===space&&r.area.pin);relation(tip,r);await exportBox(false,r)
   }
   else if(a==='inventory')await inventory();
   else if(a==='points'||a==='older'||a==='newer')await points(a);
   else if(a==='verify')await verifyExport();
   else if(a==='rotate')await rotate();
   else if(a==='download'||a==='picker')await exportBox(a==='picker');
   else if(a==='restore'||a==='importOld')await fromFile(a)
  }catch(e){
   if(dirty&&['picker','download'].includes(a))rescueState=e.name==='AbortError'?'緊急退避を取消':'緊急退避失敗・保存未確認';
   say(e.message==='added'?'コピー追加済みの可能性があります。照合未完了。再試行前にロックして領域一覧を確認してください。':
    e.message==='notice'?'通知の更新を確認できません。控えを保全してください。':
    e.message==='tab'?'別のタブで編集中です。先にそちらをロックしてください。':
    e.message==='occupied'?'既存ファイルへの上書きを拒否しました。別の新しい名前で保存してください。':
    e.message==='verify'?'読戻し不一致。直近に出力したファイルを再選択してください。':
    e.name==='AbortError'?'中止しました。保存完了は確認されていません。':
    '処理できませんでした。'+reason(e)+'。パスワード・ファイル・保存先をご確認ください。元の領域を保持しています。')
  }finally{
   busy=false;dialog.querySelectorAll('input[type=password]').forEach(i=>i.value='');
   dialog.querySelectorAll('button,select').forEach(b=>b.disabled=false);status();if(closing)finishLock()
  }
 }
 function checkTime(){if(preview&&Date.now()>=preview.until&&!busy)dismiss();let now=Date.now();if(active&&dirty&&!near&&now-last>=840000){near=true;status()}if(active&&(now<last||now-last>=900000||hidden&&now-hidden>=300000))lock(true)}
 function legacy(state){
  must(clean()&&!busy&&!dialog.open);
  const migrated=cfg.migrate({format:'kinoko-demo-edits-1',state});
  propose(key,tip,initial(cfg.validate(migrated)),'旧版の合成編集',null)
 }
 function install(options){
  for(const type of ['click','change','submit','input','keydown','pointerdown','drop'])addEventListener(type,e=>{
   if(active&&!editable()&&!bar.contains(e.target)&&!dialog.contains(e.target)){e.stopImmediatePropagation();e.preventDefault()}
  },true);
  inspect();if(warning){
   const note=document.createElement('div');note.className='safetyNotice';note.setAttribute('role','alert');
   note.textContent=warning;
   const hide=document.createElement('button');hide.textContent='閉じる';hide.onclick=()=>note.remove();note.append(hide);document.body.append(note)
  }
  cfg=options;ready=connect().catch(()=>{db=null});
  dialog=document.createElement('dialog');dialog.id='vpanel';bar=document.createElement('div');bar.id='vbar';bar.hidden=true;
  document.body.append(dialog);id('status').before(bar);
  for(let el of [dialog,bar])el.addEventListener('click',e=>{let b=e.target.closest('[data-vault]');if(b)action(b.dataset.vault)});
  dialog.oncancel=e=>{if(e.target!==dialog)return;e.preventDefault();if(!busy)dismiss()};
  dialog.addEventListener('keydown',e=>{if(e.key==='Enter'&&id('vp')&&e.target.type==='password'){e.preventDefault();dialog.querySelector('.primary').click()}});
  for(let n of ['pointerdown','keydown','wheel','input'])addEventListener(n,e=>{checkTime();if(e.isTrusted&&!closing){last=Date.now();if(near){near=false;status()}}},true);
  addEventListener('storage',()=>{inspect();status()});setInterval(checkTime,5000);document.addEventListener('visibilitychange',()=>{if(document.hidden&&preview){dismiss()}checkTime();if(active&&!closing&&!document.hidden)capacity(sizeOf(head)*3);hidden=document.hidden?Date.now():0});
  addEventListener('beforeunload',e=>{if((dirty||saving||busy)&&!closing){e.preventDefault();e.returnValue=true}});
  addEventListener('pagehide',()=>{closing=true;key=null;relinquish();document.body.style.visibility='hidden'});
  addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
 }
 return{legacy,get editable(){return editable()},get serial(){return serial},get clean(){return clean()},get generation(){return tip?.generation},get token(){return token()},install,gate,manage,save,lock,read,seal,readBox,password,get active(){return active&&!closing}}
})();
