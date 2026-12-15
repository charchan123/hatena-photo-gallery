// Executed only inside the synthetic diary. Reuse the original chain and draft validators.
window.busy=()=>pending||actionsInProgress.size>0||!diaryReady;
window.audit=async items=>{
  const allowed=[KEY,DRAFT,EDIT_DRAFT,ACTIVE,"kinoko_field_favorites_v1"];
  if(!Object.keys(items).every(k=>allowed.includes(k)&&typeof items[k]==="string"))throw Error("fields");
  const log=await checked(JSON.parse(items[KEY]||"[]"));
  for(const k of [DRAFT,EDIT_DRAFT]){
    if(!items[k])continue;
    const d=JSON.parse(items[k]);
    if(!validDraftFile(d)||!!d.editing!==(k===EDIT_DRAFT)||
      d.savedForecast&&!log.some(r=>r.kind==="forecast"&&r.hash===d.savedForecast)||
      d.editing&&(!log.some(r=>r.kind==="visit"&&r.hash===d.editing)||log.some(r=>r.payload.replaces===d.editing)))
      throw Error("draft");
  }
  if(items[ACTIVE]){
    const a=JSON.parse(items[ACTIVE]);
    if(!keysAre(a,["id","start","end","lastSeen","clockSuspect"])||!validID(a.id)||!timestamp(a.start)||
      !timestamp(a.lastSeen)||a.end!==null&&!timestamp(a.end)||typeof a.clockSuspect!=="boolean")throw Error("timer");
  }
  return {count:log.length,head:log.at(-1)?.hash??null,drafts:Number(!!items[DRAFT])+Number(!!items[EDIT_DRAFT])};
};
window.migrate=async (old,previous)=>{
  if(keysAre(old,["schema","origin","appendLog"])&&old.schema===4&&old.origin===journalOrigin)
    return {[KEY]:JSON.stringify(await checked(old.appendLog))};
  if(keysAre(old,["schema","draft","hash"])&&old.schema===draftSchema&&validDraftFile(old.draft)&&
     old.hash===await digest({schema:old.schema,draft:old.draft}))
    return {...previous,[old.draft.editing?EDIT_DRAFT:DRAFT]:JSON.stringify(old.draft)};
  throw Error("legacy");
};
get("secure").onclick=()=>Lab.settings();
if(window.name!=="validator")dispatchEvent(new Event("lab:ready"));
