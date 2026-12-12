"use strict";

const DRAFT = "kinoko_diary_v41_draft";
const stateLabels = {unchecked:"未確認",searched:"未発見（探した）",found:"発見済み"};
const sourceLabels = {blog:"ブログの観察記録",external:"外部標本の参考",literature:"文献の参考"};
let linkedForecast = null;
let savedForecast = null;
let reviewRows = [];
let blogPayload;
let draftTouched=false;

function validLinkedForecast(p,base) {
  return keysAre(p,[...base,"model","dataVersion","scope","candidates"]) && p.dataVersion==="synthetic-v41" &&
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
function validDiaryDetails(details, observed) {
  return keysAre(details,["forecast","rows"]) && (details.forecast===null || stringID(details.forecast)) &&
    validReviewRows(details.rows) && details.rows.every(row=>row.id ? (row.state==="found")===observed.includes(row.id) : row.name.trim().length>0);
}
function fromNavigation() {
  try {
    const incoming = new URLSearchParams(location.hash.slice(1));
    const date=incoming.get("date"), scope=incoming.get("scope");
    const rows=JSON.parse(incoming.get("candidates"));
    if (!isoDate(date) || !/^(all|\d{2}|\d{5})$/.test(scope) || !Array.isArray(rows)) return null;
    const tallies={normal:0,reference:0};
    const candidates=rows.map(({species,source})=>{
      const lane=source==="blog" ? "normal" : "reference";
      return {species,source,lane,rank:++tallies[lane]};
    });
    const area=scope.startsWith("19") ? "yamanashi" : scope.startsWith("22") ? "shizuoka" : "other";
    const item={date,area,scope,model:"seasonal-fixture-v41",dataVersion:"synthetic-v41",candidates};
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
function persistDiaryDraft() {
  try {
    localStorage.setItem(DRAFT,JSON.stringify({fields:draftFields(),photo:fields.photo.checked,legacy:new FormData(form).getAll("species"),
      linkedForecast,savedForecast,reviewRows,touched:draftTouched,editing:editing?.hash??null}));
  } catch { get("linked-scope").textContent="このブラウザでは日誌の下書きを保存できません。"; }
}
function initializeDiary(log) {
  let draft;
  try { draft=JSON.parse(localStorage.getItem(DRAFT)); } catch {}
  const incoming=fromNavigation();
  const draftHasWork=draft && (active || draft.savedForecast || draft.editing || draft.touched ||
    draft.reviewRows?.some(row=>row.memo || !row.id || row.state!=="unchecked"));
  if (draft && (!incoming || draftHasWork || JSON.stringify(incoming)===JSON.stringify(draft.linkedForecast))) {
    draftTouched=draft.touched===true;
    linkedForecast=draft.linkedForecast && validLinkedForecast(draft.linkedForecast,["date","area"]) ? draft.linkedForecast : null;
    savedForecast=log.some(row=>row.kind==="forecast" && row.hash===draft.savedForecast) ? draft.savedForecast : null;
    const revision = log.find(row=>row.kind==="visit" && row.hash===draft.editing);
    if (revision && !active && !log.some(row=>row.payload.replaces===revision.hash)) edit(revision);
    for (const key of Object.keys(draftFields())) {
      const old=draft.fields?.[key];
      if (typeof old==="string") fields[key].value=old;
    }
    fields.photo.checked=draft.photo===true;
    for (const control of fields.species) control.checked=Array.isArray(draft.legacy)&&draft.legacy.includes(control.value);
    reviewRows=validReviewRows(draft.reviewRows) ? draft.reviewRows : rowsFor(linkedForecast?.candidates ?? []);
  } else if (incoming) {
    linkedForecast=incoming;
    fields.date.value=incoming.date;
    fields.area.value=incoming.area;
    reviewRows=rowsFor(incoming.candidates);
  }
  renderReview();
}
function reviewDetails() {
  return {forecast:savedForecast,rows:reviewRows.filter(row=>row.id || row.name.trim()).map(row=>({...row}))};
}
function clearReview() {
  linkedForecast=null; savedForecast=null; reviewRows=[]; draftTouched=false;
  try { localStorage.removeItem(DRAFT); } catch {}
  renderReview();
}
function restoreReview(payload) {
  linkedForecast=null;
  savedForecast=payload.details?.forecast ?? null;
  reviewRows=(payload.details?.rows ?? []).map(row=>({...row}));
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
  get("legacy-species").hidden=Boolean(linkedForecast || reviewRows.some(row=>row.id));
  get("linked-scope").textContent=linkedForecast
    ? linkedForecast.date+"の週の合成候補。撮影・観察の実績として扱いません。"
    : "単独で開くと架空の種で試せます。発生ナビから開くと選択週の合成候補を引き継ぎます。";
  for (const row of reviewRows) {
    const wrapper=node("fieldset",""); wrapper.className="entry-fields";
    const kind=roster.get(row.id);
    if (kind) {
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
      wrapper.append(heading,node("small",sourceLabels[row.source]+(kind.photographed===false ? "・未撮影" : "")));
      const found=node("input",""); found.type="checkbox"; found.checked=row.state==="found";
      const label=node("label",""); label.append(found,document.createTextNode(" 発見した"));
      const select=node("select","");
      for (const [value,name] of Object.entries(stateLabels)) select.add(new Option(name,value));
      select.value=row.state;
      found.addEventListener("change",()=>{ row.state=found.checked ? "found" : "unchecked"; select.value=row.state; persistDiaryDraft(); });
      select.addEventListener("change",()=>{ row.state=select.value; found.checked=row.state==="found"; persistDiaryDraft(); });
      wrapper.append(label,labelled("確認結果",select));
    } else {
      const name=node("input",""); name.type="text"; name.maxLength=60; name.value=row.name;
      name.addEventListener("input",()=>{row.name=name.value;persistDiaryDraft();});
      const known=node("input",""); known.type="checkbox"; known.checked=row.identified;
      known.addEventListener("change",()=>{row.identified=known.checked;persistDiaryDraft();});
      const label=node("label",""); label.append(known,document.createTextNode(" 名前を確認した（個人メモ）"));
      const remove=node("button","この入力欄を削除"); remove.type="button"; remove.className="secondary";
      remove.addEventListener("click",()=>{ reviewRows=reviewRows.filter(item=>item!==row);renderReview();persistDiaryDraft(); });
      wrapper.append(labelled("候補外の発見（仮名可）",name),label,remove);
    }
    const memo=node("input",""); memo.type="text"; memo.maxLength=200; memo.value=row.memo;
    memo.addEventListener("input",()=>{row.memo=memo.value;persistDiaryDraft();});
    wrapper.append(labelled("一言メモ（任意）",memo));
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
  linkedForecast=incoming;
  fields.date.value=incoming.date; fields.area.value=incoming.area;
  reviewRows=rowsFor(incoming.candidates);
  renderReview();persistDiaryDraft();
});

function blogText(p, includeMemos) {
  const rows=p.details?.rows ?? [];
  const represented=new Set(rows.map(row=>row.id));
  const old=p.species.filter(id=>!represented.has(id)).map(id=>({id,state:"found",identified:true}));
  const items=[...rows,...old];
  const date=new Intl.DateTimeFormat("ja-JP",{dateStyle:"long",timeZone:"Asia/Tokyo"}).format(new Date(p.date+"T12:00:00+09:00"));
  const minutes=Math.floor(p.seconds/60), seconds=p.seconds%60;
  const output=[date+(p.area==="other" ? "" : "　"+areas[p.area]),
    "探索時間　"+(p.method==="estimate" ? "約" : "")+(minutes>=60 ? Math.floor(minutes/60)+"時間" : "")+minutes%60+"分"+(seconds ? seconds+"秒" : "")];
  if (p.startedAt) output.push("開始　"+dayText(p.startedAt)+" "+formatTime.format(new Date(p.startedAt)),
    "終了　"+dayText(p.endedAt)+" "+formatTime.format(new Date(p.endedAt)));
  const confirmed=items.filter(row=>row.state==="found" && (row.id || row.identified));
  output.push("発見種数　"+new Set(confirmed.map(row=>row.id ?? row.name.trim())).size+"種");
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
