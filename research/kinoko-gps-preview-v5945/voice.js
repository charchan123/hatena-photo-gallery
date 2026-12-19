'use strict';
// Fail closed: never fall back to the conventional, potentially cloud-backed API.
(() => {
 let preference='keyboard',run=null,serial=0;
 const status=$('voiceStatus'),editor=$('editor');
 function cancel(){$('voiceStop').hidden=true;serial++;const r=run;run=null;if(r)try{r.abort()}catch{}}
 function say(text){status.textContent=text}
 async function listen(id){
  cancel();const token=serial,current=draft,field=$(id);
  const valid=()=>token===serial&&editor.open&&!document.hidden&&current===draft&&draft?.session===activeSession;
  const API=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!API||typeof API.available!=='function'||!('processLocally' in API.prototype)){
   say('端末内音声認識に対応していません。キーボードで入力してください。');return
  }
  say('端末内の日本語音声認識を確認中…');$('voiceStop').hidden=false;
  try{
   const availability=await API.available({langs:['ja-JP'],processLocally:true});
   if(!valid())return;
   if(availability!=='available'){$('voiceStop').hidden=true;say('端末内の日本語音声認識が利用できません。通信による認識は行いません。手入力してください。');return}
   const r=new API();r.processLocally=true;
   if(r.processLocally!==true){$('voiceStop').hidden=true;say('端末内処理を確認できません。手入力してください。');return}
   r.lang='ja-JP';r.continuous=false;r.interimResults=false;r.maxAlternatives=1;run=r;
   r.onstart=()=>{if(valid())say('聞き取り中…（端末内処理）')};
   r.onresult=e=>{if(!valid())return;const value=Array.from(e.results).filter(v=>v.isFinal).map(v=>v[0].transcript).join(' ').trim();
    if(value){field.value=[field.value,value].filter(Boolean).join(' ').slice(0,field.maxLength);field.dispatchEvent(new Event('input',{bubbles:true}));say('入力内容を確認してから登録してください。')}
    else say('聞き取れませんでした。再試行または手入力してください。')};
   r.onerror=()=>{if(valid())say('音声入力できませんでした。許可・端末内言語の設定を確認するか手入力してください。')};
   r.onend=()=>{if(run===r)run=null;if(valid())$('voiceStop').hidden=true;if(valid()&&status.textContent.startsWith('聞き取り中'))say('入力なし。手入力または再試行してください。')};
   if(valid())r.start();
  }catch{if(valid()){$('voiceStop').hidden=true;say('端末内音声認識を開始できません。手入力してください。')}}
 }
 $('voiceStop').onclick=()=>{cancel();say('音声入力を中止しました。入力済みの内容は残っています。')};
 $('voiceName').onclick=()=>listen('mushroom');$('voiceMemo').onclick=()=>listen('memo');
 editor.addEventListener('close',()=>{cancel();say('')});
 document.addEventListener('visibilitychange',()=>{if(document.hidden){cancel();if(editor.open)say('音声入力を中止しました。')}});
 window.addEventListener('pagehide',cancel);
 window.KinokoVoice=Object.freeze({cancel,open(fresh){say('音声は端末内処理に対応する場合のみ使用します。');if(fresh&&preference==='voice')listen('mushroom')},applyPreference(){preference=$('voicePriority').value==='voice'?'voice':'keyboard'}});
})();
