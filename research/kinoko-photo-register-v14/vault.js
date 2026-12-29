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
 let cfg,db,key,head,release,active=false,dirty=false,saving=false,busy=false,closing=false,serial=0,last=0,hidden=0,dialog,bar,latest,ready,backupTime='';
 const shape=(purpose,ts,seq,salt,iv)=>({format:'kinoko-13',v:1,scope:cfg.scope,purpose,created:ts,seq,kdf:'pbkdf2-sha256-600000',cipher:'aes-256-gcm',salt,iv});
 async function seal(data,k,purpose,seq){
  const salt=rand(32),iv=rand(12),h=shape(purpose,new Date().toISOString(),seq,pack(salt),pack(iv));
  const raw=enc.encode(JSON.stringify(data));must(raw.length<=10000000);
  try{return {...h,body:pack(new Uint8Array(await crypto.subtle.encrypt(opts(h,iv),await derive(k,salt),raw)))}}finally{raw.fill(0)}
 }
 async function readBox(box,k,purpose){
  const {created,seq,salt,iv,body}=box,h=shape(purpose,created,seq,salt,iv);
  must(Number.isSafeInteger(seq)&&seq>0&&typeof created==='string'&&new Date(created).toISOString()===created);
  must(Object.keys(box).length===Object.keys(h).length+1&&Object.keys(h).every(a=>box[a]===h[a]));
  const s=bytes(salt,44),i=bytes(iv,16),b=bytes(body,13400000);must(s.length===32&&i.length===12&&b.length>=16);
  const raw=new Uint8Array(await crypto.subtle.decrypt(opts(h,i),await derive(k,s),b));
  try{return cfg.validate(JSON.parse(dec.decode(raw)))}finally{raw.fill(0)}
 }
 function connect(){return new Promise((ok,no)=>{
  let r=indexedDB.open('kinoko14-'+cfg.scope,1);
  r.onupgradeneeded=()=>r.result.createObjectStore('vault');
  r.onerror=r.onblocked=()=>no(Error('storage'));r.onsuccess=()=>{db=r.result;db.onversionchange=()=>{db.close();lock()};ok()}
 })}
 function read(){return new Promise((ok,no)=>{let t=db.transaction('vault'),r=t.objectStore('vault').get('pair');t.oncomplete=()=>ok(r.result);t.onabort=()=>no(Error('read'))})}
 // Compare the old record inside the same write transaction. No mutation until both boxes exist.
 function commit(pair){return new Promise((ok,no)=>{
  const t=db.transaction('vault','readwrite',{durability:'strict'}),s=t.objectStore('vault'),r=s.get('pair');
  r.onsuccess=()=>{
   try{must(JSON.stringify(r.result)===JSON.stringify(head));s.put(pair,'pair')}
   catch{try{t.abort()}catch{}no(Error('write'))}
  };
  t.onabort=()=>no(Error('write'));t.oncomplete=()=>{head=pair;ok()}
 })}
 function claim(){return new Promise((ok,no)=>{navigator.locks.request('kinoko14-'+cfg.scope,{ifAvailable:true},async l=>{
  if(!l){no(Error('tab'));return}await new Promise(end=>{release=end;ok()})
 }).catch(no)})}
 function relinquish(){release?.();release=null}
 const clock=t=>new Date(t).toLocaleString('ja-JP',{hour12:false});
 const btn=(n,t,c='')=>'<button class="small '+c+'" type="button" data-vault="'+n+'">'+t+'</button>';
 const pass=(name,label)=>'<label>'+label+'<input id="'+name+'" type="password" maxlength="256" autocomplete="off" spellcheck="false"></label>';
 function status(){
  bar.hidden=!active;if(!active)return;
  bar.className=dirty&&!saving?'unsaved':'';
  bar.innerHTML='<strong role="status">'+(saving?'暗号化して保存中…':dirty?'未保存　書き込み失敗。前の保存分は残っています。':'保存済み　'+clock(head.current.created))+'</strong>'+
  (dirty&&!saving?btn('retry','再試行','primary'):'')+btn('manage','保存・復元')+btn('lock','ロック');
 }
 function say(s){id('vaultMsg').textContent=s}
 function panel(title,copy){
  dialog.innerHTML='<div class="line"><h2>'+title+'</h2>'+btn('exit','閉じる','quiet')+'</div>'+copy+'<p role="alert" id="vaultMsg"></p>';
  if(!dialog.open)dialog.showModal();dialog.querySelector('input[type=password]')?.focus()
 }
 let preview=null,expiry;
 function clearPreview(){clearTimeout(expiry);if(preview&&!active)relinquish();preview=null}
 function dismiss(){clearPreview();dialog.close();dialog.replaceChildren()}
 async function gate(){
  if(active){manage();return}
  await ready;
  if(!db||!crypto.subtle||!navigator.locks){panel('保存機能が利用できません','Chrome / Edge の通常ウィンドウで保存設定をご確認ください。編集は停止しています。');return}
  try{let saved=await read();
   panel(saved?'ロックを解除':'初回設定', '<p>'+cfg.label+' ｜ 合成データ専用</p>'+
   (saved?'<p>このブラウザーで設定したパスワードを入力します。</p>':'<p>12文字以上の長いパスワードを設定します。忘れた場合に備え、別の安全な場所に控えてください。別PCからの移行時もここで新しく設定し、後で復元します。</p>')+
   pass('vp','パスワード')+(saved?'':pass('vp2','もう一度入力'))+btn(saved?'unlock':'init',saved?'ロックを解除':'設定して始める','primary full')+
   (saved?.previous?btn('recover','1つ前の保存状態に戻す'):'')+'<p class="muted">未操作15分、または非表示5分でロックします。実際の場所・写真・GPSは使用しないでください。</p>')
  }catch{panel('読み込み失敗','データは変更していません。保存領域の設定を確認してください。')}
 }
 function backupButtons(){
  return '<div class="vbox"><b>暗号化バックアップを作成</b><p>どちらも同じ内容・暗号化方式の .kinoko ファイルです。今のパスワードで復元できます。</p>'+
   (window.showSaveFilePicker?btn('picker','保存先を指定してバックアップ','primary')+'<small>おすすめ。保存先を選び、書き込み後に読み返して照合します。</small>':'<small>この環境では保存先指定を利用できません。下のダウンロードを使ってください。</small>')+
   btn('download','バックアップをダウンロード')+'<small>保存先はブラウザーの設定に従います。保存後の照合はできないため、ご自身で完了をご確認ください。</small><small>前回の作成（今回の起動中）　'+(backupTime||'未作成')+'</small></div>'
 }
 async function compare(k){
  let prev=await readBox(head.previous,k,'local'),current;
  try{current=await readBox(head.current,k,'local')}catch{}
  must(!closing&&!document.hidden);
  preview={k,prev,current,until:Date.now()+120000};
  expiry=setTimeout(()=>{if(preview&&!busy)dismiss()},120000);
  showCompare()
 }
 function showCompare(){
  const line=(title,data,box)=>'<div class="vbox"><b>'+title+'</b><p>'+(data?clock(box.created)+'<br>'+cfg.summary(data):'取得不可（破損など）。日時・件数は不明です。')+'</p></div>';
  panel('1つ前の保存状態に戻す',line('最新',preview.current,head.current)+line('1つ前',preview.prev,head.previous)+
  '<p>戻した時点より後の変更は失われます。何度でもさかのぼれる取り消し機能ではありません。</p>'+
  btn('confirmPrevious','確認して1つ前に戻す','primary')+(preview.current?backupButtons():'<p>最新分は読めないため退避できません。</p>'))
 }
 async function enter(a){
  const p=id('vp').value;id('vp').value='';if(a==='init'){const same=id('vp2').value===p;id('vp2').value='';must(same)}
  const k=await password(p);await claim();
  try{
   head=await read();let data;
   if(a==='init'){must(head===undefined);data=cfg.validate(cfg.initial());const current=await seal(data,k,'local',1);await commit({current,previous:null})}
   else if(a==='recover'){
    await compare(k);return
   }else data=await readBox(head.current,k,'local');
   if(closing)return;
   key=k;active=true;last=Date.now();hidden=document.hidden?last:0;dismiss();cfg.apply(data);status()
  }catch(e){active=false;key=null;relinquish();throw e}
 }
 async function flush(){
  if(saving||!active||!dirty)return;
  saving=true;status();
  try{while(dirty){
   const n=serial,data=cfg.validate(structuredClone(latest)),current=await seal(data,key,'local',head.current.seq+1);
   await commit({current,previous:head.current});
   if(serial===n){dirty=false;latest=null;delete document.documentElement.dataset.lost}
  }}catch{dirty=true}finally{saving=false;status();if(closing)finishLock()}
 }
 function save(data){
  if(!active||closing||busy&&dialog.open)return;
  latest=structuredClone(data);serial++;dirty=true;flush()
 }
 function finishLock(){
  if(saving||busy)return;
  active=false;key=null;latest=null;relinquish();dirty=false;
  document.body.replaceChildren();
  if(document.visibilityState!=='hidden'&&document.documentElement.dataset.lost==='1')alert('最後の未保存分は反映されませんでした。次回は正常保存分を開きます。');
  location.reload()
 }
 function lock(force=false){
  if(!active||closing)return;
  if(!force&&dirty&&!saving&&!confirm('未保存の変更を破棄してロックしますか？'))return;
  closing=true;clearPreview();document.body.style.visibility='hidden';dialog.close();document.querySelectorAll('dialog').forEach(d=>d.close());
  if(dirty)document.documentElement.dataset.lost='1';
  finishLock()
 }
 function manage(){
  if(!active)return;
  panel('保存・復元','<p>'+cfg.label+' ／ 合成編集だけを暗号化。公開画像と地図本体は含みません。</p>'+backupButtons()+(head.previous?btn('compare','1つ前の保存状態に戻す'):'')+'<div class="vbox"><b>ファイルから復元</b><input id="vfile" type="file" accept=".kinoko,.json">'+pass('backPass','作成時のパスワード')+btn('restore','内容を検査して復元')+btn('importOld','旧版の合成JSONを移行')+'</div>'+
   '<details><summary>パスワードを変更</summary>'+pass('currentPass','現在のパスワード')+pass('nextPass','新しいパスワード（12文字以上）')+pass('again','新しいパスワードを再入力')+btn('rotate','変更を確定')+'</details><p>現在と直前の保存分を保持します。古いバックアップには作成時のパスワードが必要です。</p>');
  dialog.querySelector('input[type=password]')?.blur()
 }
 async function action(a){
  if(busy||closing)return;
  if(a==='exit'){dismiss();return}
  if(a==='lock'){lock();return}
  if(a==='retry'){flush();return}
  if(a==='manage'){manage();return}
  if(saving||dirty){say('保存が完了してから操作してください。未保存時は閉じて再試行してください。');return}
  busy=true;dialog.querySelectorAll('button').forEach(b=>b.disabled=true);say('処理中…');
  try{
   if(['unlock','init','recover'].includes(a)){await enter(a);return}
   if(a==='compare'&&active){await compare(key);return}
   if(preview)must(Date.now()<preview.until);
   if(a==='confirmPrevious'&&preview){
    if(!confirm('1つ前の状態で最新分を置き換えます。よろしいですか？'))return;
    const {k,prev}=preview,seq=Math.max(head.previous.seq,preview.current?head.current.seq:0)+1;
    const current=await seal(prev,k,'local',seq);await readBox(current,k,'local');must(!closing&&preview);
    await commit({current,previous:head.previous});
    key=k;active=true;last=Date.now();hidden=0;dismiss();cfg.apply(prev);status();return
   }
   must(active||preview?.current&&['download','picker'].includes(a));
   if(a==='rotate'){
    const old=await password(id('currentPass').value),next=id('nextPass').value;must(next===id('again').value&&next!==id('currentPass').value);
    const k=await password(next),d=await readBox(head.current,old,'local'),prev=head.previous?await readBox(head.previous,old,'local'):null;
    const previous=prev?await seal(prev,k,'local',head.previous.seq):null,current=await seal(d,k,'local',head.current.seq+1);
    await commit({current,previous});key=k;say('パスワードを変更しました。新しいバックアップを作成してください。')
   }else if(a==='download'||a==='picker'){
    const name='kinoko-'+cfg.scope+'-'+new Date().toISOString().replace(/\D/g,'').slice(0,17)+'.kinoko';
    const handle=a==='picker'?await window.showSaveFilePicker({suggestedName:name}):null;
    const bk=preview?.k||key,data=await readBox(head.current,bk,'local'),box=await seal(data,bk,'backup',head.current.seq);
    await readBox(box,bk,'backup');const text=JSON.stringify(box);must(!closing&&(active||preview));
    if(handle){let w=await handle.createWritable();try{await w.write(text);await w.close()}catch(e){await w.abort().catch(()=>{});throw e}must(await (await handle.getFile()).text()===text)}
    else{const url=URL.createObjectURL(new Blob([text],{type:'application/octet-stream'})),link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),30000)}
    if(!active&&!preview)return;backupTime=clock(box.created);preview?showCompare():manage();say(handle?'保存先の内容も照合しました。':'暗号化ファイルを作成しました。ダウンロード先の保存完了を確認してください。')
   }else if(a==='restore'||a==='importOld'){
    const f=id('vfile').files[0];must(f&&f.size>0&&f.size<=14000000);
    const raw=JSON.parse(await f.text()),data=a==='restore'?await readBox(raw,await password(id('backPass').value),'backup'):cfg.validate(cfg.migrate(raw));
    must(!closing);if(!confirm((a==='restore'?clock(raw.created):'旧版の合成編集')+'　'+cfg.summary(data)+'\n現在の編集を直前世代に残して置き換えます。先に別媒体へ退避しましたか？')){say('中止しました。変更はありません。');return}
    const current=await seal(data,key,'local',head.current.seq+1);await readBox(current,key,'local');
    await commit({current,previous:head.current});cfg.apply(data);manage();say('復元完了　'+cfg.summary(data))
   }
  }catch(e){say(e.message==='tab'?'別のタブで編集中です。先にそちらをロックしてください。':'処理できませんでした。パスワード、ファイル、保存先を確認してください。保存先指定が使えない場合はダウンロードをお試しください。')}
  finally{busy=false;dialog.querySelectorAll('input[type=password]').forEach(i=>i.value='');dialog.querySelectorAll('button').forEach(b=>b.disabled=false);status();if(closing)finishLock()}
 }
 function checkTime(){if(preview&&Date.now()>=preview.until&&!busy)dismiss();let now=Date.now();if(active&&(now<last||now-last>=900000||hidden&&now-hidden>=300000))lock(true)}
 function install(options){
  cfg=options;ready=connect().catch(()=>{db=null});
  dialog=document.createElement('dialog');dialog.id='vpanel';bar=document.createElement('div');bar.id='vbar';bar.hidden=true;
  document.body.append(dialog);id('status').before(bar);
  for(let el of [dialog,bar])el.addEventListener('click',e=>{let b=e.target.closest('[data-vault]');if(b)action(b.dataset.vault)});
  dialog.oncancel=e=>{if(e.target!==dialog)return;e.preventDefault();if(!busy)dismiss()};
  dialog.addEventListener('keydown',e=>{if(e.key==='Enter'&&id('vp')&&e.target.type==='password'){e.preventDefault();dialog.querySelector('.primary').click()}});
  for(let n of ['pointerdown','keydown','wheel','input'])addEventListener(n,e=>{checkTime();if(e.isTrusted&&!closing)last=Date.now()},true);
  setInterval(checkTime,5000);document.addEventListener('visibilitychange',()=>{if(document.hidden&&preview){dismiss()}checkTime();hidden=document.hidden?Date.now():0});
  addEventListener('beforeunload',e=>{if((dirty||saving||busy)&&!closing){e.preventDefault();e.returnValue=true}});
  addEventListener('pagehide',()=>{closing=true;key=null;relinquish();document.body.style.visibility='hidden'});
  addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
 }
 return{install,gate,manage,save,lock,read,seal,readBox,password,get active(){return active&&!closing}}
})();
