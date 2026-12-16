"use strict";
(async()=>{
  const el=id=>document.getElementById(id);
  const entry=el("entry-note"), msg=el("updates"), key="lab54.active";
  let registration, current, pendingPack, locked=false, checking=false, reachable=true;
  let noticeTimer;
  document.addEventListener("click",()=>{el("notice").hidden=true;},true);
  const write=text=>{
    clearTimeout(noticeTimer);
    noticeTimer=setTimeout(()=>{el("notice").hidden=true;},6000);
    el("notice").hidden=false;
    el("notice").textContent=text;
  };
  const digest=async body=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",
    new TextEncoder().encode(body))),b=>b.toString(16).padStart(2,"0")).join("");
  async function api(path,body){
    const r=await fetch("/api/"+path,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(5000),
      ...(body?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}:{})});
    if(!r.ok)throw Error(String(r.status));
    return r;
  }
  const scoped=(storage,prefix)=>({
    getItem:k=>storage.getItem(prefix+k),
    setItem:(k,v)=>storage.setItem(prefix+k,v),
    removeItem:k=>storage.removeItem(prefix+k)
  });
  function openDB(){
    return new Promise((resolve,reject)=>{
      const r=indexedDB.open("lab54",1);
      r.onupgradeneeded=()=>r.result.createObjectStore("packs");
      r.onerror=()=>reject(r.error);
      r.onsuccess=()=>resolve(r.result);
    });
  }
  async function pack(action,value){
    const db=await openDB();
    return new Promise((resolve,reject)=>{
      const tx=db.transaction("packs",action==="get"?"readonly":"readwrite");
      const table=tx.objectStore("packs");
      const req=action==="put"?table.put(value,"current"):table[action]("current");
      tx.oncomplete=()=>resolve(req.result);
      tx.onabort=()=>reject(tx.error);
      db.close();
    });
  }
  const valid=p=>p && p.expires>Date.now() && p.issued<=Date.now()+60000 &&
    p.expires-p.issued<=43200000 && ["family","manager","guest"].includes(p.user);
  async function verify(p){
    if(!valid(p)||await digest(p.body)!==p.version)throw Error("pack");
    const d=JSON.parse(p.body);
    if(d.source!=="lab54"||d.account!==p.user||d.revision!==p.revision||
       d.filterVersion!=="season-week-v1"||Object.keys(d.daily.all).length!==366)throw Error("pack");
    return Object.assign(d,{version:p.version});
  }
  async function download(s){
    const p={...s,issued:Date.now(),body:await (await api("data/"+s.user)).text()};
    await verify(p);
    return p;
  }
  function active(){
    const timer=Lab.store.getItem("kinoko_real_v5_running");
    return !!timer;
  }
  async function lock(reason){
    if(locked)return;
    locked=true;
    document.body.hidden=true;
    localStorage.removeItem(key);
    try{await pack("delete");}catch{}
    if(reason==="bye" && navigator.onLine)try{await renew();}catch{}
    history.replaceState(null,"","/index.html#"+reason);
    location.reload();
  }
  const matches=p=>localStorage.getItem(key)===p.user+"."+p.expires;
  const signal=()=>{
    el("signal").textContent=navigator.onLine&&reachable?"オンライン":"オフライン";
    el("signal").toggleAttribute("data-off",!navigator.onLine||!reachable);
  };
  async function check(){
    if(locked||checking||!current)return;
    if(!valid(current)||!matches(current))return lock("expired");
    signal();
    if(!navigator.onLine){
      msg.textContent="端末に保存した資料を利用中です。図鑑は通信が戻ってから開けます。";return;
    }
    checking=true;
    try{
      const s=await (await api("state")).json();
      reachable=true;signal();dispatchEvent(new Event("lab:connection"));
      if(s.user!==current.user||s.expires!==current.expires)return lock("expired");
      pendingPack=null;
      el("apply-pack").hidden=true;
      if(s.version!==current.version){
        pendingPack=await download(s);
        msg.textContent="更新できる資料があります。探索を保存してから切り替えてください。";
        el("apply-pack").hidden=false;
      }else msg.textContent="資料は確認済みです。";
      if(registration){
        registration.update().catch(()=>{});
        if(registration.waiting)msg.textContent+=" アプリの更新は全画面を閉じた後に反映されます。";
      }
    }catch(e){
      if(["401","403"].includes(e.message))return lock("expired");
      reachable=false;signal();
      msg.textContent="通信または検証に失敗しました。保存済みの資料を使います。";
    }finally{checking=false;}
  }
  el("apply-pack").onclick=async()=>{
    if(!pendingPack||locked||checking)return;
    if(active()||location.pathname==="/diary.html"){
      msg.textContent="日誌を保存してから発生ナビで更新してください。";return;
    }
    try{
      const p=pendingPack;
      await verify(p);
      const s=await (await api("state")).json();
      if(s.user!==current.user||s.expires!==current.expires)return lock("expired");
      if(locked||!matches(p)||s.version!==p.version||active())throw Error("changed");
      await pack("put",p); // IndexedDB commits all data or none
      location.reload();
    }catch(e){
      if(["401","403"].includes(e.message))return lock("expired");
      msg.textContent="更新を完了できません。空き容量と通信を確認してください。旧版を保持しています。";
    }
  };
  el("refresh-pack").onclick=check;
  el("leave").onclick=async()=>{
    if(!confirm("この端末の候補資料を削除します。日誌と下書きは残ります。ログアウトしますか？"))return;
    localStorage.setItem("lab54.revoke","1");

    await lock("bye");
  };
  let revoking;
  function renew(){
    if(localStorage.getItem("lab54.revoke")&&!localStorage.getItem(key))
      return revoking??=api("logout",{}).then(()=>localStorage.removeItem("lab54.revoke")).finally(()=>{revoking=null;});
  }
  el("enter").onsubmit=async e=>{
    e.preventDefault();
    const btn=e.target.querySelector("button");
    btn.disabled=true;
    try{
      await renew();
      const user=el("profile").value;
      await api("login",{user,code:el("code").value});
      el("code").value="";
      const s=await (await api("state")).json();
      if(s.user!==user)throw Error("user");
      const p=await download(s);
      await pack("put",p);
      localStorage.setItem(key,p.user+"."+p.expires);
      history.replaceState(null,"","/index.html");
      location.reload();
    }catch(e){
      entry.textContent=e.message==="401"?"利用者とコードを確認してください。":"準備できません。サーバーと空き容量を確認してください。";
    }finally{btn.disabled=false;}
  };
  function script(name){
    return new Promise((resolve,reject)=>{
      const s=document.createElement("script");
      s.src="/"+name+".js";s.onload=resolve;s.onerror=reject;document.head.append(s);
    });
  }
  try{
    if("serviceWorker" in navigator){
      registration=await navigator.serviceWorker.register("/sw.js",{updateViaCache:"none"}).catch(()=>null);
      navigator.serviceWorker.ready.then(r=>{registration=r;el("revision").dataset.ready="yes";el("shell-state").textContent="オフライン起動の準備ができました。";});
    }
    if(!localStorage.getItem(key)){
      // Retry cleanup if a previous session ended during an IndexedDB write.
      try{await pack("delete");}catch{}
      const retry=()=>{if(navigator.onLine)renew()?.catch(()=>{});};
      addEventListener("online",retry);
      if(localStorage.getItem("lab54.revoke")){
        retry();
        const id=setInterval(()=>{
          if(!localStorage.getItem("lab54.revoke"))clearInterval(id);
          else retry();
        },2500);
      }
      el("enter").hidden=false;
      if(location.hash==="#expired")entry.textContent="利用期限が切れました。再度ログインしてください。";
      if(location.hash==="#bye")entry.textContent="ログアウトしました。日誌はこの端末に残ります。";
      return;
    }
    current=await pack("get");
    if(!valid(current)||!matches(current))return lock("expired");
    globalThis.NAV_DATA=await verify(current);
    await check();
    if(locked||!matches(current))return;
    const prefix="lab54."+current.user+".";
    globalThis.Lab={image:v=>typeof v==="string"&&/^data:image\/png;base64,[a-zA-Z0-9+/]{1,32000}={0,2}$/.test(v),
      user:current.user,store:scoped(localStorage,prefix),session:scoped(sessionStorage,prefix),
      key:k=>k?.startsWith(prefix)?k.slice(prefix.length):null,api,write};
    globalThis.NAV_REPRESENTATIVE_PHOTOS=Object.freeze(NAV_DATA.sampleImage);
    el("owner").textContent=({family:"家族 A",guest:"家族 B",manager:"管理者"})[current.user]+
      "　端末利用期限 "+new Date(current.expires).toLocaleString("ja-JP",{timeZone:"Asia/Tokyo"})+" JST";
    el("revision").textContent="合成資料 "+current.revision;
    el("manage").hidden=current.user!=="manager";
    el("manage").onclick=()=>{if(navigator.onLine&&reachable)location.assign("/api/manage/office.html");
      else write("管理画面は接続中のみ開けます。");};
    el("access").hidden=true;
    el("labbar").hidden=false;
    document.body.append(el("content").content);
    addEventListener("storage",e=>{
      if((!e.key||e.key===key)&&!matches(current)){document.body.hidden=true;location.reload();}
    });
    addEventListener("offline",signal);
    addEventListener("online",check);
    addEventListener("pageshow",e=>{if(e.persisted)location.reload();});
    document.addEventListener("visibilitychange",()=>{if(!document.hidden)check();});
    setInterval(check,60000);
    setTimeout(()=>lock("expired"),Math.max(0,current.expires-Date.now()));
    document.addEventListener("click",e=>{
      const a=e.target.closest("a[href]");
      if(a&&a.origin!==location.origin&&(!navigator.onLine||!reachable)){
        e.preventDefault();write("図鑑などの外部ページは通信が戻ってから開けます。");
      }
    },true);
    const diary=location.pathname==="/diary.html";
    for(const name of ["boundaries","model","live",...(diary?["diary","diary-observations","diary-records","replica"]:
      ["prefecture-outlines","favorites","app"])])await script(name);
    dispatchEvent(new Event("lab:ready"));
  }catch(e){
    if(current && !locked && !el("access").hidden)return lock("expired");
    entry.textContent="起動できません。ブラウザの保存設定を確認し、再接続してください。";
    write(entry.textContent);
  }
})();
