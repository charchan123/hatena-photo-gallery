"use strict";

const KEY = "kinoko_diary_v4_log";
const ACTIVE = "kinoko_diary_v4_running";
const get = id => document.getElementById(id);
const form = get("visit");
const fields = form.elements;
const areas = {shizuoka:"静岡県",yamanashi:"山梨県",other:"その他の広域"};
const roster = new Map(NAV_DATA.species.map(kind => [kind.id,kind]));
const species = {demo_01:"模擬種A",demo_02:"模擬種B",demo_03:"未撮影の模擬種C",
  ...Object.fromEntries([...roster].map(([id,kind])=>[id,kind.name]))};
const outcomes = {observed:"観察あり",few:"少数を観察",none_seen:"観察なし",unrecorded:"記録なし"};
const jst = new Intl.DateTimeFormat("sv-SE",{timeZone:"Asia/Tokyo",year:"numeric",month:"2-digit",day:"2-digit"});
const formatTime = new Intl.DateTimeFormat("ja-JP",{timeZone:"Asia/Tokyo",hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"});
const now = () => new Date().toISOString();
const dayText = iso => jst.format(new Date(iso));
const tell = value => { get("status").textContent = value; };
const node = (tag, value) => Object.assign(document.createElement(tag),{textContent:value});
const holds = (map,key) => Object.hasOwn(map,key);
const keysAre = (value, keys) => value && typeof value === "object" && !Array.isArray(value) &&
  Object.keys(value).length === keys.length && keys.every(key => holds(value,key));
const isoDate = value => typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value) &&
  Number.isFinite(Date.parse(value)) && new Date(value).toISOString().slice(0,10) === value;
const timestamp = value => typeof value === "string" && Number.isFinite(Date.parse(value)) && new Date(value).toISOString() === value;
const duration = (start, end) => Date.parse(end) - Date.parse(start);
const lock = fn => navigator.locks ? navigator.locks.request(KEY,fn) : fn();
const validID = value => typeof value === "string" && /^[0-9a-f-]{36}$/.test(value);

let active = null;
let timerPersisted = true;
let editing = null;
let diaryReady=false;
let pending = false;
const actionsInProgress = new Set();
let gpsGeneration = 0;
const mockEndpoints = new Map();
let clockSample;

function readActive() {
  try {
    const row = JSON.parse(localStorage.getItem(ACTIVE) || "null");
    if (row === null) return null;
    if (!keysAre(row,["id","start","end","lastSeen","clockSuspect"]) || !validID(row.id) ||
        !timestamp(row.start) || !timestamp(row.lastSeen) || !(row.end === null || timestamp(row.end)) ||
        typeof row.clockSuspect !== "boolean") throw Error("invalid session");
    return row;
  } catch {
    timerPersisted = false;
    return active;
  }
}
function writeActive(value) {
  active = value;
  try {
    if (value) localStorage.setItem(ACTIVE,JSON.stringify(value));
    else localStorage.removeItem(ACTIVE);
    timerPersisted = true;
  } catch { timerPersisted = false; }
}
function dateFields() {
  if (!active) {
    fields.date.value = dayText(now());
    fields.endDate.value = "";
    fields.startTime.value = "";
    fields.endTime.value = "";
    return;
  }
  fields.date.value = dayText(active.start);
  fields.startTime.value = formatTime.format(new Date(active.start));
  fields.endDate.value = dayText(active.end ?? active.start);
  fields.endTime.value = active.end ? formatTime.format(new Date(active.end)) : "";
}
function saveClockAnchor() {
  if (!active || active.end) return;
  const wall = Date.now();
  const mono = performance.now();
  // A backward wall clock or a large drift in a live, observed interval is suspicious.
  if (wall + 1000 < Date.parse(active.lastSeen) ||
      (clockSample && Math.abs(wall-clockSample.wall-(mono-clockSample.mono)) > 60000)) {
    active.clockSuspect = true;
  }
  clockSample = {wall,mono};
  active.lastSeen = new Date(Math.max(wall,Date.parse(active.lastSeen))).toISOString();
}
function drawClock() {
  saveClockAnchor();
  const ms = active ? Math.max(0,duration(active.start,active.end ?? now())) : 0;
  const seconds = Math.floor(ms/1000);
  const parts = [Math.floor(seconds/3600),Math.floor(seconds/60)%60,seconds%60];
  const display = parts.map(n => String(n).padStart(2,"0")).join(":");
  if (get("elapsed").textContent !== display) get("elapsed").textContent = display;
  const running = active && !active.end;
  get("start").disabled = !diaryReady || Boolean(active || editing || pending);
  get("stop").disabled = !diaryReady || !running || pending;
  get("discard").hidden = !active;
  get("save-visit").disabled = !diaryReady || Boolean(running) || actionsInProgress.has(get("save-visit"));
  get("resume-edit").disabled=Boolean(active);
  const message = (active?.clockSuspect ? "端末時計の変更が疑われます。日時を確認してください。" :
    running ? "探索中です。画面を離れても、開始時刻から計算します。" :
    active ? "計時を終了しました。観察内容を確認して保存できます。" : "計時を開始できます。") +
    (timerPersisted ? "" : " この画面を閉じると計時記録が失われる可能性があります。");
  if (get("clock-status").textContent !== message) get("clock-status").textContent = message;
}
function requestMock(session, endpoint) {
  if (!get("gps-on").checked) return;
  const status = get("gps-mode").value;
  const generation = gpsGeneration;
  setTimeout(() => {
    if (generation !== gpsGeneration || !get("gps-on").checked) return;
    const entry = mockEndpoints.get(session) ?? {};
    entry[endpoint] = {
      source:"synthetic", publication:"private_only", status,
      capturedAt:status === "ok" ? now() : null, accuracyM:status === "ok" ? 15 : null,
      latitude:null, longitude:null
    };
    mockEndpoints.set(session,entry);
    get("gps-result").textContent = (endpoint==="start" ? "開始" : "終了") + "の模擬結果：" +
      {ok:"取得成功",denied:"許可拒否",failed:"取得失敗"}[status];
  }, 100);
}
get("gps-on").checked = false;
get("gps-on").addEventListener("change", event => {
  gpsGeneration++;
  get("gps-mode").disabled = !event.target.checked;
  get("gps-result").textContent = event.target.checked ? "模擬位置の取得を許可しました。" : "模擬位置の取得はOFFです。";
});
get("gps-delete").addEventListener("click", () => {
  gpsGeneration++;
  mockEndpoints.clear();
  get("gps-result").textContent = "模擬位置の記録を削除しました。";
});

async function timerAction(work) {
  if (pending) return;
  pending = true;
  try {
    await lock(work);
  } finally {
    pending = false;
    drawClock();
  }
}
get("start").addEventListener("click", () => timerAction(() => {
  const start = now();
  if (active || readActive() || editing) return;
  const id = crypto.randomUUID();
  writeActive({id,start,end:null,lastSeen:start,clockSuspect:false});
  clockSample = undefined;
  dateFields();
  persistDiaryDraft();
  requestMock(id,"start");
}));
get("stop").addEventListener("click", () => timerAction(() => {
  if (!active || active.end || (timerPersisted && readActive()?.id !== active.id)) return;
  saveClockAnchor();
  const end = now();
  writeActive({...active,end,clockSuspect:active.clockSuspect || end < active.start});
  clockSample = undefined;
  dateFields();
  persistDiaryDraft();
  requestMock(active.id,"end");
}));
get("discard").addEventListener("click", () => {
  if (active && confirm("この未保存の計時を取り消しますか？")) timerAction(() => {
    gpsGeneration++;
    mockEndpoints.delete(active.id);
    writeActive(null);
    dateFields();
    persistDiaryDraft();
  });
});
setInterval(drawClock,250);
document.addEventListener("visibilitychange", () => {
  if (document.hidden && active && !active.end && readActive()?.id === active.id) {
    saveClockAnchor();
    writeActive(active);
  } else {
    clockSample = undefined;
    drawClock();
  }
});

function stringID(row) {
  return typeof row === "string" && /^[a-f0-9]{64}$/.test(row);
}
function validClock(payload) {
  const {method,sessionId,originalClock,startedAt,endedAt,seconds,precision} = payload;
  if (sessionId !== null && !validID(sessionId)) return false;
  if (originalClock !== null && (!keysAre(originalClock,["start","end","clockSuspect"]) ||
       !timestamp(originalClock.start) || !timestamp(originalClock.end) || typeof originalClock.clockSuspect !== "boolean")) return false;
  if ((sessionId === null) !== (originalClock === null) || !Number.isInteger(seconds) || seconds < 1 || seconds > 259200) return false;
  if (method === "estimate") return precision === "approximate" && startedAt === null && endedAt === null;
  if (!["automatic","manual","corrected"].includes(method) || precision !== "second" ||
      !timestamp(startedAt) || !timestamp(endedAt) || dayText(startedAt) !== payload.date ||
      endedAt > payload.createdAt || seconds !== Math.floor(duration(startedAt,endedAt)/1000)) return false;
  return method !== "automatic" || (originalClock && !originalClock.clockSuspect &&
    startedAt === originalClock.start && endedAt === originalClock.end && payload.replaces === null);
}
function validPayload(kind,payload) {
  const base = ["date","area","createdAt"];
  const common = () => timestamp(payload.createdAt) && isoDate(payload.date) &&
    holds(areas,payload.area);
  if (kind === "forecast") {
    if (["seasonal-fixture-v41","retrospective-fixture-v42"].includes(payload?.model)) return common() && validLinkedForecast(payload,base);
    return keysAre(payload,[...base,"model","dataVersion","candidates"]) && common() &&
      payload.model === "seasonal-fixture-v4" && payload.dataVersion === "synthetic-v4" &&
      Array.isArray(payload.candidates) && payload.candidates.length === 3 &&
      new Set(payload.candidates.map(row => row?.species)).size === 3 &&
      ["normal","reference"].every(lane => payload.candidates.filter(row => row?.lane === lane)
        .every((row,i) => keysAre(row,["species","lane","rank"]) && holds(species,row.species) && row.rank === i+1)) &&
      payload.candidates.every(row => ["normal","reference"].includes(row?.lane));
  }
  return kind === "visit" && keysAre(payload,[...base,"timeZone","seconds","method","precision","sessionId","originalClock",
    "startedAt","endedAt","replaces","viewed","result","photo","habitat","species",...(holds(payload || {},"details") ? ["details"] : [])]) && common() &&

    payload.timeZone === "Asia/Tokyo" && (payload.replaces === null || stringID(payload.replaces)) &&
    [null,"yes","no"].includes(payload.viewed) && holds(outcomes,payload.result) && typeof payload.photo === "boolean" &&
    [null,"林内","草地","倒木付近"].includes(payload.habitat) && Array.isArray(payload.species) &&
    (!holds(payload,"details") || validDiaryDetails(payload.details,payload.species)) &&
    new Set(payload.species).size === payload.species.length && payload.species.every(key => holds(species,key)) &&
    (!["none_seen","unrecorded"].includes(payload.result) || payload.species.length === 0) && validClock(payload);
}
async function digest(value) {
  const body = new TextEncoder().encode(JSON.stringify(value));
  const bytes = await crypto.subtle.digest("SHA-256",body);
  return Array.from(new Uint8Array(bytes),x=>x.toString(16).padStart(2,"0")).join("");
}
async function checked(rows) {
  if (!Array.isArray(rows) || rows.length > 5000) throw Error("log structure");
  let previous = null;
  const forecasts = new Set(), visits = new Map(), revisions = new Set(), sessions = new Set(), submissions = new Set();
  for (const [n,row] of rows.entries()) {
    if (!keysAre(row,["ordinal","previous","kind","payload","hash"]) || row.ordinal !== n+1 ||
        row.previous !== previous || !validPayload(row.kind,row.payload)) throw Error("log structure");
    const {hash,...unsigned} = row;
    if (hash !== await digest(unsigned)) throw Error("log checksum");
    if (row.kind === "visit") {
      const token=row.payload.details?.submission;
      if (token && submissions.has(token)) throw Error("duplicate visit");
      if (token) submissions.add(token);
      if (row.payload.details?.forecast && !forecasts.has(row.payload.details.forecast)) throw Error("unknown forecast");
      const {replaces,sessionId,originalClock,method} = row.payload;
      if (replaces) {
        const prior = visits.get(replaces);
        if (!prior || revisions.has(replaces) || method === "automatic" || prior.sessionId !== sessionId ||
            JSON.stringify(prior.originalClock) !== JSON.stringify(originalClock)) throw Error("revision chain");
        revisions.add(replaces);
      } else if (sessionId && sessions.has(sessionId)) throw Error("duplicate visit");
      if (sessionId) sessions.add(sessionId);
      visits.set(hash,row.payload);
    }
    if (row.kind === "forecast") forecasts.add(hash);
    previous = hash;
  }
  return rows;
}
async function read() {
  return checked(JSON.parse(localStorage.getItem(KEY) || "[]"));
}
async function append(kind,payload) {
  return lock(async () => {
    const rows = await read();
    const committed=payload.details?.submission && rows.find(row=>row.payload.details?.submission===payload.details.submission);
    if (committed) {
      const {createdAt:oldTime,...oldContent}=committed.payload;
      const {createdAt:newTime,...newContent}=payload;
      if (JSON.stringify(oldContent)!==JSON.stringify(newContent)) throw Error("already recorded with earlier values");
      return rows;
    }
    const row = {ordinal:rows.length+1,previous:rows.at(-1)?.hash??null,kind,payload};
    rows.push({...row,hash:await digest(row)});
    await checked(rows);
    const encoded=JSON.stringify(rows);
    localStorage.setItem(KEY,encoded);
    if (localStorage.getItem(KEY)!==encoded) throw Error("write verification");
    return rows;
  });
}
function matchFor(rows,visit) {
  const p = visit.payload;
  if (p.method !== "automatic" || conflictingRows(p.details,p.species).length) return undefined;
  return rows.findLast(r => r.ordinal < visit.ordinal && r.kind === "forecast" && r.payload.area === p.area &&
    r.payload.date === p.date && r.payload.createdAt < p.startedAt && r.payload.model !== "retrospective-fixture-v42" &&
    (p.details?.forecast ? r.hash === p.details.forecast : r.payload.model === "seasonal-fixture-v4"));
}
function draw(rows) {
  const container = get("entries");
  container.replaceChildren();
  if (!rows.length) container.append(node("p","保存した記録はありません。"));
  const superseded = new Set(rows.map(row => row.payload.replaces));
  for (const row of rows.slice().reverse()) {
    const section = node("article",""), p = row.payload;
    section.append(node("h3",p.date+" ・ "+areas[p.area]));
    if (row.kind === "forecast") {
      section.append(node("p",p.model==="retrospective-fixture-v42" ? "事後入力の候補（事前予測評価の対象外）" : "試験用の候補"));
      for (const [lane,label] of [["normal","通常候補"],["reference","参考候補"]]) {
        section.append(node("p",label));
        const list = node("ol","");
        for (const c of p.candidates.filter(item => item.lane===lane)) list.append(node("li",species[c.species]));
        section.append(list);
      }
    } else {
      section.append(node("p",outcomes[p.result]+" ・ "+Math.round(p.seconds/60)+"分 ・ "+(p.photo?"撮影あり":"撮影なし")));
      section.append(node("p",{automatic:"自動計測",manual:"手入力",estimate:"概算",corrected:"計測または記録を修正"}[p.method]));
      if (conflictingRows(p.details,p.species).length) section.append(node("p","要確認：旧版の確認結果に食い違いがあります。"));
      const old = superseded.has(row.hash);
      if (old) section.append(node("p","修正前の履歴"));
      const prior = old ? undefined : matchFor(rows,row);
      if (prior && p.species.length > 0) {
        for (const [lane,label] of [["normal","通常候補"],["reference","参考候補"]]) {
          const hits = prior.payload.candidates.filter(c => c.lane === lane && p.species.includes(c.species));
          section.append(node("p",label + "：" + (hits.map(c=>species[c.species]+"（"+c.rank+"位）").join("、") || "記録との一致なし")));
        }
      } else if (prior) section.append(node("p","評価対象となる種の観察なし"));
      else if (!old) section.append(node("p",p.method==="automatic" ? "探索前に保存した候補なし" : "日時の確実性により事前予測評価の対象外"));
      if (!old) {
        const button = node("button","この記録を修正");
        button.type = "button";
        button.className = "secondary";
        button.addEventListener("click", () => edit(row));
        const blog = node("button","ブログ執筆用の記録を開く");
        blog.type = "button"; blog.className = "secondary";
        blog.addEventListener("click",()=>openBlog(p));
        section.append(button,document.createTextNode(" "),blog);
      }
    }
    section.append(node("time",new Date(p.createdAt).toLocaleString("ja-JP",{timeZone:"Asia/Tokyo"})));
    container.append(section);
  }
}
function edit(row,resuming=false) {
  if (active) { tell("計時中または未保存の探索を先に保存してください。"); return; }
  if (actionsInProgress.has(get("save-visit")) || editing) return false;
  if (!editing) {
    if (!persistDiaryDraft()) return false;
    const prior=readDraft(EDIT_DRAFT);
    if (!resuming && prior?.editing && !confirm("既存の編集下書きを置き換えますか？ 新規の下書きは保持されます。")) return false;
  }
  submission=null;
  editing = row;
  get("save-receipt").hidden=true;
  const p = row.payload;
  fields.date.value = p.date;
  fields.area.value = p.area;
  fields.startTime.value = p.startedAt ? formatTime.format(new Date(p.startedAt)) : "";
  fields.endDate.value = p.endedAt ? dayText(p.endedAt) : "";
  fields.endTime.value = p.endedAt ? formatTime.format(new Date(p.endedAt)) : "";
  fields.minutes.value = p.method === "estimate" ? p.seconds/60 : "";
  fields.viewed.value = p.viewed ?? "";
  fields.result.value = p.result;
  fields.habitat.value = p.habitat ?? "";
  fields.photo.checked = p.photo;
  for (const control of fields.species) control.checked = p.species.includes(control.value);
  get("clock-edit").open = true;
  get("cancel-edit").hidden = false;
  drawClock();
  restoreReview(p);
  if (!resuming) persistDiaryDraft();
  updateDiaryMode();
  fields.date.focus();
  return true;
}
function resetForm() {
  editing = null;
  form.reset();
  clearReview();
  dateFields();
  updateDiaryMode();
  get("clock-edit").open = false;
  get("draft-status").textContent="入力途中の下書きはまだありません。";
  drawClock();
}
get("cancel-edit").addEventListener("click",()=>{
  if (actionsInProgress.has(get("save-visit"))) return;
  if (draftTouched && !confirm("今回の編集を取り消し、新規の下書きに戻りますか？")) return;
  clearStoredDraft(EDIT_DRAFT);
  returnToNewDraft();
});
function manualISO(date, time) {
  if (!isoDate(date) || !/^\d{2}:\d{2}(?::\d{2})?$/.test(time)) return null;
  const stamp = Date.parse(date+"T"+time+"+09:00");
  return Number.isFinite(stamp) ? new Date(stamp).toISOString() : null;
}
function clockFields(createdAt) {
  const start = manualISO(fields.date.value,fields.startTime.value);
  const end = manualISO(fields.endDate.value,fields.endTime.value);
  const originalClock = editing?.payload.originalClock ?? (active ? {
    start:active.start,end:active.end,clockSuspect:active.clockSuspect
  } : null);
  const common = {timeZone:"Asia/Tokyo",sessionId:editing?.payload.sessionId ?? active?.id ?? null,
    replaces:editing?.hash ?? null,originalClock};
  if (fields.minutes.value && !fields.startTime.value && !fields.endTime.value) {
    const minutes = Number(fields.minutes.value);
    if (Number.isInteger(minutes) && minutes >= 1 && minutes <= 4320) return {
      ...common,startedAt:null,endedAt:null,seconds:minutes*60,method:"estimate",precision:"approximate"};
  }
  if (!start || !end || duration(start,end)<0 || end>createdAt) return null;
  const sameStart = active && fields.date.value === dayText(active.start) &&
    fields.startTime.value === formatTime.format(new Date(active.start));
  const sameEnd = active?.end && fields.endDate.value === dayText(active.end) &&
    fields.endTime.value === formatTime.format(new Date(active.end));
  const startedAt = sameStart ? active.start : start;
  const endedAt = sameEnd ? active.end : end;
  const seconds = Math.floor(duration(startedAt,endedAt)/1000);
  if (seconds < 1 || seconds > 259200) return null;
  const method = sameStart && sameEnd && !active.clockSuspect && !editing ? "automatic" :
    originalClock || editing ? "corrected" : "manual";
  return {...common,startedAt,endedAt,seconds,method,precision:"second"};
}
function storageMessage(error) {
  if (error?.name==="QuotaExceededError") return "ブラウザの保存容量が不足しています。";
  if (error?.name==="SecurityError" || error?.name==="NotAllowedError") return "ブラウザが保存領域へのアクセスを拒否しました。";
  if (error?.message==="already recorded with earlier values") return "前回入力した内容で保存済みです。履歴から確認・修正できます。";
  if (error?.message==="write verification") return "書き込んだ内容を読み戻して確認できませんでした。";
  if (error instanceof SyntaxError || /log |revision|forecast|duplicate/.test(error?.message ?? "")) return "記録の形式・ハッシュ・修正順に問題があります。履歴を確認してください。";
  return "ブラウザの保存設定と残り容量を確認してください。";
}
function saveNotice(message,outcome) {
  const status=get("save-status");
  status.textContent=message;status.dataset.outcome=outcome;
  tell(message);
}
async function action(button,work) {
  if (button.disabled || actionsInProgress.has(button)) return;
  actionsInProgress.add(button);
  button.disabled = true;
  if (button.id==="save-visit") form.inert=true;
  tell("");
  try { await work(); }
  catch (error) {
    const message=storageMessage(error);
    if (button.id==="save-visit") saveNotice("保存を確認できませんでした。"+message+" 入力と計時は画面に残しています。","failure");
    else tell(message);
  }
  finally { actionsInProgress.delete(button); button.disabled = false; if (button.id==="save-visit") form.inert=false; drawClock(); }
}
form.addEventListener("invalid",event=>saveNotice(event.target.validationMessage,"failure"),true);
form.addEventListener("submit", event => {
  event.preventDefault();
  action(get("save-visit"),async () => {
    if (active && !active.end) return;
    get("save-receipt").hidden=true;
    const invalid=message=>saveNotice(message,"failure");
    if (pendingReviews.size) { invalid("食い違いのある旧記録の確認結果を選んでください。"); return; }
    const data = new FormData(form), createdAt = now();
    const clock = clockFields(createdAt);
    if (!clock) { invalid("正しい開始・終了日時、または概算時間を入力してください。"); return; }
    if (reviewRows.some(row=>!row.id && !row.name.trim() && row.memo.trim())) {
      invalid("候補外のメモを保存するには名前か仮名を入力してください。"); return;
    }
    if (!submission) submission=crypto.randomUUID();
    persistDiaryDraft();
    const details = reviewDetails();
    const observed = [...new Set([...data.getAll("species"),...details.rows
      .filter(r=>r.id && r.state==="found").map(r=>r.id)])];
    if (["none_seen","unrecorded"].includes(data.get("result")) &&
        (observed.length || details.rows.some(row=>row.state==="found"))) {
      invalid("発見した記録があります。探索結果を確認してください。"); return;
    }
    const rows = await append("visit",{
      date:fields.date.value,area:fields.area.value,createdAt,...clock,
      viewed:data.get("viewed") || null,result:data.get("result"),photo:data.has("photo"),
      habitat:data.get("habitat") || null,species:observed,details});
    const saved=rows.find(row=>row.payload.details?.submission===submission);
    if (!saved) throw Error("write verification");
    if (active) writeActive(null);
    clearStoredDraft(editing ? EDIT_DRAFT : DRAFT);
    if (editing) returnToNewDraft(); else resetForm();
    draw(rows);
    showReceipt(saved);
    saveNotice("探索を保存しました。","success");
  });
});
get("forecast").addEventListener("click",event => action(event.currentTarget,async () => {
  const date = fields.date.value, createdAt = now(), area = fields.area.value;
  if (editing) { tell("編集を終了してから、新規の候補を保存してください。"); return; }
  if (!isoDate(date) || (!linkedForecast && date < dayText(createdAt))) {
    tell("候補を保存するには今日以降の日付を選んでください。"); return;
  }
  if (linkedForecast) {
    if (active) { tell("計時開始前の候補を保持しています。"); return; }
    if (date!==linkedForecast.date || area!==linkedForecast.area) {
      tell("候補の日付・地域が変わりました。発生ナビで選び直してください。"); return;
    }
    const logged=linkedForecast.date<dayText(createdAt)
      ? {...linkedForecast,model:"retrospective-fixture-v42"} : linkedForecast;
    const rows=await append("forecast",{...logged,createdAt});
    savedForecast=rows.at(-1).hash;
    persistDiaryDraft();
    draw(rows);
    tell(logged.model==="retrospective-fixture-v42" ? "事後入力用の候補を保存しました。事前予測の評価には使いません。" : "発生ナビの模擬候補を保存しました。");
    return;
  }
  const normal = area==="yamanashi" ? ["demo_02","demo_01"] : ["demo_01","demo_02"];
  const candidates = [...normal.map((key,i) => ({species:key,lane:"normal",rank:i+1})),
    {species:"demo_03",lane:"reference",rank:1}];
  draw(await append("forecast",{date,area,createdAt,model:"seasonal-fixture-v4",dataVersion:"synthetic-v4",candidates}));
  tell("模擬候補を保存しました。");
}));
get("export").addEventListener("click", event => action(event.currentTarget,async () => {
  const rows = await read();
  const blob = new Blob([JSON.stringify({schema:4,origin:"synthetic_fixture",appendLog:rows},null,2)],{type:"application/json"});
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement("a"),{href:url,download:"kinoko-diary-v4.2-"+new Date().toISOString().replaceAll(":","-")+".json"});
  a.click();
  setTimeout(() => URL.revokeObjectURL(url),2000);
}));
get("import").addEventListener("change",async event => {
  const input = event.currentTarget;
  const file = input.files[0];
  if (!file) return;
  try {
    if (file.size > 5_000_000) throw Error("large file");
    const data = JSON.parse(await file.text());
    if (!keysAre(data,["schema","origin","appendLog"]) || data.schema !== 4 || data.origin !== "synthetic_fixture") throw Error("format");
    const incoming = await checked(data.appendLog);
    await lock(async () => {
      const current = await read();
      if (current.slice(0,incoming.length).some((row,i) => row.hash !== incoming[i].hash)) throw Error("different history");
      if (incoming.length > current.length) {
        localStorage.setItem(KEY,JSON.stringify(incoming));
        draw(incoming);
        tell("バックアップを復元しました。");
      } else tell("同じ記録がすでに保存されています。");
    });
  } catch { tell("バックアップを取り込めませんでした。既存履歴との分岐や改変を確認してください。"); }
  finally { input.value = ""; }
});
window.addEventListener("storage", event => {
  if (event.key === ACTIVE) {
    active = readActive();
    clockSample = undefined;
    if (active) dateFields();
    drawClock();
  }
  if (event.key === KEY) read().then(draw).catch(() => tell("履歴の整合性を確認できませんでした。"));
});
window.addEventListener("pageshow",drawClock);
active = readActive();
form.inert=true;
get("forecast").disabled=true;
dateFields();
drawClock();
window.addEventListener("DOMContentLoaded", () => read().then(rows => {
  if (active && rows.some(row => row.kind==="visit" && row.payload.sessionId===active.id)) {
    writeActive(null);
    resetForm();
  }
  initializeDiary(rows);
  draw(rows);
}).catch(error=>{ initializeDiary([]);tell(storageMessage(error)); }).finally(()=>{
  diaryReady=true; form.inert=false; get("forecast").disabled=false; drawClock();
}));
