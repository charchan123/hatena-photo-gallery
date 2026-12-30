'use strict';
function panel(make){
 creating=make;++epoch;cache=null;focus=null;drawing=false;origin=null;$('rect').classList.remove('on');
 $('editor').hidden=!make;$('manager').hidden=make;$('create').classList.toggle('on',make);$('view').classList.toggle('on',!make);
 $('mode').hidden=make||!active;$('mode').selectedIndex=0;$('follow').hidden=true;$('pw').value='';
 $('tools').hidden=make||!active;
 set('caption',make?'範囲の指定':active?.h.title||'保存した地図を開く');
 set('legend',make?'概略図　黄線 主要道　青線 河川・海岸　▲ 山頂　緑枠 生成する範囲':'黄 実線 主要道　白 一般道　茶 破線 作業道等　赤 破線 歩道等　紫 通行制限タグ（一部）　青 水系');
 set('by',make?credits:active?.h.attribution||credits);
 status();refit();
}
async function show(item){
 active=item;panel(false);set('total',library.length);let list=$('list');list.replaceChildren();
 for(let pack of library){
  const el=document.createElement('button');el.textContent=pack.h.title+'　'+size(pack.file.size);el.className=pack===item?'on':'';
  el.onclick=guard(()=>show(pack));list.append(el)
 }
 if(!item){set('details','');return}
 let h=item.h,c=h.common,[w,d]=dims(item.B);
 set('details','✓ 検査済み　'+(item.legacy?'旧版':item.sealed?'暗号化から展開':'共通 1.0')+'\n'+w.toFixed(2)+' × '+d.toFixed(2)+' km　Z'+item.s.min+'〜'+item.s.max+'　'+item.s.index.size+'枚\n'+item.B.map(v=>v.toFixed(4)).join(' / ')+(c?'\n作成 '+new Date(c.generated).toLocaleString('ja-JP')+'\n元データ確認 '+c.sourceDate+'　等高線 '+c.interval+'m\n'+Object.entries(c.counts).map(([k,v])=>({main:'主要道',track:'作業道',trail:'歩道等',river:'河川',peak:'山頂',lake:'水面',wood:'森林'})[k]?({main:'主要道',track:'作業道',trail:'歩道等',river:'河川',peak:'山頂',lake:'水面',wood:'森林'})[k]+v:'').filter(Boolean).join('・')+'（抽出断片）':'')+'\nSHA-256　'+item.hash.slice(0,16)+'…');
 await refresh()
}
async function add(item){
 let exists=library.find(p=>p.hash===item.hash);
 if(!exists){must(library.length<12&&library.reduce((a,b)=>a+b.file.size,item.file.size)<128*1024*1024,'一覧の地図を減らしてください');library.unshift(item)}
 await show(exists||item);if(exists)status('同じ地図を一覧から開きました')
}
button('view',()=>show(active));button('create',()=>{panel(true);choose()});
button('add',()=>$('load').click());
$('load').onchange=async()=>{
 let f=$('load').files[0];$('load').value='';if(lock||!f)return;
 busy(true);status('ファイルを検査しています');
 try{
  let sealed=await f.slice(0,8).text()==='KMAPENC1';
  if(sealed)f=await crypt(f,val('pw'),false);
  let pack=await checkPack(f);pack.sealed=sealed;await add(pack)
 }catch{status('開けません。ファイル形式・整合性・パスワード・一覧の容量を確認してください。',true)}
 finally{busy(false);$('pw').value=''}
};
button('remove',async()=>{
 if(confirm('一覧から外します。未保存の地図は失われます。ディスクのファイルは削除しません。')){library.splice(library.indexOf(active),1);await show(library[0]||null)}
});
button('clear',()=>{if(confirm('未保存の地図を含む全ての作業を閉じますか？')){document.body.replaceChildren();location.reload()}});
button('reuse',()=>{
 let b=active.B,[w,h]=dims(b);
 must(valid(b)&&inside(M.bounds,b[0],b[1])&&inside(M.bounds,b[2],b[3]),'対応する広域データに変更してから再利用してください');
 panel(true);$('width').value='0';$('wide').value=w.toFixed(6);$('high').value=h.toFixed(6);
 center((b[0]+b[2])/2,(b[1]+b[3])/2,active.h.title);B=b.slice();update()
});
button('rename',async()=>{
 must(!active.legacy,'旧版は読み取り専用です');
 let name=prompt('新しい名前（保存時に別ファイルになります）',active.h.title)?.trim();if(!name)return;must(name.length<=60);
 busy(true);try{
 const h={...active.h,title:name};delete h.integrity;h.integrity=await KN.sha(enc.encode(JSON.stringify(h)));
 let p=await checkPack(binary(h,[active.file.slice(active.s.base)]));p.sealed=active.sealed;
 library[library.indexOf(active)]=p;await show(p);status('一覧の名前を変更しました。新しいファイルとして保存してください。')
 }finally{busy(false)}
});
async function save(encrypted){
 const file=active.file,pass=val('pw');
 if(!encrypted&&!confirm('地図名・範囲を含む平文で新規保存します。公開の試験地域に限ります。'))return;
 if(encrypted)must(pass.trim().length>=12,'12文字以上の試験用パスワードを入力してください');
 const ext=encrypted?'.kmenc':'.kmap',filename='map-'+crypto.randomUUID().slice(0,12)+ext;
 let handle,writer;
 busy(true);
 try{
  if(window.showSaveFilePicker){
   handle=await window.showSaveFilePicker({suggestedName:filename,types:[{description:'共通地図',accept:{'application/octet-stream':[ext]}}]});
   must((await handle.getFile()).size===0,'既存の内容があるため中止しました。別名で保存してください')
  }
  let output=encrypted?await crypt(file,pass,true):file;
  if(encrypted)must(await KN.sha(await (await crypt(output,pass,false)).arrayBuffer())===active.hash);
  if(handle){
   writer=await handle.createWritable();await writer.write(output);await writer.close();writer=null;
   must(await KN.sha(await (await handle.getFile()).arrayBuffer())===await KN.sha(await output.arrayBuffer()),'保存結果の再照合に失敗しました');
   status('保存と再照合が完了しました')
  }else{
   let a=document.createElement('a');a.download=filename;a.href=URL.createObjectURL(output);a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000);
   status('ダウンロードを開始しました。保存先はブラウザーの設定に従います。再度開いて確認してください。')
  }
 }catch(e){
  if(writer)await writer.abort().catch(()=>{});
  status(e.name==='AbortError'?'保存を中止しました':'保存できません。新しい保存先・空き容量・権限を確認してください。',true)
 }finally{busy(false);$('pw').value=''}
}
button('seal',()=>save(true));button('plain',()=>save(false));
$('cancel').onclick=()=>{cancelled=true};
button('build',async()=>{
 must(P&&val('name').trim(),'範囲と名前を確認してください');
 busy(true);cancelled=false;$('cancel').hidden=$('progress').hidden=false;$('progress').value=0;
 let start=performance.now(),last=0;
 const progress=async(v,t)=>{
  let now=performance.now(),s=(now-start)/1000;
  if(now-last>65||v===0){
   $('progress').value=v;status(t+'　'+Math.round(v*100)+'%　経過 '+s.toFixed(1)+'秒'+(v>.05?'　残り約 '+Math.ceil(s*(1-v)/v)+'秒':''));last=now;await sleep()
  }must(!cancelled,'中断しました。条件を変えて再試行できます。')
 };
 try{
  await progress(0,'準備中');
  let item=await generate(M,P,val('name'),val('style'),progress);must(!cancelled,'生成を中断しました');
  await add(item);status('100%　生成・検査・表示 '+((performance.now()-start)/1000).toFixed(1)+'秒　未保存')
 }catch(e){status(e.name==='Error'?e.message:'生成できません。範囲を小さくして再試行してください。',true)}
 finally{busy(false)}
});
(async()=>{
 panel(true);busy(true);
 try{await setBase(new Blob([un64(SAMPLE)]))}
 catch{status('体験版を読み込めません。「変更」から広域ファイルを選択してください。',true)}
 finally{busy(false)}
})();
