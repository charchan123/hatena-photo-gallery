"use strict";

const { DAY, stamp, iso, jst, yearOf, monthOf, eventsFor, period, summarize, calendar } = Forecast;
const NAV_SPECIES = NAV_DATA.species;
const baseSummary = summarize;
const get = id => document.getElementById(id);
const svg = (tag, attrs) => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name,value] of Object.entries(attrs)) node.setAttribute(name, value);
  return node;
};
const live = globalThis.LiveFeed;
let today = live && !NAV_DATA.daily ? NAV_DATA.asOf : jst();
const baseLabel = live && !NAV_DATA.daily ? "基準日" : "今日";
const selectedFrame=(offset=state.offset)=>live ? live.frame(today,offset,state.archive) : period(today,offset,state.archive);
const selectedArea = () => live && isReference() ? "国内資料" : regionName(state.area);
const year = yearOf(stamp(today));
const state = {area:"all", focus:null, offset:0, level:"season", annualIndex:null, archive:"", view:"cards", calendarYear:year - 1, calendarPage:0, preview:null, month:null, monthLimit:24, favoriteOnly:false, lane:"normal", photoStatus:""};
const events = live ? [] : eventsFor(NAV_DATA.normal, NAV_SPECIES, year);
const referenceEvents = live ? [] : eventsFor(NAV_DATA.external, NAV_SPECIES, year);
const isReference = () => state.lane !== "normal";
const evidenceLabel = () => live ? (isReference()?"全国の標本・地域指定なし":"ブログの観察記録") : isReference() ? "外部標本の採集暦（合成）" : "ブログ観察の暦（合成）";
function eligible(kind) {
  return !state.photoStatus || kind.photographed === (state.photoStatus === "yes");
}
function laneSummary(frame, area, focus, chosen) {
  const filtered = new Set(NAV_SPECIES.flatMap((kind,i) => eligible(kind) && (!chosen || chosen.has(i)) ? [i] : []));
  if (live) return live.summary(frame,area,isReference(),focus,filtered,state.level);
  if (!isReference()) return baseSummary(events,frame,area,focus,filtered);
  const own = baseSummary(events,frame,area);
  const existing = new Set(own.entries.map(row => row.i));
  const result = baseSummary(referenceEvents,frame,area,focus,filtered);
  const ordered = result.entries.filter(row => !existing.has(row.i))
    .map(row => ({...row,source:"external"}));
  if (frame.mode !== "past") {
    const available = new Set(ordered.map(row => row.i));
    const month = monthOf(frame.start)+1;
    for (const i of NAV_DATA.literature) {
      if (filtered.has(i) && !existing.has(i) && !available.has(i) &&
          (focus === null || focus === i) && NAV_SPECIES[i].months.includes(month)) {
        ordered.push({i,source:"literature",tier:"single",count:0,years:0});
      }
    }
  }
  return {entries:ordered,supported:result.supported || ordered.length > 0,primary:ordered.length};
}
let areaName = () => "全国の参考例";
// REGIONAL-BEGIN
const PREF = {"19":"山梨県", "22":"静岡県"};
areaName = id => id === "all" ? "すべての地域" : PREF[id] || NAV_BOUNDARIES.find(row => row.id === id)?.name;
// REGIONAL-END
const region = get("region"), slider = get("week"), trendSlider = get("trend-week"), picker = get("archive-date");
const regionName = id => areaName(id);
const WEEK_LIMIT = 6, PAGE_SIZE = 24;
let calendarCache;
const favorite = NavFavorites.createStore(() => localStorage,new Set(NAV_SPECIES.map(x=>x.id)));
const localDemo = !live && (location.protocol === "file:" || ["localhost","127.0.0.1","[::1]"].includes(location.hostname));
const mockPhoto = "https://fixture.invalid/shiitake.jpg";
let photoIndex = live ? new Map() : new Map([[mockPhoto,"shiitake"]]);
let auto = new Set(), favoriteIndexes = new Set();
let bridgeStatus = live ? "この端末で種ごとに保存します。別サイトの写真のお気に入りは参照できません。" : localDemo ? "確認用の模擬データを使えます。" : "写真のお気に入り連動は同一オリジンで利用できます。";
const graphSteps = [-4,-3,-2,-1,0,1,2,3,4];

function addOption(node, label, value) {
  node.add(new Option(label, value));
}
// REGIONAL-BEGIN
addOption(region, "すべての地域", "all");
for (const code of ["22", "19"]) {
  if (NAV_DATA.edition==="personal" || NAV_DATA.prefecture) addOption(region, PREF[code] + " 全域", code);
  const group = document.createElement("optgroup");
  group.label = PREF[code] + "の市町村";
  for (const item of NAV_BOUNDARIES.filter(r => r.parent === code)) {
    group.append(new Option(item.name, item.id));
  }
  if (group.children.length) region.append(group);
}
get("calendar-region").replaceChildren(...Array.from(region.children, node => node.cloneNode(true)));
// REGIONAL-END
NAV_SPECIES.forEach((kind,i) => addOption(get("species"), kind.name, i));
for (let y = year; y >= (live ? 1970 : year - 3); y--) addOption(get("calendar-year"), y + "年", y);
picker.min = (live ? 1970 : year - 3) + "-01-01";
picker.max = iso(stamp(today) - DAY);
picker.value = (year - 1) + "-07-01";

function setWeek(offset) {
  state.offset = offset;
  render("week");
}
function setArea(area) {
  state.area = area;
  render();
}
function guideLink(anchor, kind) {
  anchor.hidden = !kind.guide;
  if (!kind.guide) { anchor.removeAttribute("href"); return; }
  anchor.href = "https://charchan123.github.io/hatena-photo-gallery/" + encodeURIComponent(kind.name) + ".html";
  anchor.setAttribute("aria-label", kind.name + "の図鑑を見る（別タブ）");
}
function md(time) {
  const date = new Date(time);
  return date.getUTCMonth()+1 + "月" + date.getUTCDate() + "日";
}
function periodLabel(frame) {
  if (frame.end < frame.start) return "過去実績の対象期間外";
  const startYear = yearOf(frame.start);
  const endYear = yearOf(frame.end);
  return startYear+"年"+md(frame.start)+"〜"+(endYear === startYear ? "" : endYear+"年")+md(frame.end);
}
function countText(summary, actual) {
  const count = summary.primary;
  if(live && !summary.supported) return "資料不足";
  if (isReference()) return !summary.supported ? "資料不足" : count + (actual ? "種の採集記録" : "種の参考候補");
  return !summary.supported ? "資料不足" : actual ? count + "種の観察"
    : count + "種の候補" + (summary.entries.length > count ? "・参考" + (summary.entries.length - count) + "種" : "");
}

let drawMap = () => {};
// REGIONAL-BEGIN
if (get("map") && (!live || NAV_DATA.detail)) {
const areas = new Map();
for (const row of NAV_BOUNDARIES) {
  const shape = svg("path", {d:row.path, "fill-rule":"evenodd", role:"button", tabindex:"0", "data-area":row.id});
  const title = svg("title", {});
  shape.append(title);
  shape.addEventListener("click", () => setArea(row.id));
  shape.addEventListener("keydown", event => {
    if (event.key === "Enter" || event.key === " ") { event.preventDefault(); setArea(row.id); }
  });
  areas.set(row.id,{shape,title});
  get("map").append(shape);
}
for (const outline of NAV_PREFECTURE_OUTLINES) {
  get("map").append(svg("path",{d:outline.path,class:"pref-outline","aria-hidden":"true","fill-rule":"evenodd"}));
}
const selectionOutline = svg("path", {class:"map-selection-outline","aria-hidden":"true"});
get("map").append(selectionOutline);
for (const [name,x,y] of [["山梨県",275,25],["静岡県",103,226]]) {
  const label = svg("text",{x,y,class:"pref-name","aria-hidden":"true"});
  label.textContent = name; get("map").append(label);
}
for (const row of NAV_BOUNDARIES.filter(row => row.label)) {
  const label = svg("text",{x:row.label[0],y:row.label[1],class:"map-label","data-label":row.id,"aria-hidden":"true"});
  get("map").append(label);
}

let highlighted;
drawMap = (frame, summary) => {
  if (highlighted !== state.area) {
    highlighted = state.area;
    const path = NAV_DATA.outlines?.[highlighted] ?? areas.get(highlighted)?.shape.getAttribute("d");
    selectionOutline.classList.remove("pulse");
    selectionOutline.setAttribute("d",path || "");
    if (path) {
      selectionOutline.getBoundingClientRect();
      selectionOutline.classList.add("pulse");
    }
  }
  const historical = frame.mode === "past";
  get("map-caption").textContent = isReference() ? "選択週の外部資料（合成）" : historical ? "選択週の合成実績・観察された種数" : "選択週の合成候補・複数年の記録がある種数";
  if (live) get("map-caption").textContent = !NAV_DATA.detail ? "個人確認ZIPでは地域別の内訳を省いています。" :
    isReference() ? "外部資料は市町村に割り当てません。" : historical ? "記事の地域別・観察種数" : "市域・県域からの候補種数（観察実績とは異なります）";
  const amounts = new Map();
  for (const row of NAV_BOUNDARIES) {
    const local = live && isReference() ? {supported:false,primary:0} : laneSummary(frame, row.id, state.focus, allowed());
    const {shape,title} = areas.get(row.id);
    const active = row.id === state.area || row.parent === state.area;
    const tone = !local.supported ? "lack" : local.primary === 0 ? "zero" : local.primary <= 2 ? "low" : "high";
    shape.setAttribute("class", "map-area " + tone + (active ? " active" : ""));
    shape.setAttribute("aria-pressed", String(active));
    const desc = row.name + " " + countText(local, historical);
    shape.setAttribute("aria-label", desc);
    title.textContent = desc;
    amounts.set(row.id, local);
  }
  for (const label of get("map").querySelectorAll(".map-label")) {
    const local = amounts.get(label.dataset.label);
    label.classList.toggle("selected-map-label",label.dataset.label===state.area);
    label.textContent = regionName(label.dataset.label) + " " + (local.supported ? local.primary : "–");
  }
  get("map-selection").replaceChildren(make("strong",selectedArea()),document.createTextNode(" · "+countText(summary,historical)));
};
}

// REGIONAL-END

// The four views share a species-only renderer. A failed local asset leaves
// the original illustration in place without changing the dimensions.
function portrait(kind, specimen = document.createElement("div")) {
  if (!specimen.classList.contains("specimen")) {
    specimen.className = "specimen";
    for (let i = 0; i < 3; i++) specimen.append(document.createElement("i"));
  }
  if (!live) specimen.classList.add(kind.form, kind.tone);
  specimen.setAttribute("aria-hidden","true");
  if (!kind.guide || (live && !NAV_REPRESENTATIVE_PHOTOS[kind.id])) {
    specimen.replaceChildren();
    specimen.classList.add("unavailable-photo");
    specimen.textContent = live && kind.guide ? "写真は図鑑へ" : "写真なし";
    specimen.removeAttribute("aria-hidden");
    return specimen;
  }
  const photo = NAV_REPRESENTATIVE_PHOTOS[kind.id];
  if (typeof photo !== "string" || !/^representative-photos\/[a-z0-9-]+\.jpg$/.test(photo)) return specimen;
  const img = document.createElement("img");
  img.alt = kind.name + "の代表写真";
  img.className = "representative-photo";
  img.loading = "lazy";
  img.decoding = "async";
  img.addEventListener("load", () => {
    specimen.classList.add("has-photo");
    specimen.removeAttribute("aria-hidden");
  }, {once:true});
  img.addEventListener("error", () => { img.remove(); if(live){specimen.replaceChildren("写真なし");specimen.classList.add("unavailable-photo");}}, {once:true});
  img.src = photo;
  specimen.append(img);
  return specimen;
}

function star(kind) {
  const button = make("button","");
  button.type = "button";
  button.className = "species-star";
  button.dataset.favorite = kind.id;
  button.addEventListener("click", event => {
    event.stopPropagation();
    favorite.set(kind.id,NavFavorites.active(kind.id,favorite.overrides,auto) ? "exclude" : "include");
    updateFavorites();
    if (!button.isConnected) get("favorite-only").focus();
  });
  updateStar(button,kind);
  return button;
}

function updateStar(button,kind) {
  const on = NavFavorites.active(kind.id,favorite.overrides,auto);
  button.textContent = on ? "★" : "☆";
  button.setAttribute("aria-label",kind.name + "のお気に入り");
  button.setAttribute("aria-pressed",String(on));
  button.title = favorite.overrides.has(kind.id) ? "発生ナビで設定" : auto.has(kind.id) ? "写真のお気に入りから連動" : "お気に入り";
}

const allowed = () => state.favoriteOnly ? favoriteIndexes : null;
const noFavorites = () => state.favoriteOnly && favoriteIndexes.size === 0;
function updateFavorites() {
  auto = localDemo && get("mock-photos").checked
    ? NavFavorites.automatic(JSON.stringify({[mockPhoto+"?width=500"]:true}), new Map([[mockPhoto,"shiitake"]]))
    : NavFavorites.automatic(favorite.photos(),photoIndex);
  favoriteIndexes = new Set(NAV_SPECIES.flatMap((kind,i) =>
    NavFavorites.active(kind.id,favorite.overrides,auto) ? [i] : []));
  get("favorite-status").textContent = bridgeStatus +
    (favorite.persistent ? "" : " 保存できないため、この画面を閉じるまでの設定です。");
  const select = get("favorite-reset-species"), last = select.value;
  select.replaceChildren();
  for (const kind of NAV_SPECIES) {
    if (favorite.overrides.has(kind.id)) addOption(select, kind.name, kind.id);
  }
  if (favorite.overrides.has(last)) select.value = last;
  select.disabled = get("favorite-reset").disabled = select.options.length === 0;
  if (state.favoriteOnly) render();
  for (const button of document.querySelectorAll("[data-favorite]")) {
    updateStar(button,NAV_SPECIES.find(kind => kind.id === button.dataset.favorite));
  }
}

function fillCards(container, frame, summary, limit = Infinity) {
  const actual = frame.mode === "past" || frame.mode === "month";
  container.replaceChildren();
  for (const [index,item] of summary.entries.slice(0,limit).entries()) {
    const kind = NAV_SPECIES[item.i];
    const card = get("card-template").content.cloneNode(true);
    const picture = portrait(kind, card.querySelector(".specimen"));
    picture.parentElement.append(star(kind));
    card.querySelector("h3").textContent = kind.name;
    if (live) live.card(card,kind,item,index+1);
    else card.querySelector(".card-stat").textContent = item.source === "literature" ? "文献参考（模擬） · 観察記録なし"
      : item.source === "external" ? "外部標本（模擬） · " + item.count + "日 / " + (item.years ?? 1) + "年"
      : frame.mode === "month" ? "観察記録 " + item.count + "件" : item.tier === "actual" ? "観察 " + item.count + "日" :
      (item.tier === "repeat" ? "複数年 · " + item.years + "年の記録" : "参考 · 1年のみの記録");
    if (!live && kind.habitat && !actual) {
      const evidence = make("p",kind.habitat + " · 生育環境の表示例");
      evidence.className = "card-stat";
      card.querySelector(".card-body").append(evidence);
    }
    guideLink(card.querySelector("a"), kind);
    container.append(card);
  }
  if (!summary.entries.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = noFavorites() ? "お気に入りのキノコがまだありません。"
      : !summary.supported ? (frame.mode === "month" ? "この地域・年・月の資料が不足しています。" : "この地域と週の資料が不足しています。")
      : actual ? "記録なし · 選択条件に合う観察記録がありません。" : "選択した条件に該当する候補はありません。候補の範囲を広げると全順位を確認できます。";
    container.append(empty);
  }
}

function renderCards(frame, summary) {
  const actual = frame.mode === "past";
  const desc = selectedArea() + " · " + countText(summary, actual) +
    (state.focus === null ? "" : " · " + NAV_SPECIES[state.focus].name);
  get("results-heading").textContent = isReference() ? (actual ? "外部標本の採集記録" : "参考候補") : actual ? "観察されたキノコ" : "観察候補";
  get("basis").textContent = desc + (live && !actual ? " · 表示中の順番で表示" : "");
  if (get("map-species-caption")) get("map-species-caption").textContent = desc;
  if (state.view === "cards") fillCards(get("cards"), frame, summary);
  if (state.view === "map") fillCards(get("map-cards"), frame, summary);
  if (state.view === "trend") {
    get("weekly-heading").textContent = isReference() ? "この週の外部資料" : actual ? "この週に観察されたキノコ" : "この週に見られそうなキノコ";
    const total = summary.entries.length;
    get("weekly-count").textContent = selectedArea() + (live?" · ":" · 合成記録 · ") + countText(summary, actual) +
      (total > WEEK_LIMIT ? "（カードは上位" + WEEK_LIMIT + "／" + total + "種）" : "");
    get("show-all").hidden = total === 0;
    fillCards(get("weekly-cards"), frame, summary, WEEK_LIMIT);
  }
}

function chartText(canvas, value, x, y, attrs={}) {
  const text=svg("text",{x,y,...attrs});
  text.textContent=value;
  canvas.append(text);
}
function countChart(host, label, values) {
  const width=Math.max(host.clientWidth,250), left=34, right=width-16;
  const top=44, bottom=168;
  const max=Math.max(1,...values.filter(v=>v!==null));
  const unit=10**Math.floor(Math.log10(Math.max(1,max/4)));
  const step=[1,2,5,10].find(n=>n*unit>=max/4)*unit;
  const ceiling=Math.max(step*2,Math.ceil(max/step)*step);
  const y=n=>bottom-n*(bottom-top)/ceiling;
  const canvas=svg("svg",{viewBox:`0 0 ${width} 220`,role:"img","aria-label":label});
  chartText(canvas,"種数（種）",4,15,{"class":"axis-title"});
  for(let n=0;n<=ceiling;n+=step){
    canvas.append(svg("line",{x1:left,x2:right,y1:y(n),y2:y(n),class:"grid-line"}));
    chartText(canvas,n,left-7,y(n)+4,{"text-anchor":"end"});
  }
  return {canvas,left,right,top,bottom,y};
}
function renderTrend() {
  const points=graphSteps.map(offset=>{
    const frame=selectedFrame(offset);
    const out=laneSummary(frame,state.area,state.focus,allowed());
    return {offset,frame,value:out.supported?out.primary:null,available:frame.start<=frame.end};
  });
  const host=get("trend");
  const {canvas,left,right,top,bottom,y}=countChart(host,"週ごとの観察種数と候補種数",points.map(p=>p.value));
  const x=i=>left+i*(right-left)/(points.length-1);
  const current=points.findIndex(p=>p.offset===state.offset), base=points.findIndex(p=>p.offset===0);
  const unknown=live && !NAV_DATA.detail?"資料なし・非表示":"資料不足";
  const label=p=>!p.available?"対象外":p.value===null?
    (live && NAV_DATA.daily && p.frame.mode==="past" && p.frame.start>stamp(NAV_DATA.sourceDate || NAV_DATA.asOf)?"収録期間外":unknown):p.value+"種";
  canvas.append(svg("line",{x1:x(base),x2:x(base),y1:top-16,y2:bottom,class:"today-line"}),
    svg("line",{x1:x(current),x2:x(current),y1:top-16,y2:bottom,class:"week-line"}));
  points.forEach((p,i)=>{
    const prev=points[i-1],type=p.frame.mode==="past"?"past":"candidate";
    if(p.value===null || !p.available) return;
    if(prev?.available && prev.value!==null && (prev.frame.mode==="past")===(type==="past")){
      canvas.append(svg("line",{x1:x(i-1),x2:x(i),y1:y(prev.value),y2:y(p.value),class:"series "+type}));
    }
  });
  points.forEach((p,i)=>{
    const day=new Date(p.frame.start);
    const attrs={"text-anchor":"middle",class:i===current?"point-selected":i===base?"point-base":""};
    chartText(canvas,(day.getUTCMonth()+1)+"/"+day.getUTCDate(),x(i),host.clientWidth<360 && i%2 ? 207 : 191,attrs);
    if(!p.available || p.value===null) {
      chartText(canvas,p.available?"—":"×",x(i),bottom-7,{...attrs,class:"point-missing"});
      return;
    }
    canvas.append(svg("circle",{cx:x(i),cy:y(p.value),r:i===current?5:3,class:"dot "+(p.frame.mode==="past"?"past":"candidate")}));
    chartText(canvas,p.value,x(i),y(p.value)-11,{...attrs,class:(attrs.class+" point-value").trim(),"data-offset":p.offset});
  });
  const selected=points[current];
  trendSlider.value=state.offset;
  trendSlider.setAttribute("aria-valuetext",periodLabel(selected.frame)+" · "+label(selected));
  get("trend-selection").textContent="選択週 "+periodLabel(selected.frame)+" · "+label(selected);
  get("trend-missing").textContent="— "+unknown+"　× 対象外　0 条件に該当する種なし";
  host.replaceChildren(canvas);
}

function make(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  return node;
}

function renderPreview(values) {
  const panel = get("calendar-preview");
  panel.hidden = state.preview === null;
  if (!state.preview) return;
  const {i,month} = state.preview;
  const kind = NAV_SPECIES[i], row = values[i];
  get("preview-photo").replaceChildren(portrait(kind),star(kind));
  get("preview-name").textContent = kind.name;
  get("preview-scope").textContent = selectedArea() + " · " + state.calendarYear + "年" +
    (month === null ? "" : (month+1) + "月") + " · " + evidenceLabel();
  const selected = month === null ? row : [row[month]];
  const count = selected.reduce((sum, cell) => sum+cell.count,0);
  get("preview-record").textContent = !selected.some(cell => cell.known)
    ? "資料不足 · この期間の地域記録が不足しています。"
    : count ? (isReference() ? "標本の採集記録 " : "観察記録 ") + count + "件" : "記録なし · この種の観察記録がありません。";
  guideLink(get("preview-link"),kind);
}

function selectPreview(i, month) {
  state.month = null;
  state.monthLimit = PAGE_SIZE;
  state.preview = {i,month};
  if (month === null) state.focus = state.focus === i ? null : i;
  render();
  get("calendar-preview").focus();
}

function calendarMovePage(step) {
  state.calendarPage += step;
  renderCalendar();
}

function renderCalendar() {
  const key = state.lane + ":" + state.area + ":" + state.calendarYear;
  if (calendarCache?.key !== key) {
    calendarCache = {key,values:live ? live.calendar(isReference(),state.area,state.calendarYear) : calendar(isReference() ? referenceEvents : events,today,state.area,state.calendarYear,NAV_SPECIES.length)};
  }
  const values = calendarCache.values;
  const root = get("calendar"), scrolled = root.scrollLeft;
  get("calendar-caption").textContent = selectedArea() + " · " + state.calendarYear + "年 · " + evidenceLabel();
  const query = get("search").value.trim().normalize("NFKC");
  const visible = NAV_SPECIES.map((kind,i) => [kind,i]).filter(([kind,i]) =>
    eligible(kind) && kind.name.normalize("NFKC").includes(query) && (!state.favoriteOnly || favoriteIndexes.has(i)));
  if (state.preview && !visible.some(([,i]) => i === state.preview.i)) state.preview = null;
  const last = Math.max(0,Math.ceil(visible.length/PAGE_SIZE)-1);
  state.calendarPage = Math.max(0,Math.min(state.calendarPage,last));
  const start = state.calendarPage * PAGE_SIZE;
  const table = document.createElement("table");
  table.setAttribute("aria-label","キノコ別の月別観察件数");
  const heading = table.createTHead().insertRow();
  const first = make("th","代表写真・キノコ");
  first.scope = "col"; heading.append(first);
  for (let month=0; month<12; month++) {
    const th = make("th",""), button = make("button",(month+1)+"月");
    th.scope = "col"; button.dataset.monthHeader = month+1;
    button.setAttribute("aria-pressed",String(state.month===month));
    button.addEventListener("click", () => {
      state.month = state.month === month ? null : month;
      state.monthLimit = PAGE_SIZE;
      state.preview = null;
      renderCalendar();
      if (state.month === null) {
        get("calendar").querySelector('[data-month-header="' + (month+1) + '"]').focus();
      } else {
        get("month-list").focus();
      }
    });
    th.append(button); heading.append(th);
  }
  const body = table.createTBody();
  for (const [kind,i] of visible.slice(start,start+PAGE_SIZE)) {
    const line = body.insertRow(), header = make("th","");
    header.scope = "row";
    const control = make("button","");
    control.className = "calendar-species";
    control.setAttribute("aria-label",kind.name);
    control.append(portrait(kind),make("span",kind.name));
    control.setAttribute("aria-pressed",String(state.preview?.i === i && state.preview.month === null));
    control.dataset.calSpecies = i;
    control.addEventListener("click", () => selectPreview(i,null));
    const cellHeader = make("div","");
    cellHeader.className = "calendar-label";
    cellHeader.append(control);
    header.append(cellHeader);
    line.append(header);
    values[i].forEach((cell,month) => {
      const td = line.insertCell();
      td.className = !cell.known ? "lack" : cell.count === 0 ? "zero" : cell.count <= 2 ? "low" : "high";
      const label = kind.name + " " + (month+1) + "月 " + (!cell.known ? "資料不足" : cell.count === 0 ? "記録なし" : cell.count + "件");
      const button = make("button",cell.known ? (cell.count || "·") : "–");
      button.dataset.calMonth = month + 1;
      button.setAttribute("aria-label",label);
      button.setAttribute("aria-pressed",String(state.preview?.i === i && state.preview.month === month));
      button.title = label;
      button.addEventListener("click", () => selectPreview(i,month));
      td.append(button);
    });
  }
  root.replaceChildren(table);
  if (!body.rows.length) root.append(make("p",noFavorites()
    ? "お気に入りのキノコがまだありません。" : "一致するキノコがありません。"));
  root.scrollLeft = scrolled;
  get("calendar-paging").hidden = last === 0;
  get("cal-prev").disabled = state.calendarPage === 0;
  get("cal-next").disabled = state.calendarPage === last;
  get("cal-range").textContent = (start + 1) + "〜" + Math.min(start+PAGE_SIZE,visible.length) + "／" + visible.length + "種";
  renderPreview(values);
  renderMonth(values,visible);
}

function renderMonth(values,visible) {
  const selected = state.month;
  get("month-list").hidden = selected===null;
  if (selected===null) return;
  const results = visible.map(([,i])=>({i,count:values[i][selected].count,tier:"actual",source:isReference() ? "external" : "blog"}))
    .filter(row=>row.count>0).sort((a,b)=>b.count-a.count || a.i-b.i);
  get("month-heading").textContent = (selected+1)+(isReference() ? "月に採集記録のあるキノコ" : "月に観察されたキノコ");
  get("month-scope").textContent = selectedArea()+" · "+state.calendarYear+"年 · "+evidenceLabel()+" · "+results.length+"種";
  get("month-more").hidden = results.length<=state.monthLimit;
  fillCards(get("month-cards"),{mode:"month"},
    {entries:results,supported:values.some(row=>row[selected].known)},state.monthLimit);
}

// PERSONAL-BEGIN
const navKey = live ? "kinoko_v5_navigation_"+NAV_DATA.version : "kinoko_v41_navigation";
function restoreNavigation() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(navKey));
    if (!saved) return;
    for (const key of ["area","focus","offset","level","annualIndex","archive","view","calendarYear","calendarPage","preview","month","monthLimit","favoriteOnly","lane","photoStatus"]) {
      if (Object.hasOwn(saved,key)) state[key] = saved[key];
    }
    if(live && NAV_DATA.daily && saved.clock!==today){state.archive="";state.offset=0;state.annualIndex=null;}
    get("lane").value=state.lane;
    get("photo-status").value=state.photoStatus;
    get("favorite-only").checked=state.favoriteOnly;
    if(saved.picked) state.picked=picker.value=saved.picked;
    get("search").value=saved.search || "";
  } catch {}
}
if(live) get("local-portal").addEventListener("change",async event=>{
  const file=event.target.files[0];
  photoIndex=new Map();
  try {
    if(!file || file.size>30000000) throw Error();
    const bytes=await file.arrayBuffer();
    const digest=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),b=>b.toString(16).padStart(2,"0")).join("");
    if(digest!==NAV_DATA.portalHash) throw Error();
    photoIndex=NavFavorites.photoIndex(JSON.parse(new TextDecoder().decode(bytes)),NAV_SPECIES);
    bridgeStatus="照合しました。同じ保存領域にある写真の★だけを引き継ぎます。";
  } catch {bridgeStatus="版が一致しないか、読み取れません。写真の★は引き継ぎません。";}
  event.target.value="";
  updateFavorites();
});
function diaryTarget(frame) {
  const link=get("diary-link");
  if (!link) return;
  try { sessionStorage.setItem(navKey,JSON.stringify({...state,clock:today,picked:state.picked,search:get("search").value})); } catch {}

  if (live) {
    const date=!NAV_DATA.daily && state.archive && !state.offset ? state.picked : iso(frame.start);
    const args=new URLSearchParams({scope:state.area,date,mode:frame.mode,version:NAV_DATA.version,level:state.level,lane:state.lane,
      visible:laneSummary(frame,state.area,state.focus,allowed()).entries.map(r=>NAV_SPECIES[r.i].id).join(",")});
    link.href=frame.start<=frame.end ? "diary.html#"+args : "diary.html";
    return;
  }
  const base=baseSummary(events,frame,state.area);
  const included=new Set(base.entries.map(row=>row.i));
  const references=baseSummary(referenceEvents,frame,state.area).entries.filter(row=>!included.has(row.i));
  const refIDs=new Set(references.map(row=>row.i));
  const season=monthOf(frame.start)+1;
  const candidates=[
    ...base.entries.map(row=>({species:NAV_SPECIES[row.i].id,source:"blog"})),
    ...references.map(row=>({species:NAV_SPECIES[row.i].id,source:"external"})),
    ...(frame.mode === "past" ? [] : NAV_DATA.literature).filter(i=>!included.has(i)&&!refIDs.has(i)&&NAV_SPECIES[i].months.includes(season))
      .map(i=>({species:NAV_SPECIES[i].id,source:"literature"}))
  ];
  const params=new URLSearchParams({date:iso(frame.start),scope:state.area,retrospective:frame.mode === "past" ? "yes" : "no",candidates:JSON.stringify(candidates)});
  link.href="diary.html#"+params;
}
restoreNavigation();
// PERSONAL-END
function render(reason) {
  const frame = selectedFrame();
  const result = laneSummary(frame,state.area,state.focus,allowed());
  get("lane-help").textContent = isReference()
    ? frame.mode === "past" ? "選択した地域・時期の外部標本の記録から、同じ地域・時期のブログ観察記録に含まれる種を除いて表示します。"
      : "博物館の標本記録や文献をもとに、ブログの観察記録だけでは候補に挙がらなかったキノコを表示します。"
    : frame.mode === "past" ? "選択した地域・時期にブログで観察されたキノコを表示します。"
      : "このブログの過去の観察記録をもとに、選択した地域・時期の発生候補を表示します。";
  // PERSONAL-BEGIN
  if (live) {
    const historical=frame.mode==="past";
    const clock=get("clock-date");
    clock.hidden=!NAV_DATA.daily;
    clock.textContent="今日（日本時間） "+today;
    get("lane-help").textContent=isReference() ?
      (historical ? "全国の標本集計です。選択地域での観察を示しません。" :
      "ブログ候補を除いた国内標本・図鑑の参考順位です。末尾は未掲載の研究用候補です。市町村での実績を示しません。") :
      (historical ? "撮影日と記事の観察日が一致した記録です。" : "過去の観察時期に近い順です。順位は発生確率を示しません。");
    if (!NAV_DATA.detail) get("lane-help").textContent+=" 地域内訳と3種未満の週・月のブログ実績は省略しています。";
    else if (!live.coverage(state.area)) get("lane-help").textContent+=" この地域の候補は資料不足です。";
    if(NAV_DATA.daily && historical && frame.start>stamp(NAV_DATA.sourceDate || NAV_DATA.asOf)) get("lane-help").textContent+=" この週は資料の収録期間外です。観察実績は不明です。";
  }
  if (live) {
    get("season-control").hidden=isReference() || frame.mode==="past";
    const note=get("highlight-note");
    const highlights=live.summary(frame,state.area,false,null,null,"highlight");
    note.hidden=get("season-control").hidden || !highlights.supported || highlights.primary>0;
    note.textContent="注目候補は0種です。同時期の観察が複数そろっていません。季節候補もご覧ください。";
    get("season-level").value=state.level;
    if (!get("season-control").hidden) get("lane-help").textContent+=" 注目は同時期の複数観察、季節候補は最も近い記録が前後56日以内です。";
  }
  diaryTarget(frame);
  // PERSONAL-END
  const mode = {past:"過去実績",now:"現在の観察候補",future:"将来の観察候補"}[frame.mode];
  get("mode").textContent = isReference()
    ? (frame.mode === "past" ? "外部標本の採集記録" : "外部資料の参考候補") : mode;
  get("period").textContent = periodLabel(frame);
  get("center-label").textContent = state.archive ? "選択日" : baseLabel;
  get("future-label").textContent = state.archive ? "後の週" : "将来候補";
  if (region) region.value = state.area;
  if (get("calendar-region")) get("calendar-region").value = state.area;
  get("species").value = state.focus ?? "";
  slider.value = state.offset;
  slider.setAttribute("aria-valuetext",periodLabel(frame));
  get("calendar-year").value = state.calendarYear;
  document.querySelector(".dashboard").dataset.view = state.view;
  get("results").hidden = state.view !== "cards";
  if (get("map-pane")) get("map-pane").hidden = state.view !== "map";
  get("trend-pane").hidden = state.view !== "trend";
  document.querySelectorAll(".views [role=tab]").forEach(button => {
    const selected = button.dataset.view === state.view;
    button.setAttribute("aria-selected", String(selected));
    button.tabIndex = selected ? 0 : -1;
  });
  if (state.view === "map") drawMap(frame,result);
  renderCards(frame,result);
  if (state.view === "trend") {
    renderTrend();
    if (live) renderSeasonYear();
    if (reason !== "week") renderCalendar();
  }
}
region?.addEventListener("change", () => setArea(region.value));
get("calendar-region")?.addEventListener("change", event => setArea(event.target.value));
get("lane").addEventListener("change", event => {
  state.lane = event.target.value; state.calendarPage = 0; state.preview = null;
  if (live && !state.archive) {
    const bins=NAV_DATA.counts[isReference()?"national":state.area] || {};
    const years=Object.keys(bins).filter(key=>!key.startsWith("w")).map(key=>Number(key.slice(0,4)));
    if (years.length && !years.includes(state.calendarYear)) state.calendarYear=Math.max(...years);
  }
  render();
});
function renderSeasonYear() {
  const samples=live.annual(yearOf(stamp(today)));
  if(!samples?.length) return;
  const section=get("season-year");
  section.hidden=false;
  const menu=get("season-week");
  const index=state.annualIndex ?? Math.max(0,samples.findLastIndex(x=>x.date<=today));
  const seasonYear=samples[0].date.slice(0,4);
  if(menu.dataset.year!==seasonYear){
    menu.dataset.year=seasonYear;
    menu.replaceChildren();
    samples.forEach((x,i)=>addOption(menu,md(stamp(x.date))+" の週",i));
    const grid=get("season-months");grid.replaceChildren();
    for(let month=0;month<12;month++){
      const rows=samples.filter(row=>monthOf(stamp(row.date))===month);
      const range=level=>{
        const counts=rows.map(row=>row.normal.filter(k=>live.includes(row.stages[k],level)).length);
        const min=Math.min(...counts), max=Math.max(...counts);
        return min===max ? min : min+"〜"+max;
      };
      const item=make("p","");
      item.append(make("strong",(month+1)+"月"),make("span","季節 "+range("season")+"種 · 注目 "+range("highlight")+"種"));
      grid.append(item);
    }
  }
  menu.value=index;
  const host=get("season-chart");
  const totals=samples.map(row=>Object.values(row.stages).reduce((counts,stage)=>{
    if(stage==="highlight") counts.highlight++;
    if(stage!=="all") counts.season++;
    return counts;
  },{season:0,highlight:0}));
  const {canvas,left,right,top,bottom,y}=countChart(host,"年間の季節候補と注目候補の種数",totals.map(t=>t.season));
  const x=i=>left+i*(right-left)/(samples.length-1);
  canvas.append(svg("line",{x1:x(index),x2:x(index),y1:top-10,y2:bottom,class:"week-line"}));
  for(const level of ["season","highlight"]){
    const points=totals.map((r,i)=>x(i)+","+y(r[level])).join(" ");
    canvas.append(svg("polyline",{points,fill:"none",class:"series "+(level==="season"?"candidate":"highlight")}));
    canvas.append(svg("circle",{cx:x(index),cy:y(totals[index][level]),r:4,class:"dot "+(level==="season"?"candidate":"highlight")}));
  }
  for(const [i,r] of samples.entries()){
    if(samples[i-1]?.date.slice(0,7)===r.date.slice(0,7)) continue;
    const month=Number(r.date.slice(5,7));
    chartText(canvas,month+(host.clientWidth<490?"":"月"),x(i),191,{"text-anchor":"middle"});
  }
  host.replaceChildren(canvas);
  const sample=samples[index];
  const rows=sample.normal.map((id,i)=>({i:NAV_SPECIES.findIndex(s=>s.id===id),rank:i+1,source:"blog",highlight:sample.stages[id]==="highlight"}));
  const preview=rows.filter(r=>live.includes(sample.stages[NAV_SPECIES[r.i].id],state.level));
  const attention=Object.values(sample.stages).filter(stage=>stage==="highlight").length;
  const season=Object.values(sample.stages).filter(stage=>stage!=="all").length;
  get("season-count").textContent=md(stamp(sample.date))+" の週・全地域 · 注目 "+attention+"種 · 季節 "+season+"種 · 全順位 "+rows.length+"種";
  fillCards(get("season-cards"),{mode:"climatology"},{entries:preview,supported:rows.length>0},6);
}
window.addEventListener("resize",()=>{
  if(state.view==="trend"){renderTrend();if(live) renderSeasonYear();}
});
get("season-week").addEventListener("change",event=>{state.annualIndex=Number(event.target.value);renderSeasonYear();});
get("season-level").addEventListener("change",event=>{state.level=event.target.value;render();});
get("photo-status").addEventListener("change", event => {
  state.photoStatus = event.target.value; state.calendarPage = 0; render();
});
slider.addEventListener("input", () => setWeek(Number(slider.value)));
trendSlider.addEventListener("input", () => setWeek(Number(trendSlider.value)));
get("species").addEventListener("change", event => { state.focus = event.target.value === "" ? null : Number(event.target.value); render(); });
get("search").addEventListener("input", () => { state.calendarPage = 0; render(); });
get("cal-prev").addEventListener("click", () => calendarMovePage(-1));
get("cal-next").addEventListener("click", () => calendarMovePage(1));
get("show-all").addEventListener("click", () => {
  get("tab-cards").click();
  get("tab-cards").focus();
});
get("calendar-year").addEventListener("change", event => { state.calendarYear = Number(event.target.value); renderCalendar(); });
function refreshToday() {
  if(!live || !NAV_DATA.daily || today===jst()) return;
  today=jst();state.annualIndex=null;
  const currentYear=yearOf(stamp(today)), years=get("calendar-year");
  if(![...years.options].some(option=>Number(option.value)===currentYear))
    years.prepend(new Option(currentYear+"年",currentYear));
  picker.max=iso(stamp(today)-DAY);
  render();
}
if(live && NAV_DATA.daily){
  setInterval(refreshToday,30000);
  window.addEventListener("pageshow",refreshToday);
  window.addEventListener("focus",refreshToday);
}
get("reset").addEventListener("click", () => { state.archive = ""; state.offset = 0; refreshToday();render(); });
get("archive").addEventListener("submit", event => {
  event.preventDefault(); state.picked=picker.value; state.archive = live ? iso(live.anchor(stamp(picker.value))) : picker.value; state.offset = 0;
  state.calendarYear = Number(picker.value.slice(0,4)); render();
});
const tabs = Array.from(document.querySelectorAll(".views [role=tab]"));
tabs.forEach((button, i) => {
  button.addEventListener("click", () => { state.view = button.dataset.view; render(); });
  button.addEventListener("keydown", event => {
    const target = {ArrowRight:(i+1)%tabs.length, ArrowLeft:(i+tabs.length-1)%tabs.length, Home:0, End:tabs.length-1}[event.key];
    if (target === undefined) return;
    event.preventDefault(); tabs[target].click(); tabs[target].focus();
  });
});
get("month-list").tabIndex = -1;
get("month-more").addEventListener("click", () => {
  const prior=state.monthLimit;
  state.monthLimit+=PAGE_SIZE;
  renderCalendar();
  get("month-cards").querySelectorAll("article")[prior]?.querySelector("button")?.focus();
});
get("favorite-only").addEventListener("change",event=>{
  state.favoriteOnly=event.target.checked; state.calendarPage=0; state.monthLimit=PAGE_SIZE; render();
});
get("favorite-reset").addEventListener("click",()=> {
  favorite.set(get("favorite-reset-species").value,null);
  updateFavorites();
});
if(live && !NAV_DATA.detail) {
  for (const menu of [region,get("calendar-region")]) {
    menu.replaceChildren(new Option("全地域の合計","all")); menu.disabled=true;
  }
  tabs.splice(tabs.indexOf(get("tab-map")),1);get("tab-map").remove();
  get("map-pane").remove();
}
get("mock-wrap").hidden = !localDemo;
get("mock-photos").addEventListener("change",updateFavorites);
function refreshFavorites(){ favorite.refresh(); updateFavorites(); }
window.addEventListener("storage",event=>{
  if (event.key===null || event.key===NavFavorites.KEY || event.key===NavFavorites.PHOTO_KEY) refreshFavorites();
});
window.addEventListener("pageshow",refreshFavorites);
window.addEventListener("focus",refreshFavorites);
refreshFavorites();
render();
