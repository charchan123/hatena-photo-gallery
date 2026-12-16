import {openVault,digest,backup,unpack} from "./vault.js";
const $=id=>document.getElementById(id),frame=$("screen"),panel=$("panel");
const timer="kinoko_real_v5_running",log="kinoko_real_v5_log";
const say=s=>{$("notice").textContent=s;};
const message=s=>{$("progress").textContent=s;};
const date=t=>new Date(t).toLocaleString("ja-JP",{timeZone:"Asia/Tokyo"});
const utf=s=>new TextEncoder().encode(s);
const enc=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"");
let v,items,dead=false,busy=false,ready=false,dirty=false,task=Promise.resolve();
let last,wall,mono,hiddenAt;
function touch(){last=Date.now();}
const sw=navigator.serviceWorker;
if(sw)sw.register("/sw.js").then(()=>sw.ready).then(()=>{ready=true;status();}).catch(()=>say("圏外の準備に失敗しました。"));
async function api(path,body={},vault=v){
  if(["challenge","login","logout"].includes(path))return request(path,body,vault);
  const {nonce}=await request("proof",{},vault);
  const priv=await crypto.subtle.importKey("jwk",vault.state.pair.secret,{name:"ECDSA",namedCurve:"P-256"},false,["sign"]);
  const bytes=utf(JSON.stringify(["request55",location.origin,vault.user,vault.device,nonce,"/api/"+path,body.target??null,body.revision??null]));
  const signature=enc(await crypto.subtle.sign({name:"ECDSA",hash:"SHA-256"},priv,bytes));
  return request(path,{...body,nonce,signature},vault);
}
async function request(path,body,vault){
  const r=await fetch("/api/"+path,{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({user:vault.user,device:vault.device,...body}),cache:"no-store",redirect:"error",signal:AbortSignal.timeout(6000)});
  if(!r.ok)throw Error(String(r.status));
  return r.json();
}
let retirement;
function retire(){return retirement??=sendLogout().finally(()=>{retirement=null;});}
async function sendLogout(){
  if(!localStorage.getItem("k55-logout"))return;
  await api("logout",{},{});
  localStorage.removeItem("k55-logout");
}
addEventListener("online",()=>retire().catch(()=>{}));
if(navigator.onLine)retire().catch(()=>{});
async function material(vault){
  const {value,hash}=await api("data",{},vault);
  const data=JSON.parse(value);
  if(await digest(value)!==hash||data.account!==vault.user||data.source!=="lab54"||
    data.filterVersion!=="season-week-v1"||Object.keys(data.daily.all).length!==366||
    ![1,2].includes(data.revision))throw Error("material");
  return {...data,version:hash};
}
async function authenticate(vault,code){
  const opts={name:"ECDSA",namedCurve:"P-256"};
  const {nonce}=await api("challenge",{code},vault);
  const pair=vault.state.pair;
  const keys=pair?null:await crypto.subtle.generateKey(opts,true,["sign","verify"]);
  const priv=pair?await crypto.subtle.importKey("jwk",pair.secret,opts,false,["sign"]):keys.privateKey;
  const key=pair?.pub||await crypto.subtle.exportKey("jwk",keys.publicKey);
  const signature=enc(await crypto.subtle.sign({name:"ECDSA",hash:"SHA-256"},priv,
    utf(JSON.stringify(["lab55",location.origin,vault.user,vault.device,nonce]))));
  const grant=await api("login",{key,signature,nonce},vault);
  if(Math.abs(grant.issued-Date.now())>60000||grant.until-grant.issued!==43200000)throw Error("time");
  await vault.save({...grant,pair:pair||{pub:key,secret:await crypto.subtle.exportKey("jwk",priv)}},
    vault.data?undefined:await material({...vault,state:{pair:{secret:await crypto.subtle.exportKey("jwk",priv)}}}));
}
function valid(s){
  return s.until>Date.now()&&Date.now()>=s.issued-60000&&s.seen<=Date.now()+3000&&s.until-s.issued<=43200000;
}
async function verify(vault){
  if(!valid(vault.state))throw Error("time");
  const s=await api("status",{},vault);
  if(s.until!==vault.state.until||Math.abs(s.time-Date.now())>60000)throw Error("time");
  return s.version;
}
function status(){
  if(!v||dead)return;
  const s=v.state,b=s.copy,count=JSON.parse(items[log]||"[]").length;
  const warn=!b||b.head!==(JSON.parse(items[log]||"[]").at(-1)?.hash??null)||Date.now()-b.time>7*86400000||b.serial!==s.serial;
  $("signal").textContent=(navigator.onLine?"接続中":"圏外")+(warn?" · 要バックアップ":"")+(ready?"":" · 準備中");
  $("status").textContent=(ready?"圏外の準備済み":"圏外の準備ができていません")+"　登録済み・解除中\n資料基準日 "+v.data.sourceDate+"　合成資料 第"+v.data.revision+"版\n圏外の期限 "+date(s.until)+"（日本時間）";
  $("counts").textContent="履歴 "+count+"件（候補・修正を含む）　下書き "+
    Object.keys(items).filter(k=>k.endsWith("_new")||k.endsWith("_edit")).length+"件\n"+
    (b?"前回の書き出し "+date(b.time)+" ・ "+b.count+"件":"まだ書き出していません。")+
    (warn?"\nバックアップを作成してください。":"\nファイルとキーの保管を確認してください。");
}
function queue(work){
  if(dead)return Promise.reject(Error("locked"));
  task=task.catch(()=>{}).then(work);
  task.catch(()=>{dirty=true;say("保存を確認できません。容量を確認し、画面を閉じずに入力を再試行してください。");});
  return task;
}
// Normal fields reflect current input immediately. Critical fields become visible only after readback.
function write(k,x,critical=false,remove=[]){
  if(dead&&!critical)return; // Ignore late pagehide clock anchors after lock.
  const apply=o=>{for(const name of remove)delete o[name];if(x===null)delete o[k];else o[k]=x;};
  if(!critical)apply(items);
  return queue(async()=>{
    const next={...items};
    apply(next);
    const serial=JSON.stringify(next)===JSON.stringify(v.state.items)?v.state.serial:(v.state.serial||0)+1;
    await v.save({items:next,serial});
    if(critical)apply(items);
    dirty=false;status();
  });
}
async function flush(){await task;await v.flush();}
function working(){return frame.contentWindow?.busy?.()||busy;}
function go(diary){
  if(working()||dead)return say("保存処理が終わってから移動してください。");
  busy=true;
  frame.inert=true;
  flush().then(()=>{
    if(dead)return;
    frame.contentWindow.location.replace(diary?"/diary.html":"/nav.html");
  }).catch(()=>say("入力を保存できていません。再試行してください。")).finally(()=>{busy=false;frame.inert=false;});
}
function clearKeys(){
  for(const id of ["next","restoreKey","recovery","file"])$(id).value="";
  $("recovery").type="password";$("keybox").hidden=true;
}
function settings(){
  if(working())return;
  message("");status();branches();panel.showModal();
}
async function lock(logout=false,force=false){
  if(dead)return;
  if(!force&&working())return say("処理中です。完了後に再度押してください。");
  if(!force&&dirty&&!confirm("保存を確認できない入力があります。最後に保存できた状態まで戻ってロックしますか？"))return;
  dead=true;document.body.hidden=true;clearKeys();
  try{
    if(force)setTimeout(()=>location.replace("/index.html"),4000);
    await flush().catch(()=>{if(!force&&!logout&&!dirty)throw Error("unsaved");});
    if(logout){
      // A durable local tombstone denies offline unlock even without network.
      await v.save({until:0});
      localStorage.setItem("k55-logout","1");
      if(navigator.onLine)await retire().catch(()=>{});
    }
  }catch{
    if(!force){dead=false;document.body.hidden=false;message("保存できず中止しました。");say("保存に失敗しました。容量を確認してください。");return;}
  }
  delete window.bridge;
  frame.remove();location.replace("/index.html");
}
function guard(){
  if(!v||dead)return;
  const now=Date.now();
  if(!valid(v.state)||now<wall-3000||Math.abs(now-wall-(performance.now()-mono))>120000){
    lock(true,true);return;
  }
  if(now-last>1800000||hiddenAt&&now-hiddenAt>300000){lock(false,true);return;}
  wall=now;mono=performance.now();
}
async function check(){
  guard();
  if(!v||dead)return;
  status();
  if(!navigator.onLine)return;
  try{
    const ver=await verify(v);
    say(!ver?"資料の配信停止中":ver!==v.data.revision?"端末と更新から新しい資料を確認できます。":"");
  }catch(e){
    if(["401","403","time"].includes(e.message)){
      await lock(true,true);
    }else say("再接続待ちです。圏外の期限内のみ利用できます。");
  }
}
function open(vault){
  v=vault;items={...v.state.items};
  touch();wall=last;mono=performance.now();
  const memory=new Map();
  window.bridge={data:v.data,user:v.user,touch,settings,go,write:say,key:()=>null,
    session:{setItem:(k,x)=>memory.set(k,x),getItem:k=>memory.get(k)??null},
    store:{getItem:k=>items[k]??null,setItem:(k,x)=>write(k,x),removeItem:k=>write(k,null)},
    commit:(k,x,remove)=>write(k,x,true,remove),flush,
    image:x=>typeof x==="string"&&/^data:image\/png;base64,[a-zA-Z0-9+/]{1,32000}={0,2}$/.test(x)};
  $("gate").hidden=true;$("bar").hidden=false;$("admin").hidden=v.user!=="manager";
  frame.hidden=false;frame.src=items[timer]?"/diary.html":"/nav.html";
  status();
  setInterval(guard,1000);setInterval(check,60000);
  // Some browsers miss an online event immediately after a cached reload.
  let wasOffline=!navigator.onLine;
  setTimeout(check,2500);
  setInterval(()=>{if(wasOffline&&navigator.onLine)check();wasOffline=!navigator.onLine;},2000);
  addEventListener("online",()=>{check();setTimeout(check,1200);});addEventListener("offline",status);
  for(const name of ["pointerdown","keydown"])addEventListener(name,touch,true);
  document.addEventListener("visibilitychange",()=>{
    guard();hiddenAt=document.hidden?Date.now():0;
    if(!hiddenAt)check();
  });
  addEventListener("beforeunload",e=>{if(!dead&&(v.pending||working()||dirty)){e.preventDefault();e.returnValue=true;}});
  addEventListener("pagehide",()=>{document.body.hidden=true;});
  addEventListener("pageshow",e=>{if(e.persisted)location.reload();});
}
$("entry").onsubmit=async e=>{
  e.preventDefault();if($("enter").disabled)return;
  $("enter").disabled=true;$("error").textContent="";
  const user=$("who").value;
  try{
    if(!navigator.locks)throw Error("unsupported");
    await navigator.locks.request("kinoko55",{ifAvailable:true},async held=>{
      if(!held)throw Error("tab");
      const code=$("code").value.trim();
      const vault=await openVault(user,$("pass").value,!!code);
      $("code").value=$("pass").value="";
      if(code){await retire();await authenticate(vault,code);}
      else{
        if(!valid(vault.state)){await vault.save({until:0});throw Error("time");}
        if(navigator.onLine){
          try{await verify(vault);}
          catch(e){
            if(["401","403","time"].includes(e.message)){await vault.save({until:0});throw e;}
            if(!(e instanceof TypeError)&&e.name!=="TimeoutError")throw e;
          }
        }
        await vault.save({});
      }
      if(!valid(vault.state))throw Error("time");
      open(vault);
      // Hold the browser-wide writer lock until this document is destroyed.
      await new Promise(()=>{});
    });
  }catch(e){
    $("code").value=$("pass").value="";$("enter").disabled=false;
    $("error").textContent=e.message==="tab"?"別のタブを閉じてください。":e.message==="time"?
      "期限または時計を確認し、オンラインで再認証してください。":"開けません。合言葉・登録状態・起動時のコード・保存容量を確認してください。";
  }
};
$("settings").onclick=settings;$("close").onclick=()=>panel.close();
panel.onclose=clearKeys;$("lock").onclick=()=>lock();$("logout").onclick=()=>lock(true);
function bind(button,work){
  button.onclick=async()=>{
    if(working()||dead)return;
    busy=true;button.disabled=true;message("確認しています…");
    try{await flush();await work();status();}
    catch{message("処理できません。登録状態・通信・ファイル・キー・空き容量をご確認ください。");}
    finally{busy=false;button.disabled=false;}
  };
}
bind($("update"),async()=>{
  const version=await verify(v);
  if(!version)return message("配信停止中です。");
  if(version===v.data.revision)return message("資料は最新です。");
  if(items[timer])return message("探索を保存してから更新してください。");
  const next=await material(v);
  if(next.revision!==version)throw Error("changed");
  await v.save({},next);location.reload();
});
bind($("list"),async()=>{
  const ds=await api("devices");$("devices").replaceChildren();
  ds.forEach(d=>{
    const b=document.createElement("button");
    b.textContent=(d.id===v.device?"この端末 ":"別の端末 ")+date(d.registered)+" 登録を解除";
    bind(b,async()=>{
      if(!confirm("この登録を解除しますか？この端末では解除後に記録を開けなくなります。バックアップを先に確認してください。"))return message("中止しました。");
      await api("revoke",{target:d.id});b.remove();message("登録を解除しました。");
      if(d.id===v.device)await lock(true,true);
    });
    $("devices").append(b);
  });message("登録 "+ds.length+" 台");
});
bind($("change"),async()=>{
  if($("next").value.length<16)return message("16文字以上を入力してください。");
  await verify(v);await v.save({},null,$("next").value);await lock(false,true);
});
for(const b of document.querySelectorAll("[data-release]"))bind(b,async()=>{
  await api("manage",{revision:Number(b.dataset.release)});message("試験配信を変更しました。");
});
async function audit(values){
  const child=frame.contentWindow;
  if(child.audit)return child.audit(values);
  // Same static validator for users on the map or list, with a read-only snapshot facade.
  const review=document.createElement("iframe");
  review.hidden=true;review.title="履歴検証";
  const loaded=new Promise(resolve=>review.onload=resolve);
  review.name="validator";review.src="/diary.html";document.body.append(review);
  try{await loaded;return await review.contentWindow.audit(values);}
  finally{review.remove();}
}
bind($("export"),async()=>{
  const frozen={...items},meta=await audit(frozen),time=Date.now();
  const result=await backup(v.user,{time,meta,items:frozen,model:v.data.model,data:v.data.version});
  const test=await unpack(v.user,result.key,JSON.parse(result.file));
  if(JSON.stringify(test.items)!==JSON.stringify(frozen))throw Error("verify");
  if(dead||!panel.open)return;
  const url=URL.createObjectURL(new Blob([result.file],{type:"application/octet-stream"}));
  $("keybox").hidden=false;$("recovery").type="password";$("recovery").value=result.key;
  Object.assign(document.createElement("a"),{href:url,download:"kinoko-55-"+crypto.randomUUID().slice(0,8)+".k55"}).click();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
  await v.save({copy:{time,...meta,serial:v.state.serial}});
  message("v1 · "+date(time)+"　履歴 "+meta.count+" 件。保存先を確認し、下の復旧キーを別の場所に控えてください。閉じると再表示できません。");
});
$("show").onclick=()=>{$("recovery").type=$("recovery").type==="password"?"text":"password";};
function branches(){
  $("branches").replaceChildren();
  v.state.branches.forEach(({time,items:saved},i)=>{
    const b=document.createElement("button");
    b.textContent="退避 "+date(time)+" ・ 履歴 "+JSON.parse(saved[log]||"[]").length+"件に戻す";
    bind(b,()=>restore({items:saved,time},i));$("branches").append(b);
  });
}
async function restore(bundle,index=-1){
  if(items[timer])return message("今の探索を先に保存してください。");
  const next=bundle.items,meta=await audit(next);
  if(bundle.meta&&JSON.stringify(meta)!==JSON.stringify(bundle.meta))throw Error("checksum");
  if(!confirm((bundle.time?date(bundle.time):"旧版の試験データ")+"　履歴 "+meta.count+"件・下書き "+meta.drafts+"件を復元しますか？現在の記録は別に退避し、結合しません。"))return message("中止しました。");
  const branches=v.state.branches.filter((_,n)=>n!==index);
  if(Object.keys(items).length)branches.push({time:Date.now(),items:{...items}});
  await v.save({items:next,branches,serial:(v.state.serial||0)+1,copy:null});
  if(JSON.stringify(await audit(v.state.items))!==JSON.stringify(meta))throw Error("readback");
  location.reload();
}
async function take(old){
  const f=$("file").files[0];if(!f||f.size>12000000)throw Error("file");
  const doc=JSON.parse(await f.text());
  try{
    if(old){
      if(!confirm("Ver.5.4の合成試験用平文JSONのみ読み込みます。元ファイルは残ります。"))return message("中止しました。");
      if(!frame.contentWindow.migrate)return message("探索日誌を開いてから移行してください。");
      return await restore({items:await frame.contentWindow.migrate(doc,items)});
    }
    const bundle=await unpack(v.user,$("restoreKey").value.trim(),doc);
    if(!bundle.meta||!bundle.time)throw Error("backup");
    await restore(bundle);
  }finally{$("restoreKey").value="";}
}
bind($("restore"),()=>take(false));bind($("old"),()=>take(true));
