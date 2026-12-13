"use strict";
// A second *local* replica, never a network transport. No mutation of diary chains.
(() => {
  const status=get("replica-status"), key="replica", archive="replica-trash";
  const say=text=>{status.textContent=text;};
  const keyOf=rows=>rows.at(-1)?.hash??"empty";
  function load(k){
    return JSON.parse(Lab.store.getItem(k)||"[]");
  }
  function save(k,branches){
    const value=JSON.stringify(branches);
    Lab.store.setItem(k,value);
    if(Lab.store.getItem(k)!==value)throw Error("storage");
  }
  const prefix=(a,b)=>a.length<=b.length && a.every((row,i)=>row.hash===b[i].hash);
  async function join(chains,rows){
    await checked(rows);
    for(const c of chains)await checked(c);
    if(chains.some(c=>prefix(rows,c)))return chains;
    return [...chains.filter(c=>!prefix(c,rows)),rows];
  }
  async function mirror(){
    if(!Lab.store.getItem("mirror-enabled"))return say("未同期 · 日誌は端末内だけにあります。");
    if(!navigator.onLine||getOffline())return say("未同期 · 接続復帰時に端末内で再試行します。");
    say("模擬同期中…");
    try{
      await lock(async()=>{
        const local=await read();
        const branches=await join(load(key),local);
        save(key,branches);
        if(branches.length>1)return say("競合 · 両方の履歴を保持しました。別々に書き出して差分を確認し、必要な内容を追記してください。");
        if(branches.length && keyOf(branches[0])!==keyOf(local))
          return say("端末内の複製が先行しています。書き出した履歴を確認して取り込んでください。");
        say("模擬同期済み · "+local.length+"件。別の端末には送信していません。");
      });
    }catch{say("模擬同期失敗 · 履歴と空き容量を確認して再試行してください。");}
  }
  const getOffline=()=>get("signal").hasAttribute("data-off");
  get("replicate").onclick=()=>{
    try{Lab.store.setItem("mirror-enabled","yes");mirror();}
    catch{say("保存領域を利用できません。");}
  };
  get("branch-export").onclick=async()=>{
    try{
      const branches=load(key);
      if(!branches.length)return say("複製はありません。");
      for(const rows of branches)await checked(rows);
      const area=get("branches");area.replaceChildren();
      branches.forEach((rows,index)=>{
        const b=node("button","履歴 "+(index+1)+" を書き出す（"+rows.length+"件）");
        b.onclick=()=>{
          const url=URL.createObjectURL(new Blob([JSON.stringify({schema:4,origin:journalOrigin,appendLog:rows})],{type:"application/json"}));
          Object.assign(node("a",""),{href:url,download:"lab54-"+(index+1)+".json"}).click();
          setTimeout(()=>URL.revokeObjectURL(url),2000);
        };
        area.append(b);
      });
    }catch{say("履歴の整合性を確認できません。");}
  };
  for(const endpoint of ["start","end"]){
    get("erase-"+endpoint).onclick=()=>{
      gpsGeneration++;
      for(const item of mockEndpoints.values())delete item[endpoint];
      get("gps-result").textContent=(endpoint==="start"?"開始":"終了")+"の模擬記録を削除しました。";
    };
  }
  // Tombstones are stored separately so original digests and old backups stay valid.
  get("hide-replica").onclick=async()=>{
    if(!confirm("端末内の複製のみ退避します。元の日誌は保持されます。"))return;
    try{
      await lock(async()=>{
        let trash=load(archive);
        for(const rows of load(key))trash=await join(trash,rows);
        save(archive,trash);Lab.store.removeItem("mirror-enabled");Lab.store.removeItem(key);
        get("branches").replaceChildren();say("複製を退避しました。");
      });
    }catch{say("退避できませんでした。");}
  };
  get("restore-replica").onclick=async()=>{
    try{
      await lock(async()=>{
        let restored=load(key);
        for(const rows of load(archive))restored=await join(restored,rows);
        save(key,restored);Lab.store.removeItem(archive);
        say("複製の復元を確認しました。原本は変更していません。");
      });
    }catch{say("復元できませんでした。");}
  };
  for(const type of ["online","offline","lab:connection","lab:saved"])
    addEventListener(type,mirror);
  mirror();
})();
