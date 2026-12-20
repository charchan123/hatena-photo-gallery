'use strict';
// Fail closed: no cloud fallback, no automatic recording or download.
(() => {
 const PREF='kinoko.preview.voicePriority.v1',options={langs:['ja-JP'],processLocally:true};
 let preference='keyboard',run=null,serial=0,proposal=null,diagnosticSerial=0,lastAvailability=null,preparing=false,appliedRaw='',autoCategory=null;
 const status=$('voiceStatus'),editor=$('editor'),raw=$('voiceRaw');
 try{if(localStorage.getItem(PREF)==='voice')preference='voice'}catch{}
 $('voicePriority').value=preference;
 const api=()=>{const A=window.SpeechRecognition||window.webkitSpeechRecognition;return A&&typeof A.available==='function'&&'processLocally' in A.prototype?A:null};
 const say=text=>{status.textContent=text};
 function cancel(){serial++;$('voiceStop').hidden=true;const r=run;run=null;if(r)try{r.abort()}catch{}}
 const availabilityText={available:'端末内の日本語音声認識が利用可能です。マイク許可は開始時に確認されます。',downloadable:'日本語言語パック未準備（取得できる可能性があります）。',downloading:'日本語言語パックの準備中です。完了後に再確認してください。',unavailable:'端末内の日本語音声認識が利用できません。言語・ブラウザ・ポリシーのどれが原因かは特定できません。'};
 const diagnosis=$('voiceDiagnosis');
 async function diagnose(){
  const token=++diagnosticSerial,A=api();lastAvailability=null;$('voicePrepare').hidden=true;
  if(!A){diagnosis.textContent='このブラウザは端末内音声APIに対応していません。標準キーボードをオフラインで利用できます。';return}
  diagnosis.textContent='端末内認識の利用可否を確認中…';
  try{
   const v=await A.available(options);if(token!==diagnosticSerial)return;
   lastAvailability=v;
   diagnosis.textContent=availabilityText[v]||'端末内認識の状態を特定できません。';
   $('voicePrepare').hidden=v!=='downloadable'||typeof A.install!=='function';
   let permission=null;try{permission=(await navigator.permissions?.query({name:'microphone'}))?.state}catch{}
   if(token!==diagnosticSerial)return;
   if(permission==='denied')diagnosis.textContent+=' マイク権限は拒否されています。';
   else if(permission==='prompt')diagnosis.textContent+=' マイク権限は開始時に確認される可能性があります。';
  }catch(e){if(token===diagnosticSerial)diagnosis.textContent=e?.name==='NotAllowedError'?'ポリシー・権限により診断できません。詳細は特定できません。':'端末内認識の状態を確認できません。'}
 }
 $('voiceCheck').onclick=diagnose;
 $('voicePrepare').onclick=async()=>{
  const A=api();if(preparing||!A||typeof A.install!=='function'||lastAvailability!=='downloadable'||document.hidden)return;
  if(phase!=='ready'){diagnosis.textContent='言語パックの準備は探索開始前に行ってください。';return}
  if(!confirm('日本語言語パックをブラウザがダウンロードします。Wi-Fi接続を確認してください。音声や発話は送信しません。準備を開始しますか？'))return;
  preparing=true;$('voicePrepare').disabled=$('voiceCheck').disabled=true;
  diagnosis.textContent='日本語言語パックを準備中…（ブラウザによる通信）';
  try{
   const ok=await A.install(options);
   await diagnose();if(!ok)diagnosis.textContent='言語パックの準備が完了しませんでした。 '+diagnosis.textContent;
  }catch{diagnosis.textContent='言語パックを準備できませんでした。権限・通信・対応状況を確認してください。'}
  finally{preparing=false;$('voicePrepare').disabled=$('voiceCheck').disabled=false}
 };
 // Conservative, local candidate extraction. The original transcript stays
 // editable. No inferred species is confirmed without the user's Apply action.
 // Only known, whole-name alternatives. Prefix splitting is a separate opt-in preview.
 const variants=[[/^(?:ペニ|ベニ|ぺに|べに)\s*(?:天狗|テング|てんぐ)\s*(?:岳|茸|タケ|たけ)/u,'ベニテングタケ'],
  [/^(?:山取り|山鳥|ヤマドリ|やまどり)\s*(?:茸|タケ|たけ)\s*(?:もどき|モドキ)/u,'ヤマドリタケモドキ']];
 function matchAlias(s,whole){
  for(const [re,name] of variants){
   const m=s.match(re);
   if(m&&(!whole||m[0].length===s.length)&&[...guide.values()].includes(name))return {name,tail:s.slice(m[0].length)}
  }
 }
 function candidate(value){
  const s=value.trim().normalize('NFKC'),a=matchAlias(s,true);
  return a&&keyText(s)!==a.name?a.name:null
 }
 function remember(value){
  const e=$('heard');e.hidden=false;e.textContent+=(e.textContent?'\n':'')+'原文　'+value
 }
 function clear(){cancel();raw.value='';appliedRaw='';autoCategory=null;clearProposal();say('');$('combined').open=false;$('heard').hidden=true;$('heard').textContent=''}
 function split(value){
  const text=value.trim();if(!text)return null;
  const clean=s=>s.trim().replace(/^[、,。:：\s]+|[、,。:：\s]+$/g,'');
  let name='',memo='',unknown=false;
  const explicit=text.match(/^(?:キノコ名|名前)(?:は|[:：])\s*(.+?)(?:[、,。\s]*メモ(?:は|[:：])\s*(.*))?$/);
  if(explicit){name=clean(explicit[1]);memo=clean(explicit[2]||'')}
  else{
   const missing=text.match(/^(?:名前\s*不明|不明キノコ|不明)(?:[、,。:：\s]+(.*))?$/);
   if(missing){unknown=true;memo=clean(missing[1]||'')}
   else{
    const names=[...guide.values()].sort((a,b)=>b.length-a.length);
    const normal=keyText(text);
    const nameMatch=names.find(n=>normal===keyText(n)||normal.startsWith(keyText(n))&&/^[、,。:：\s]/.test(normal.slice(keyText(n).length)));
    if(!nameMatch){
     const a=matchAlias(text,false);
     if(!a||!(/^[、,。:：\s]/.test(a.tail)||!a.tail||/^[一-龥ぁ-んァ-ヶ]{1,10}の(?:近く|そば|下|脇|根元|周辺)(?:に|で|から)/u.test(a.tail)))return null;
     const rest=a.tail.replace(/^[、,。:：\s]+/,'');
     return rest.length<=320?{name:a.name,memo:rest,unknown:false}:null
    }
    let cut=0;for(let i=1;i<=text.length;i++)if(keyText(text.slice(0,i))===keyText(nameMatch)){cut=i;break}
    if(!cut)return null;
    name=nameMatch;memo=clean(text.slice(cut));
   }
  }
  if(/^(名前不明|不明キノコ|不明)$/.test(name)){unknown=true;name=''}
  if(name.length>64||memo.length>320||(!name&&!unknown))return null;
  if(name){const exact=[...guide.values()].find(n=>keyText(n)===keyText(name));if(exact)name=exact}
  return {name,memo,unknown};
 }
 function clearProposal(){proposal=null;$('voicePreview').hidden=true;$('voicePreview').textContent='';$('voiceUse').hidden=true}
 function propose(){
  clearProposal();proposal=split(raw.value);$('voicePreview').hidden=false;
  if(!proposal){$('voicePreview').textContent='自動振り分けできません。原文を確認し「名前は…、メモは…」と修正するか、下の個別欄へ入力してください。';return}
  $('voicePreview').textContent='確認用候補（未反映）\n名前：'+(proposal.unknown?'不明':proposal.name)+'\nメモ：'+(proposal.memo||'なし');
  $('voiceUse').hidden=false;
 }
 raw.addEventListener('input',clearProposal);
 $('category').addEventListener('change',()=>{autoCategory=null});
 $('voiceSplit').onclick=propose;
 $('voiceUse').onclick=()=>{
  if(!proposal||!editor.open)return;
  const {name,memo,unknown}=proposal,n=$('mushroom'),m=$('memo');
  // Keep existing nonempty fields unless the user explicitly confirms replacing.
  if((n.value&&n.value!==name||m.value&&m.value!==memo)&&!confirm('入力済みの名前・メモを候補で置き換えますか？ キャンセルすると現在の入力を保持します。'))return;
  n.value=name;m.value=memo;const cat=$('category');if(unknown&&cat.value!=='不明・候補名'){autoCategory=cat.value;cat.value='不明・候補名'}else if(!unknown&&autoCategory!==null&&cat.value==='不明・候補名'){cat.value=autoCategory;autoCategory=null;}n.dispatchEvent(new Event('input',{bubbles:true}));m.dispatchEvent(new Event('input',{bubbles:true}));
  appliedRaw=raw.value;clearProposal();say('候補を反映しました。名前・メモを確認・編集してから登録してください。');
 };
 const fallback='通信による認識は行いません。通信OFFで標準キーボードのマイクを使うか、手入力してください。';
 async function listen(id){
  cancel();const token=serial,current=draft,field=$(id);
  const valid=()=>token===serial&&editor.open&&!document.hidden&&current===draft&&draft?.session===activeSession;
  const A=api();
  if(!A){field.focus();say('端末内音声認識に対応していません。'+fallback);return}
  say('端末内の日本語音声認識を確認中…');$('voiceStop').hidden=false;
  try{
   const v=await A.available(options);
   if(!valid())return;
   if(v!=='available'){field.focus();$('voiceStop').hidden=true;say((availabilityText[v]||'端末内認識の状態を特定できません。')+' '+fallback+(v==='downloadable'?' 探索設定から日本語パックを準備できます。':''));return}
   const r=new A();r.processLocally=true;
   if(r.processLocally!==true){$('voiceStop').hidden=true;say('端末内処理を確認できません。'+fallback);return}
   r.lang='ja-JP';r.continuous=false;r.interimResults=false;r.maxAlternatives=1;run=r;
   r.onstart=()=>{if(valid())say('音声認識中…（端末内処理）')};
   r.onresult=e=>{
    if(!valid())return;
    const value=Array.from(e.results).filter(v=>v.isFinal).map(v=>v[0].transcript).join(' ').trim();
    if(!value){say('聞き取れませんでした。再試行または手入力してください。');return}
    const combined=[field.value,value].filter(Boolean).join(' ');
    if(combined.length>field.maxLength){say('文字数の上限を超えるため反映しません。既存の入力を保持しました。');return}
    if(id!=='voiceRaw')remember(value);
    field.value=combined;field.dispatchEvent(new Event('input',{bubbles:true}));
    if(id==='voiceRaw'){propose();say('認識完了。原文と振り分け候補を確認してください。')}
    else say('認識完了。入力内容を確認してから登録してください。');
   };
   r.onerror=e=>{if(valid())say((e.error==='not-allowed'?'マイクが許可されていないか、ブラウザが開始を拒否しました。':e.error==='no-speech'?'聞き取れませんでした。':e.error==='aborted'?'音声入力を中止しました。':'端末内音声入力できませんでした。')+' '+fallback)};
   r.onend=()=>{if(run===r)run=null;if(valid()){$('voiceStop').hidden=true;if(status.textContent.startsWith('音声認識中'))say('入力なし。再試行または手入力してください。')}};
   if(valid())r.start();
  }catch{if(valid()){run=null;$('voiceStop').hidden=true;say('端末内音声認識を開始できません。'+fallback)}}
 }
 $('voiceStop').onclick=()=>{cancel();say('音声入力を中止しました。入力済みの内容は残っています。')};
 $('voiceBoth').onclick=()=>listen('voiceRaw');$('voiceName').onclick=()=>listen('mushroom');$('voiceMemo').onclick=()=>listen('memo');
 $('voiceKeyboard').onclick=()=>{cancel();raw.focus();say('原文欄でキーボードのマイクを利用する場合は、Wi-Fi・モバイル通信をOFFにしてください。')};
 editor.addEventListener('close',()=>{if(!editor.open)clear()});
 document.addEventListener('visibilitychange',()=>{if(document.hidden){cancel();if(editor.open)say('音声入力を中止しました。')}});
 window.addEventListener('pagehide',cancel);
 window.KinokoVoice=Object.freeze({cancel,clear,candidate,remember,open(fresh){clear();say('端末内認識が使えないときは、通信OFFでキーボードのマイクか手入力を使えます。');if(fresh&&preference==='voice')$('voiceName').focus()},
  reloadPreference(){$('voicePriority').value=preference},
  applyPreference(){const next=$('voicePriority').value==='voice'?'voice':'keyboard';if(next===preference)return;try{localStorage.setItem(PREF,next);preference=next}catch{preference=next;window.alert('設定を保存できません。再起動後は以前の設定になります。')}},
  confirmUnapplied(){return !raw.value.trim()||raw.value===appliedRaw||confirm('一括入力原文が未反映です。名前・メモの入力欄だけで登録しますか？')},
  split
 });
})();
