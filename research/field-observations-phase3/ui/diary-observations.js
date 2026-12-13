"use strict";

const LEGACY_DRAFT = real?"kinoko_real_v5_unused":"kinoko_diary_v41_draft";
const DRAFT = real?"kinoko_real_v5_new":"kinoko_diary_v42_new";
const EDIT_DRAFT = real?"kinoko_real_v5_edit":"kinoko_diary_v42_edit";
let submission = null;
let pendingReviews = new Set();
const stateLabels = {unchecked:"未確認",searched:"未発見",found:"発見"};
const sourceLabels = {...(real?{both:"国内標本と図鑑",research:"図鑑未掲載・研究用"}:{}),blog:"ブログの観察記録",external:"外部標本の参考",literature:"文献の参考"};
let linkedForecast = null;
let savedForecast = null;
let reviewRows = [];
let blogPayload;
let draftTouched=false;

function validLinkedForecast(p,base) {
  if (real) {
    const rank={normal:0,reference:0};
    const extended=holds(p||{},"filterVersion");
    return keysAre(p,[...base,"model","dataVersion","scope","candidates","generatedAt","retrospective",
      ...(extended?["filterVersion","visible","level","lane"]:[])]) &&
      (!extended || (p.filterVersion==="season-week-v1" &&
        ["past","highlight","season","all"].includes(p.level) && ["normal","reference"].includes(p.lane) &&
        Array.isArray(p.visible) && Array.isArray(p.candidates) && new Set(p.visible).size===p.visible.length &&
        p.visible.every(k=>p.candidates.some(c=>c?.species===k && c.lane===p.lane)))) &&
      typeof p.retrospective==="boolean" && p.model==="B-DE-F/5.0" &&
      /^[a-f0-9]{64}$/.test(p.dataVersion) && Number.isFinite(Date.parse(p.generatedAt)) &&
      /^(all|19|22|19[0-9]{3}|22[0-9]{3})$/.test(p.scope) &&
      p.area===(p.scope.startsWith("19")?"yamanashi":p.scope.startsWith("22")?"shizuoka":"other") &&
      Array.isArray(p.candidates) && p.candidates.length>0 && p.candidates.length<=150 &&
      new Set(p.candidates.map(r=>r?.species)).size===p.candidates.length &&
      p.candidates.every(r=>keysAre(r,["species","name","lane","source","rank"]) &&
        roster.has(r.species) && typeof r.name==="string" && r.name.length>0 && r.name.length<100 &&
        holds(sourceLabels,r.source) && r.lane===(r.source==="blog"?"normal":"reference") && r.rank===++rank[r.lane]);
  }
  return keysAre(p,[...base,"model","dataVersion","scope","candidates"]) && p.dataVersion==="synthetic-v41" &&
    ["seasonal-fixture-v41","retrospective-fixture-v42"].includes(p.model) &&
    /^(all|\d{2}|\d{5})$/.test(p.scope) && Array.isArray(p.candidates) && p.candidates.length <= roster.size &&
    new Set(p.candidates.map(row=>row?.species)).size===p.candidates.length &&
    p.candidates.every((row,index) => keysAre(row,["species","lane","rank","source"]) && roster.has(row.species) &&
      holds(sourceLabels,row.source) && row.lane===(row.source==="blog" ? "normal" : "reference") &&
      row.rank===p.candidates.slice(0,index+1).filter(other=>other?.lane===row.lane).length);
}

function validReviewRows(rows) {
  return Array.isArray(rows) && rows.length <= 150 && rows.every(row=>
    keysAre(row,["id","name","memo","state","source","identified"]) &&
    typeof row.memo==="string" && row.memo.length<=200 && typeof row.identified==="boolean" &&
    (row.id ? roster.has(row.id) && row.name===null && holds(sourceLabels,row.source) && holds(stateLabels,row.state) :
      row.id===null && typeof row.name==="string" && row.name.length<=60 && row.source===null && row.state==="found")) &&
    new Set(rows.filter(row=>row.id).map(row=>row.id)).size===rows.filter(row=>row.id).length;
}
function conflictingRows(details, observed) {
  return (details?.rows ?? []).filter(row=>row.id && (row.state==="found")!==observed.includes(row.id));
}
function validDiaryDetails(details, observed) {
  const modern=holds(details || {},"submission");
  return keysAre(details,["forecast","rows",...(modern ? ["submission"] : [])]) &&
    (!modern || validID(details.submission)) && (details.forecast===null || stringID(details.forecast)) &&
    validReviewRows(details.rows) && details.rows.every(row=>row.id || row.name.trim()) &&
    (!modern || !conflictingRows(details,observed).length);
}
function fromNavigation() {
  try {
    const incoming = new URLSearchParams(location.hash.slice(1));
    if (real) {
      const frame=LiveFeed.handoff(incoming);
      return frame && isoDate(frame.date) && validLinkedForecast(frame,["date","area"]) ? frame : null;
    }
    const date=incoming.get("date"), scope=incoming.get("scope");
    const rows=JSON.parse(incoming.get("candidates"));
    if (!isoDate(date) || !/^(all|\d{2}|\d{5})$/.test(scope) || !Array.isArray(rows)) return null;
    const tallies={normal:0,reference:0};
    const candidates=rows.map(({species,source})=>{
      const lane=source==="blog" ? "normal" : "reference";
      return {species,source,lane,rank:++tallies[lane]};
    });
    const area=scope.startsWith("19") ? "yamanashi" : scope.startsWith("22") ? "shizuoka" : "other";
    const item={date,area,scope,model:incoming.get("retrospective")==="yes" ? "retrospective-fixture-v42" : "seasonal-fixture-v41",dataVersion:"synthetic-v41",candidates};
    return validLinkedForecast(item,["date","area"]) ? item : null;
  } catch { return null; }
}
function rowsFor(candidates) {
  return candidates.map(c=>({id:c.species,name:null,memo:"",state:"unchecked",source:c.source,identified:true}));
}
function draftFields() {
  return Object.fromEntries(["date","area","startTime","endDate","endTime","minutes","viewed","result","habitat"]
    .map(key=>[key,fields[key].value]));
}
function draftSnapshot() {
  return {fields:draftFields(),photo:fields.photo.checked,legacy:new FormData(form).getAll("species"),
    linkedForecast,savedForecast,reviewRows,touched:draftTouched,editing:editing?.hash??null,
    submission,pending:[...pendingReviews]};
}
function readDraft(key) {
  try { return JSON.parse(localStorage.getItem(key)); }
  catch { return null; }
}
function draftStatus(state,extra="") {
  const label=get("draft-status");
  label.dataset.state=state;
  label.textContent=({empty:"未入力",saved:"下書き保存済み",error:"下書きを保存できませんでした。"}[state])+extra;
}
function persistDiaryDraft() {
  try {
    const key=editing ? EDIT_DRAFT : DRAFT;
    const draft=draftSnapshot(),encoded=JSON.stringify(draft);
    localStorage.setItem(key,encoded);
    if (localStorage.getItem(key)!==encoded) throw Error("write verification");
    draftStatus(editing || active || draftHasWork(draft) ? "saved" : "empty");
    return true;
  } catch (error) {
    draftStatus("error",storageMessage(error)+" バックアップ管理から書き出せます。");
    return false;
  }
}
function draftHasWork(draft) {
  return Boolean(draft && (draft.touched || draft.savedForecast || draft.submission ||
    draft.reviewRows?.some(row=>row.memo || !row.id || row.state!=="unchecked")));
}
function applyDraft(draft) {
  draftTouched=draft.touched===true;
  linkedForecast=draft.linkedForecast && validLinkedForecast(draft.linkedForecast,["date","area"]) ? draft.linkedForecast : null;
  savedForecast=stringID(draft.savedForecast) ? draft.savedForecast : null;
  submission=validID(draft.submission) ? draft.submission : null;
  pendingReviews=new Set(Array.isArray(draft.pending) ? draft.pending.filter(id=>roster.has(id)) : []);
  for (const key of Object.keys(draftFields())) {
    const old=draft.fields?.[key];
    if (typeof old==="string") fields[key].value=old;
  }
  fields.photo.checked=draft.photo===true;
  for (const control of fields.species) control.checked=Array.isArray(draft.legacy)&&draft.legacy.includes(control.value);
  reviewRows=validReviewRows(draft.reviewRows) ? draft.reviewRows : rowsFor(linkedForecast?.candidates ?? []);
}
function applyNavigation(incoming) {
  linkedForecast=incoming;
  fields.date.value=incoming.date;
  fields.area.value=incoming.area;
  reviewRows=rowsFor(incoming.visible ? incoming.candidates.filter(c=>incoming.visible.includes(c.species)) : incoming.candidates);
}
function initializeDiary(log) {
  const legacy=real ? null : readDraft(LEGACY_DRAFT);
  if (legacy) {
    const key=legacy.editing ? EDIT_DRAFT : DRAFT;
    try {
      if (!localStorage.getItem(key)) localStorage.setItem(key,JSON.stringify(legacy));
      localStorage.removeItem(LEGACY_DRAFT);
    } catch {}
  }
  const incoming=fromNavigation();
  const migrated=readDraft(DRAFT) ?? (legacy && !legacy.editing ? legacy : null);
  const completed=migrated?.submission && log.some(row=>row.kind==="visit" && row.payload.details?.submission===migrated.submission);
  if (migrated && !completed && (!incoming || active || draftHasWork(migrated) ||
      JSON.stringify(incoming)===JSON.stringify(migrated.linkedForecast))) {
    applyDraft(migrated);
    draftStatus(active || draftHasWork(migrated) ? "saved" : "empty");
  } else if (incoming) applyNavigation(incoming);
  if (completed) clearStoredDraft(DRAFT);
  renderReview();
  updateDiaryMode();
}
function reviewDetails() {
  return {forecast:savedForecast,rows:reviewRows.filter(row=>row.id || row.name.trim()).map(row=>({...row})),submission};
}
function clearStoredDraft(key) {
  try { localStorage.removeItem(key); } catch {}
}
function clearReview() {
  linkedForecast=null; savedForecast=null; reviewRows=[]; draftTouched=false; submission=null; pendingReviews.clear();
  renderReview();
}
function updateDiaryMode() {
  get("entry-h").textContent=editing ? "保存済み記録を編集中" : "新しい探索記録";
  get("edit-target").textContent=editing ? editing.payload.date+" ・ "+areas[editing.payload.area]+" の記録" : "";
  for (const id of ["cancel-edit","cancel-bottom","cancel-help"]) get(id).hidden=!editing;
  get("resume-edit").hidden=Boolean(editing || active || !readDraft(EDIT_DRAFT)?.editing);
}
function returnToNewDraft() {
  resetForm();
  initializeDiary([]);
}
get("resume-edit").addEventListener("click",()=>action(get("resume-edit"),async()=>{
  const draft=readDraft(EDIT_DRAFT);
  const rows=await read();
  const prior=rows.find(row=>row.kind==="visit" && row.hash===draft?.editing);
  if (!prior || rows.some(row=>row.payload.replaces===prior.hash)) {
    tell("編集対象が見つからないか、すでに修正されています。履歴を確認してください。"); return;
  }
  if (!edit(prior,true)) return;
  applyDraft(draft);
  draftStatus("saved");
  if (!Array.isArray(draft.pending)) pendingReviews=new Set(conflictingRows(prior.payload.details,prior.payload.species).map(row=>row.id));
  renderReview();
}));
function restoreReview(payload) {
  linkedForecast=null;
  savedForecast=payload.details?.forecast ?? null;
  reviewRows=(payload.details?.rows ?? []).map(row=>({...row}));
  pendingReviews=new Set(conflictingRows(payload.details,payload.species).map(row=>row.id));
  renderReview();
}
function labelled(title,input) {
  const label=node("label",title);
  label.className="field"; label.append(input);
  return label;
}
function renderReview() {
  get("reload-candidates").hidden=!fromNavigation() || Boolean(active) || Boolean(editing);
  const container=get("candidate-entries");
  container.replaceChildren();
  get("legacy-species").hidden=real || Boolean(linkedForecast || reviewRows.some(row=>row.id));
  get("linked-scope").textContent=linkedForecast
    ? linkedForecast.date+"の週の試験用データ。"+(linkedForecast.model==="retrospective-fixture-v42" ? "事後入力用。事前予測の評価対象外です。" : "実際の観察記録には集計されません。")
    : "単独で開くと架空の種で試せます。発生ナビから開くと選択週の合成候補を引き継ぎます。";
  if (real) get("linked-scope").textContent=linkedForecast ?
    linkedForecast.date+" を含む週・"+(linkedForecast.scope==="all"?"全地域":NAV_BOUNDARIES.find(x=>x.id===linkedForecast.scope)?.name || areas[linkedForecast.area])+
    (linkedForecast.retrospective?"・過去実績（評価対象外）":"・表示中の候補と全順位を保存") :
    editing?"保存した記録を編集中です。":"資料のある週を発生ナビで選ぶと候補を引き継ぎます。";
  for (const row of reviewRows) {
    const wrapper=node("fieldset",""); wrapper.className="entry-fields";
    const kind=roster.get(row.id);
    if (kind) {
      const snapshot=linkedForecast?.candidates.find(c=>c.species===kind.id);
      const heading=node(kind.guide?"a":"div","");
      heading.className="entry-heading";
      if (kind.guide) {
        heading.href="https://charchan123.github.io/hatena-photo-gallery/"+encodeURIComponent(kind.name)+".html";
        heading.target="_blank"; heading.rel="noopener noreferrer";
      }
      const photo=node("span","写真なし");
      photo.className="no-photo";
      const path=NAV_REPRESENTATIVE_PHOTOS[row.id];
      if (path && /^representative-photos\/[a-z0-9-]+\.jpg$/.test(path)) {
        const image=node("img","");
        image.alt=""; image.src=path;
        image.addEventListener("error",()=>image.replaceWith(photo),{once:true});
        heading.append(image);
      } else heading.append(photo);
      heading.append(document.createTextNode(kind.name));
      wrapper.append(heading,node("small",(real && snapshot && !linkedForecast.retrospective?snapshot.rank+"位 · ":"")+sourceLabels[row.source]+(kind.photographed===false ? "・未撮影" : "")));
      const controls=node("div",""); controls.className="state-options";
      controls.setAttribute("role","group"); controls.setAttribute("aria-label",kind.name+"の確認結果");
      const warning=node("p","旧版の記録に食い違いがあります。状態を確認してください。");
      warning.className="needs-review";warning.hidden=!pendingReviews.has(row.id);
      for (const [value,label] of Object.entries(stateLabels)) {
        const button=node("button",label); button.type="button"; button.dataset.state=value;
        button.setAttribute("aria-pressed",String(!pendingReviews.has(row.id) && row.state===value));
        button.addEventListener("click",()=>{
          row.state=value; pendingReviews.delete(row.id); warning.hidden=true;
          for (const item of controls.children) item.setAttribute("aria-pressed",String(item===button));
          persistDiaryDraft();
        });
        controls.append(button);
      }
      wrapper.append(controls,warning);
    } else {
      wrapper.classList.add("extra");
      wrapper.append(node("legend","候補外のキノコ "+(reviewRows.filter(item=>!item.id).indexOf(row)+1)));
      const name=node("input",""); name.type="text"; name.maxLength=60; name.value=row.name;
      name.addEventListener("input",()=>{row.name=name.value;persistDiaryDraft();});
      const known=node("input",""); known.type="checkbox"; known.checked=row.identified;
      known.addEventListener("change",()=>{row.identified=known.checked;persistDiaryDraft();});
      const label=node("label",""); label.append(known,document.createTextNode(" 名前を確認した（個人メモ）"));
      wrapper.append(labelled("候補外の発見（仮名可）",name),label);
    }
    const memo=node("input",""); memo.type="text"; memo.maxLength=200; memo.value=row.memo;
    memo.addEventListener("input",()=>{row.memo=memo.value;persistDiaryDraft();});
    wrapper.append(labelled("一言メモ（任意）",memo));
    if (!row.id) {
      const remove=node("button","このキノコを削除"); remove.type="button"; remove.className="secondary";
      remove.addEventListener("click",()=>{
        if ((row.name.trim() || row.memo.trim()) && !confirm("このキノコの名前とメモを削除しますか？")) return;
        reviewRows=reviewRows.filter(item=>item!==row);renderReview();persistDiaryDraft();
      });
      wrapper.append(remove);
    }
    container.append(wrapper);
  }
}
get("add-found").addEventListener("click",()=>{
  if (reviewRows.length>=150) return;
  reviewRows.push({id:null,name:"",memo:"",state:"found",source:null,identified:false});
  renderReview(); persistDiaryDraft();
  get("candidate-entries").lastElementChild.querySelector("input").focus();
});
form.addEventListener("input",()=>{draftTouched=true;persistDiaryDraft();});
get("reload-candidates").addEventListener("click",()=>{
  const incoming=fromNavigation();
  if (!incoming || active || editing || !confirm("開き直した週の候補で、未保存の入力欄を作り直しますか？")) return;
  resetForm();
  applyNavigation(incoming);
  renderReview();persistDiaryDraft();
});

function blogText(p, includeMemos) {
  const rows=p.details?.rows ?? [];
  const represented=new Set(rows.map(row=>row.id));
  const old=p.species.filter(id=>!represented.has(id)).map(id=>({id,state:"found",identified:true}));
  const items=[...rows,...old];
  const date=new Intl.DateTimeFormat("ja-JP",{dateStyle:"long",timeZone:"Asia/Tokyo"}).format(new Date(p.date+"T12:00:00+09:00"));
  const output=[date+(p.area==="other" ? "" : "　"+areas[p.area]),"探索時間　"+durationLabel(p)];
  if (p.startedAt) output.push("開始　"+dayText(p.startedAt)+" "+formatTime.format(new Date(p.startedAt)),
    "終了　"+dayText(p.endedAt)+" "+formatTime.format(new Date(p.endedAt)));
  const {found,unknown}=visitCounts(p);
  output.push("発見種数　"+found+"種"+(unknown ? "（別途、未同定"+unknown+"件）" : ""));
  for (const [title,test] of [
    ["発見したキノコ",r=>r.id && r.state==="found"],
    ["未発見のキノコ",r=>r.state==="searched"],
    ["候補外で発見したキノコ",r=>!r.id && r.identified],
    ["未同定のキノコ（候補外）",r=>!r.id && !r.identified],
    ["未確認のキノコのメモ",r=>r.state==="unchecked" && includeMemos && r.memo]
  ]) {
    const group=items.filter(test);
    if (!group.length) continue;
    output.push("","【"+title+"】",...group.map(r=>(r.id ? species[r.id] : includeMemos ? r.name : "手入力の名称を省略")+
      (includeMemos && r.memo ? "　"+r.memo : "")));
  }
  return output.join("\n");
}
function openBlog(payload) {
  if (conflictingRows(payload.details,payload.species).length) { tell("旧版の確認結果に食い違いがあります。修正してから開いてください。"); return; }
  blogPayload=payload;
  get("copy-memos").checked=false;
  get("copy-status").textContent="";
  get("blog-copy-text").value=blogText(payload,false);
  get("blog-dialog").showModal();
}
get("copy-memos").addEventListener("change",ev=>{get("blog-copy-text").value=blogText(blogPayload,ev.target.checked);});
get("close-blog").addEventListener("click",()=>get("blog-dialog").close());
get("copy-blog").addEventListener("click",async()=>{
  const area=get("blog-copy-text");
  try {
    try { await navigator.clipboard.writeText(area.value); }
    catch { area.focus(); area.select(); if (!document.execCommand("copy")) throw Error("copy"); }
    get("copy-status").textContent="確認したテキストをコピーしました。";
  } catch { area.focus();area.select();get("copy-status").textContent="選択したテキストを手動でコピーしてください。"; }
});

function validDraftFile(draft) {
  return keysAre(draft,["fields","photo","legacy","linkedForecast","savedForecast","reviewRows","touched","editing","submission","pending"]) &&
    keysAre(draft.fields,Object.keys(draftFields())) &&
    Object.values(draft.fields).every(value=>typeof value==="string" && value.length<=40) &&
    typeof draft.photo==="boolean" && typeof draft.touched==="boolean" && validReviewRows(draft.reviewRows) &&
    (draft.linkedForecast===null || (isoDate(draft.linkedForecast.date) && holds(areas,draft.linkedForecast.area) &&
      validLinkedForecast(draft.linkedForecast,["date","area"]))) &&
    (draft.savedForecast===null || stringID(draft.savedForecast)) && (draft.editing===null || stringID(draft.editing)) &&
    (draft.submission===null || validID(draft.submission)) && Array.isArray(draft.pending) &&
    draft.pending.length<=roster.size && draft.pending.every(id=>roster.has(id)) &&
    Array.isArray(draft.legacy) && draft.legacy.length<=(real?0:3) && draft.legacy.every(id=>["demo_01","demo_02","demo_03"].includes(id));
}
get("export-draft").addEventListener("click",()=>action(get("export-draft"),async()=>{
  const draft=draftSnapshot();
  const unsigned={schema:draftSchema,draft};
  const blob=new Blob([JSON.stringify({...unsigned,hash:await digest(unsigned)},null,2)],{type:"application/json"});
  const url=URL.createObjectURL(blob);
  Object.assign(document.createElement("a"),{href:url,download:"kinoko-diary-draft-v"+journalVersion+"-"+now().replaceAll(":","-")+".json"}).click();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
}));
get("import-draft").addEventListener("change",async event=>{
  const input=event.currentTarget, file=input.files[0];
  if (!file) return;
  try {
    if (active || editing) { tell("下書きを復元する前に、計時または編集中の入力を終了してください。"); return; }
    if (file.size>500000) throw Error("log structure");
    const envelope=JSON.parse(await file.text());
    if (!keysAre(envelope,["schema","draft","hash"]) || envelope.schema!==draftSchema ||
        !validDraftFile(envelope.draft) || envelope.hash!==await digest({schema:envelope.schema,draft:envelope.draft})) throw Error("log checksum");
    const draft=envelope.draft;
    const log=await read();
    if (draft.savedForecast && !log.some(row=>row.kind==="forecast" && row.hash===draft.savedForecast)) {
      tell("関連する候補が見つかりません。日誌の履歴バックアップを先に復元してください。"); return;
    }
    if (draft.submission && log.some(row=>row.kind==="visit" && row.payload.details?.submission===draft.submission)) {
      tell("この下書きの探索記録はすでに保存済みです。履歴を確認してください。"); return;
    }
    if (draft.editing && (!log.some(row=>row.kind==="visit" && row.hash===draft.editing) ||
        log.some(row=>row.payload.replaces===draft.editing))) {
      tell("編集下書きに対応する履歴が見つかりません。"); return;
    }
    const key=draft.editing ? EDIT_DRAFT : DRAFT;
    if ((readDraft(key) || (!draft.editing && draftHasWork(draftSnapshot()))) &&
        !confirm("既存の下書きをこのファイルの内容で置き換えますか？")) return;
    const encoded=JSON.stringify(draft);
    localStorage.setItem(key,encoded);
    if (localStorage.getItem(key)!==encoded) throw Error("write verification");
    if (!draft.editing) { applyDraft(draft); renderReview(); draftStatus("saved","（バックアップから復元）"); }
    updateDiaryMode();
    tell("下書きをバックアップから復元しました。");
  } catch (error) { tell("下書きを復元できませんでした。"+storageMessage(error)); }
  finally { input.value=""; }
});
