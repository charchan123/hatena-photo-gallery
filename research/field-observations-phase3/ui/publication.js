"use strict";

const form=document.getElementById("publication");
const keys=["prefecture","municipality","municipal_map","representative_photos","capture_metadata","diary","effort_statistics"];
const storageKey="kinoko_v41_publication_settings";
let initial;
try { initial=JSON.parse(localStorage.getItem(storageKey)); } catch {}
for (const key of keys) form.elements[key].checked=initial?.[key]===true;
for (const species of NAV_DATA.species) {
  const line=document.createElement("div");
  line.className="species-rule"; line.textContent=species.name;
  for (const [key,title] of [["season","季節情報を除外"],["region","地域情報を除外"]]) {
    const label=document.createElement("label"),input=document.createElement("input");
    input.type="checkbox";input.name=species.id+"-"+key;
    input.checked=initial?.species?.[species.id]?.[key]===false;
    label.append(input,document.createTextNode(" "+title));line.append(label);
  }
  document.getElementById("species-rules").append(line);
}
function setting() {
  const result=Object.fromEntries(keys.map(key=>[key,form.elements[key].checked]));
  result.municipal_map &&= result.municipality;
  result.species={};
  for (const {id} of NAV_DATA.species) {
    const omitted=Object.fromEntries(["season","region"].filter(key=>form.elements[id+"-"+key].checked).map(key=>[key,false]));
    if (Object.keys(omitted).length) result.species[id]=omitted;
  }
  return result;
}
form.addEventListener("change",()=>{
  form.elements.municipal_map.disabled=!form.elements.municipality.checked;
  try { localStorage.setItem(storageKey,JSON.stringify(setting())); } catch {}
});
form.elements.municipal_map.disabled=!form.elements.municipality.checked;
document.getElementById("export-settings").addEventListener("click",()=>{
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([JSON.stringify(setting(),null,2)],{type:"application/json"}));
  link.download="publication-settings.json";link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  document.getElementById("settings-status").textContent="設定ファイルを書き出しました。";
});
