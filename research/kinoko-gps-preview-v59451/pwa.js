'use strict';
(() => {
 const $p=id=>document.getElementById(id),dialog=$p('pwaDialog');
 const scope='/kinoko-pwa/', version='5.9 Preview 4.5.1';
 let registration=null,installPrompt=null,initialBuild=null,active=null,waiting=null,checking=false;
 let previousController=null,activationPending=false;
 window.kinokoPwaUpdateLock=false;
 // Only the clean pre-exploration state is eligible (including ended/replayed sessions: blocked).
 const idle=()=>typeof phase!=='undefined'&&phase==='ready'&&!window.kinokoPwaUpdateLock&&!window.kinokoMapBusy&&!window.kinokoVaultBusy&&!window.kinokoVaultUnlocked;
 const status=(ready,message,detail)=>{
  $p('pwaState').textContent=message;
  $p('pwaState').dataset.ready=String(ready);
  $p('pwaBadge').dataset.ready=String(ready);
  $p('pwaBadge').textContent=ready?'4.5.1 · オフライン準備完了':'4.5.1 · 準備が必要';
  $p('pwaMessage').textContent=detail;
 };
 function controls(){
  $p('pwaCheck').disabled=checking||!idle();
  $p('pwaUpdate').disabled=checking||!idle()||!registration;
  $p('pwaApply').hidden=!waiting;
  $p('pwaApply').disabled=!idle()||checking||!waiting?.ready;
  $p('pwaReload').hidden=!initialBuild||!active||initialBuild===active.build;
  $p('pwaReload').disabled=!idle()||checking;
  $p('pwaClose').disabled=window.kinokoPwaUpdateLock;
  if(!idle()&&!activationPending)$p('pwaUpdateText').textContent='探索・記録閲覧中は更新できません。記録を確認し、設定から明示的にリセットした後に操作してください。';
  else if(activationPending)$p('pwaUpdateText').textContent='更新の切り替えを待っています。';
  else if(!$p('pwaReload').hidden)$p('pwaUpdateText').textContent='更新済み。探索前に明示的に再起動してください。自動再読み込みはしません。';
  else if($p('pwaUpdateText').dataset.error){}
  else if(waiting)$p('pwaUpdateText').textContent=waiting.version+' · '+waiting.changes+(waiting.ready?'（適用できます）':'（不足あり）');
  else if(!$p('pwaUpdateText').dataset.error)$p('pwaUpdateText').textContent='新しい版はPC配信に再接続して確認できます。';
 }
 function send(worker,type){
  return new Promise((resolve,reject)=>{
   if(!worker){reject(Error('no worker'));return}
   const channel=new MessageChannel(),timeout=setTimeout(()=>{channel.port1.close();reject(Error('timeout'))},6000);
   channel.port1.onmessage=e=>{clearTimeout(timeout);channel.port1.close();resolve(e.data)};
   try{worker.postMessage({type},[channel.port2])}catch(e){clearTimeout(timeout);channel.port1.close();reject(e)}
  });
 }
 async function inspect(repair=false){
  if(checking)return;
  checking=true;controls();
  try{
   const controller=navigator.serviceWorker.controller;
   if(!controller){status(false,'オフライン起動準備中','初回配信中です。準備が完了するまでPC・ADBを切断しないでください。');return}
   active=await send(controller,repair?'REPAIR':'STATUS');
   if(!initialBuild&&active.build)initialBuild=active.build;
   $p('pwaBuild').textContent=active.build?'Build '+active.build.slice(0,8):'';
   if(active.ready&&initialBuild===active.build)status(true,'オフライン起動準備完了','必要なファイルのSHA-256をすべて確認しました。端末のホーム画面への追加と、完全オフラインでの再起動試験を行ってください。');
   else if(active.ready)status(false,'新しい版の再起動待ち','探索開始前に明示的に再起動してください。');
   else status(false,'アプリファイル不足','PCとADBを同じURLで再接続してください。欠損: '+(active.missing||[]).join('、'));
   waiting=registration?.waiting?await send(registration.waiting,'STATUS'):null;
  }catch{status(false,'準備状態を確認できません','PC配信とブラウザ設定を確認し、「準備完了を確認」を押してください。')}
  finally{checking=false;controls()}
 }
 const noteError=message=>{$p('pwaUpdateText').dataset.error='1';$p('pwaUpdateText').textContent=message};
 $p('pwaOpen').onclick=()=>{dialog.showModal();controls();if(registration)inspect()};
 $p('pwaClose').onclick=()=>{if(!window.kinokoPwaUpdateLock)dialog.close()};
 dialog.addEventListener('cancel',e=>{if(window.kinokoPwaUpdateLock)e.preventDefault()});
 $p('pwaCheck').onclick=()=>{if(idle())inspect(true)};
 window.addEventListener('beforeinstallprompt',event=>{
  event.preventDefault();installPrompt=event;$p('pwaInstall').hidden=false;
 });
 $p('pwaInstall').onclick=async()=>{
  if(!installPrompt)return;
  const prompt=installPrompt;installPrompt=null;$p('pwaInstall').hidden=true;
  try{await prompt.prompt();await prompt.userChoice}catch{}
 };
 window.addEventListener('appinstalled',()=>{
  $p('pwaInstallHelp').textContent='ホーム画面追加通知を受け取りました。PC切断・機内モード・再起動試験が必要です。';
 });
 $p('pwaPersist').onclick=async()=>{
  try{
   const granted=!!navigator.storage?.persist&&await navigator.storage.persist();
   $p('pwaInstallHelp').textContent=granted?'ブラウザが永続ストレージの申請を許可しました。手動消去・OSの制約は残ります。':'保存維持は許可されませんでした。オフライン起動を実機で確認してください。';
  }catch{$p('pwaInstallHelp').textContent='この環境では保存維持の申請を利用できません。'}finally{window.KinokoStorage?.refresh()}
 };
 $p('pwaUpdate').onclick=async()=>{
  if(!idle()||checking||!registration)return;
  checking=true;delete $p('pwaUpdateText').dataset.error;controls();
  try{
   await registration.update();
   // Wait for installation to settle, if an update was discovered.
   const worker=registration.installing;
   if(worker)await new Promise((resolve,reject)=>{
    const done=()=>{if(['installed','activated'].includes(worker.state)){clearTimeout(timeout);resolve()}else if(worker.state==='redundant'){clearTimeout(timeout);reject(Error('install'))}};
    const timeout=setTimeout(()=>reject(Error('timeout')),12000);
    worker.addEventListener('statechange',done);done();
   });
   delete $p('pwaUpdateText').dataset.error;
  }catch{noteError('更新できませんでした。現在の版を維持します。PC配信・ファイル整合性を確認してください。')}
  finally{checking=false;await inspect();controls()}
 };
 $p('pwaApply').onclick=async()=>{
  if(!idle()||checking||!registration?.waiting||!waiting?.ready)return;
  delete $p('pwaUpdateText').dataset.error;window.kinokoPwaUpdateLock=true;activationPending=true;controls();
  try{
   const result=await send(registration.waiting,'ACTIVATE');
   if(!result.ok)throw Error(result.reason||'切り替え失敗');
   // No forced reload; wait for controllerchange and let the user press restart.
   setTimeout(()=>{if(activationPending){activationPending=false;window.kinokoPwaUpdateLock=false;noteError('切り替えを確認できませんでした。すべての画面を閉じる前に探索記録を確認してください。');inspect();controls()}},9000);
  }catch(e){activationPending=false;window.kinokoPwaUpdateLock=false;noteError(e.message);controls()}
 };
 $p('pwaReload').onclick=()=>{if(idle()&&active?.ready&&initialBuild!==active.build){window.kinokoPwaUpdateLock=true;location.reload()}};
 // Init *never* reloads and never obtains GPS, requests permissions or installs automatically.
 if(!isSecureContext||!('serviceWorker' in navigator)||location.origin!=='http://127.0.0.1:8641'||!location.pathname.startsWith(scope)){
  status(false,'導入用URLで開いてください','同梱の起動ファイルを使い、http://127.0.0.1:8641/kinoko-pwa/ を開いてください。単独HTMLではPWA登録できません。');controls();return;
 }
 previousController=navigator.serviceWorker.controller;
 navigator.serviceWorker.addEventListener('controllerchange',()=>{
  if(previousController&&previousController!==navigator.serviceWorker.controller&&activationPending){activationPending=false;window.kinokoPwaUpdateLock=false}
  previousController=navigator.serviceWorker.controller;
  // The new worker may still be activating; a status message can race activation.
  inspect();
  for(const delay of [1000,3000,7500])setTimeout(()=>{if(active?.build===initialBuild||!active?.ready||$p('pwaBadge').dataset.ready!=='true')inspect()},delay);
 });
 navigator.serviceWorker.register('./sw.js',{scope,updateViaCache:'none'}).then(async r=>{
  registration=r;
  r.addEventListener('updatefound',()=>{
   const w=r.installing;
   if(w)w.addEventListener('statechange',()=>{if(w.state==='installed'||w.state==='activated'||w.state==='redundant')inspect()});
  });
  await inspect();
  if(!navigator.serviceWorker.controller){await navigator.serviceWorker.ready;await inspect()}
 }).catch(()=>{status(false,'オフライン登録に失敗','初回配信・ブラウザ設定を確認してください。');controls()});
 // Update controls when a dialog is opened; exploration itself is untouched.
})();
