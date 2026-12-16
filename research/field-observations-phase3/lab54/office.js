"use strict";
const at=id=>document.getElementById(id);
const line=(tag,txt)=>Object.assign(document.createElement(tag),{textContent:txt});
async function show(step){
  const area=at("tools");area.inert=true;
  try{
    const r=await fetch("/api/manage/"+step,step==="view"?{}:
      {method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});
    if(r.status===401||r.status===403)return location.replace("/");
    if(!r.ok)throw Error();
    const d=await r.json();
    at("state").textContent="提供中　合成資料 "+d.revision;
    at("origin").textContent="資料の基準日　"+d.sourceDate+"　｜　資料 1 → 2 の比較";
    at("stats").replaceChildren(...[["模擬観察件数",d.before+" → "+d.after],["対象種",d.species+" 種"],
      ["順位が変わる日",d.changed+" 日"],["候補数が変わる日",d.season+" 日"]].map(([label,num])=>{
        const div=document.createElement("div");div.append(line("span",label),line("b",num));return div;
      }));
    at("model").textContent=d.model+"　"+d.filter;
    at("log").replaceChildren(...d.history.map(text=>line("li",text)));
    at("prepare").disabled=d.revision!==1||d.pending;
    at("simulate").disabled=!d.pending;
    at("rollback").disabled=d.revision!==2;
    at("feedback").textContent=d.pending?"準備完了。試験版への切り替え後も端末で更新の操作が必要です。":
      "端末の資料は「端末と更新」から確認できます。";
  }catch{at("feedback").textContent="更新状態を確認できません。再接続して開き直してください。";return;}
  area.inert=false;
}
for(const b of at("tools").children)b.onclick=()=>show(b.id);
addEventListener("pageshow",e=>{if(e.persisted)location.reload();});
show("view");
