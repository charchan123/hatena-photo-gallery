'use strict';
// An empty session is the only way to change export policy.
const urls=new Set(),main=document.querySelector('main');
function live(){must(!closedSession&&started&&!document.hidden&&Date.now()<deadline,'作業時間が終了しました')}
function discard(){
 if(closedSession)return;
 closedSession=true;started=false;lock=cancelled=true;++epoch;
 main.hidden=true;for(const d of document.querySelectorAll('dialog[open]'))d.close();
 for(const u of urls)URL.revokeObjectURL(u);urls.clear();
 for(const i of document.querySelectorAll('input'))i.value='';
 for(const item of library){item.grid.fill(0);item.receipt=null}
 library.length=0;M?.img.close();if(cache)cache.out.width=0;
 M=B=P=active=cache=focus=origin=box=null;map.width=map.height=0;
 // Tear down the realm as well, including any in-flight operations.
 document.body.replaceChildren();location.replace('locked.html')
}
$('wipe').onclick=discard;
for(const t of ['keydown','pointerdown','wheel','input'])addEventListener(t,e=>{
 if(!started||!e.isTrusted)return;
 if(Date.now()>=deadline)discard();else deadline=Date.now()+300000
},true);
setInterval(()=>{if(started&&Date.now()>=deadline)discard()},1000);
document.addEventListener('visibilitychange',()=>{if(document.hidden&&started)discard()});
addEventListener('pagehide',()=>{if(started)discard()});
addEventListener('pageshow',e=>{if(e.persisted)location.reload()});
function ask(message,rename=false){
 live();let d=$('question'),input=$('newname');input.hidden=!rename;input.value='';
 set('ask',message);d.returnValue='no';d.showModal();
 return new Promise(resolve=>{
  $('ok').onclick=()=>d.close('yes');$('back').onclick=()=>d.close('no');
  d.onclose=()=>{let v=d.returnValue==='yes'&&!closedSession?(rename?input.value.trim():true):false;input.value='';set('ask','');resolve(v)}
 })
}
function resetEditor(){
 $('matches').replaceChildren();$('search').value=$('name').value='';
 $('lat').value=$('lon').value='';$('width').value='8';$('wide').value='8';$('high').value='6';
 $('pref').selectedIndex=$('city').selectedIndex=-1;
 set('plan','');B=P=origin=focus=null;drawing=false
}
function panel(make){
 live();creating=make;++epoch;if(cache)cache.out.width=0;cache=null;focus=null;drawing=false;origin=null;$('rect').classList.remove('on');
 $('editor').hidden=!make;$('manager').hidden=make;$('create').classList.toggle('on',make);$('view').classList.toggle('on',!make);
 $('mode').hidden=make||!active;$('mode').selectedIndex=0;$('follow').hidden=true;$('pw').value='';
 $('tools').hidden=make||!active;$('plain').hidden=privateOnly||!active?.local;
 set('caption',make?'範囲の指定':active?.h.title||'保存した地図を開く');
 set('legend',make?'概略図　黄線 主要道　青線 河川・海岸　▲ 山頂　緑枠 生成する範囲':'黄 主要道　白 一般道　茶 作業道等　赤 歩道等　紫 通行制限タグ（一部）　青 水系');
 set('by',make?credits:active?.h.attribution||credits);status();refit()
}
function receipt(){
 $('verify').disabled=!active?.receipt;set('receipt',active?.receipt?.message||'')
}
async function show(item,prepared){
 live();active=item;panel(false);set('total',library.length);let list=$('list');list.replaceChildren();receipt();
 for(const pack of library){
  const el=document.createElement('button');el.textContent=pack.h.title+'　'+size(pack.file.size);el.className=pack===item?'on':'';
  el.onclick=guard(()=>show(pack));list.append(el)
 }
 if(!item){set('details','');return}
 let h=item.h,c=h.common,[w,d]=dims(item.B);
 const trust=item.local?'この画面で固定素材から生成':item.legacy?'旧固定6図の一つと一致':'構造検査済み ／ 発行元未確認';
 set('details',trust+'\n'+(item.legacy?'旧固定図':c.version===1?'共通 1.0・旧形式':'共通 1.1')+(item.sealed?' ／ 復号済み':'')+'\n'+w.toFixed(2)+' × '+d.toFixed(2)+' km　Z'+item.s.min+'〜'+item.s.max+'　'+item.s.index.size+'枚'+(c?'\n素材版 '+c.edition+' ／ '+(item.local?'固定照合':'申告値')+' '+c.source.slice(0,10)+' ／ 等高線 '+c.interval+' m\n'+Object.entries(c.counts).map(([k,v])=>({main:'主要道',track:'作業道',trail:'歩道等',river:'河川',peak:'山頂',lake:'水面',wood:'森林'})[k]?({main:'主要道',track:'作業道',trail:'歩道等',river:'河川',peak:'山頂',lake:'水面',wood:'森林'})[k]+v:'').filter(Boolean).join('・')+'（抽出断片）':'')+(privateOnly?'':'\nSHA-256　'+item.hash.slice(0,16)+'…'));
 if(prepared){cache=prepared;paint()}else await refresh()
}
async function add(item,replace=false){
 live();const exists=library.find(p=>p.hash===item.hash);
 if(exists){await show(exists);status('同じ地図が一覧にあります');return}
 must((replace||library.length<12)&&library.reduce((a,b)=>a+b.file.size,item.file.size)-(replace?active.file.size:0)<128*1024*1024,'一覧の地図を減らしてください');
 let prepared=await mosaic(item,item.s.min);live();
 if(replace)library[library.indexOf(active)]=item;else library.unshift(item);
 resetEditor();await show(item,prepared)
}
button('view',()=>{resetEditor();return show(active)});
button('create',()=>{panel(true);if(M){$('pref').selectedIndex=0;pref()}});
button('add',()=>$('load').click());
async function openMap(f,pass,compare=false){
 live();must(f.size>16&&f.size<128*1024*1024,'容量を確認してください');
 const sealed=await f.slice(0,8).text()==='KMAPENC1';
 if(sealed){must(privateOnly||compare,'暗号化地図は非公開モードで開いてください');f=await crypt(f,pass,false)}
 const item=await checkPack(f);live();must(sealed||item.h.common?.origin?.mode!=='protected','非公開地図には暗号化が必要です');item.sealed=sealed;return item
}
$('load').onchange=async()=>{
 const f=$('load').files[0],pass=val('pw');$('load').value=$('pw').value='';if(lock||!f)return;
 busy(true);status('検査中…');
 try{
  const item=await openMap(f,pass);
  if(!item.legacy&&!await ask('発行元は未確認です。自分で生成した試験地図に限り、一時表示しますか？ 外部からの地図は取り消してください。')){status('追加を取り消しました');return}
  await add(item)
 }catch(e){
  if(!closedSession){
   const reason=e.safe?e.message:'認証・ファイル形式・整合性を確認してください。';
   status('追加を中止しました。'+reason,true);
   await ask('追加できません。'+reason+' 元の一覧を保持しました。画面に戻ります。')
  }
 }finally{busy(false)}
};
button('remove',async()=>{
 if(await ask('一覧から外し、編集中の範囲も消去します。未保存の地図は失われます。ファイルは削除しません。')){
  library.splice(library.indexOf(active),1);resetEditor();await show(library[0]||null)
 }
});
button('clear',discard);
button('reuse',()=>{
 const b=active.B,[w,h]=dims(b);
 must(M&&valid(b)&&inside(M.bounds,b[0],b[1])&&inside(M.bounds,b[2],b[3]),'対応する広域データが必要です');
 panel(true);$('width').value='0';$('wide').value=w.toFixed(6);$('high').value=h.toFixed(6);
 center((b[0]+b[2])/2,(b[1]+b[3])/2,active.h.title);B=b.slice();update()
});
button('rename',async()=>{
 must(!active.legacy,'旧固定図は読み取り専用です');
 const name=await ask('新しい名前を入力してください。元ファイルは変更しません。',true);if(!name)return;
 busy(true);try{
 const h={...active.h,title:name};delete h.integrity;h.integrity=await KN.sha(enc.encode(JSON.stringify(h)));
 const p=await checkPack(binary(h,[active.file.slice(active.s.base)]));p.sealed=active.sealed;p.local=active.local;
 await add(p,true);status('一覧の名前を変更しました。未保存です。')
 }finally{busy(false)}
});
async function save(encrypted){
 const item=active,pass=val('pw');$('pw').value='';
 must(encrypted||(!privateOnly&&item.local&&!item.sealed),'平文出力は公開モードで新しく作った地図だけです');
 if(!encrypted&&!await ask('名前・範囲を含む平文です。公開試験地域であることを確認し、別名で保存しますか？'))return;
 if(encrypted)must(pass.trim().length>=12,'12文字以上の試験用パスワードを入力してください');
 busy(true);item.receipt=null;receipt();
 try{
  live();status(encrypted?'暗号化と復号照合中':'照合中');
  let output=encrypted?await crypt(item.file,pass,true):item.file;
  const hash=await KN.sha(await output.arrayBuffer());
  must((encrypted?await KN.sha(await (await crypt(output,pass,false)).arrayBuffer()):hash)===item.hash);
  live();const a=document.createElement('a');a.download='map-'+crypto.randomUUID()+(encrypted?'.kmenc':'.kmap');
  const url=a.href=URL.createObjectURL(output);urls.add(url);
  setTimeout(()=>{URL.revokeObjectURL(url);urls.delete(url)},60000);
  a.click();item.receipt={hash,encrypted,message:(encrypted?'暗号化完了':'公開平文')+' ／ ダウンロード開始。保存は未確認です。'};receipt();status()
 }catch{status('出力を完了できません。空き容量と権限を確認して再試行してください。',true)}
 finally{busy(false)}
}
button('seal',()=>save(true));button('plain',()=>save(false));button('verify',()=>$('read').click());
$('read').onchange=async()=>{
 const f=$('read').files[0],pass=val('pw');$('read').value=$('pw').value='';
 if(!f||lock||!active?.receipt)return;
 busy(true);const r=active.receipt;
 try{
  must(f.size<128*1024*1024&&await KN.sha(await f.arrayBuffer())===r.hash);
  const item=await openMap(f,pass,true);must(item.hash===active.hash&&item.sealed===r.encrypted);
  r.message='選択ファイル読戻し・SHA-256・'+(r.encrypted?'復号・':'')+'内容一致。別媒体は別途確認してください。';status()
 }catch{r.message='照合未完了。保存ファイルとパスワードを確認して再試行してください。'}
 finally{if(!closedSession)receipt();busy(false)}
};
$('cancel').onclick=()=>{cancelled=true};
button('build',async()=>{
 must(P&&safeName(val('name').trim()),'範囲と名前を確認してください。パス・URL・山かっこは使えません。');
 busy(true);cancelled=false;$('cancel').hidden=$('progress').hidden=false;$('progress').value=0;
 let start=performance.now(),last=0;
 const progress=async(v,t)=>{
  live();let now=performance.now(),s=(now-start)/1000;must(s<180,'生成時間を超えました');
  if(now-last>65||v===0){
   $('progress').value=v;status(t+'　'+Math.round(v*100)+'%　経過 '+s.toFixed(1)+'秒'+(v>.05?'　残り約 '+Math.ceil(s*(1-v)/v)+'秒':''));last=now;await sleep()
  }must(!cancelled,'中断しました。条件を変えて再試行できます。')
 };
 try{
  await progress(0,'準備中');
  let item=await generate(M,P,val('name'),val('style'),progress);must(!cancelled,'生成を中断しました');
  item.local=true;await add(item);status('100%　生成・検査・表示 '+((performance.now()-start)/1000).toFixed(1)+'秒　未保存')
 }catch(e){status(e.name==='Error'?e.message:'生成できません。範囲を小さくして再試行してください。',true)}
 finally{busy(false)}
});
async function start(secure){
 if(started||closedSession)return;
 started=true;deadline=Date.now()+300000;privateOnly=secure;
 $('entry').hidden=true;main.hidden=false;
 const info=(secure?'非公開試験 ／ 暗号化のみ':'公開試験 ／ 平文可')+'　非表示・5分離席で破棄';
 set('policy',info);set('policy2',info);
 panel(true);busy(true);
 try{await setBase(new Blob([un64(SAMPLE)]))}
 catch{status('体験版の照合に失敗しました。広域ファイルを変更してください。',true)}
 finally{busy(false)}
}
$('secure').onclick=()=>start(true);$('public').onclick=()=>start(false);
$('secure').disabled=$('public').disabled=false;
