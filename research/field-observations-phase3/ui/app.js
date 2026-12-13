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
const today = live ? NAV_DATA.asOf : jst();
const baseLabel = live ? "基準日" : "今日";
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
  for (const item of summary.entries.slice(0,limit)) {
    const kind = NAV_SPECIES[item.i];
    const card = get("card-template").content.cloneNode(true);
    const picture = portrait(kind, card.querySelector(".specimen"));
    picture.parentElement.append(star(kind));
    card.querySelector("h3").textContent = kind.name;
    if (live) live.card(card,kind,item);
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
  get("basis").textContent = desc;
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

function renderTrend() {
  const points = graphSteps.map(offset => {
    const frame = period(today, offset, state.archive);
    const out = laneSummary(frame, state.area, state.focus, allowed());
    return {offset, frame, value:out.supported ? out.primary : null, available:frame.start <= frame.end};
  });
  const max = Math.max(2, ...points.map(p => p.value || 0));
  const x = offset => 35 + (offset + 4) * 53;
  const y = count => 151 - count * 112 / max;
  const canvas = svg("svg",{viewBox:"0 0 500 172",role:"img","aria-label":isReference() ? "週別の外部資料の種数" : "週別の観察種数と複数年候補種数の推移"});
  const text = (value, tx, ty, klass) => {
    const node = svg("text",{x:tx,y:ty,class:klass}); node.textContent = value; canvas.append(node);
  };
  for (const mark of [0,max]) {
    canvas.append(svg("line",{x1:29,x2:468,y1:y(mark),y2:y(mark),class:"grid-line"}));
    text(mark,8,y(mark)+4,"chart-label");
  }
  canvas.append(svg("line",{x1:x(0),x2:x(0),y1:22,y2:151,class:"today-line"}));
  text(state.archive ? "選択日" : baseLabel, x(0)-12, 15, "chart-label");
  canvas.append(svg("line",{x1:x(state.offset),x2:x(state.offset),y1:21,y2:151,class:"week-line"}));
  points.forEach((p, i) => {
    const prev = points[i-1], kind = p.frame.mode === "past" ? "past" : "candidate";
    if (p.value === null) return;
    if (prev && prev.value !== null && (prev.frame.mode === "past") === (kind === "past")) {
      canvas.append(svg("line",{x1:x(prev.offset),x2:x(p.offset),y1:y(prev.value),y2:y(p.value),class:"series "+kind}));
    }
    canvas.append(svg("circle",{cx:x(p.offset),cy:y(p.value),r:p.offset===state.offset ? 6 : 4,class:"dot "+kind}));
  });
  const ticks = points.map(point => {
    const label = document.createElement("span");
    label.textContent = (monthOf(point.frame.start)+1) + "/" + new Date(point.frame.start).getUTCDate();
    label.classList.toggle("selected", point.offset === state.offset);
    label.classList.toggle("unavailable", !point.available);
    return label;
  });
  get("trend-dates").replaceChildren(...ticks);
  const selected = points.find(p => p.offset === state.offset);
  trendSlider.value = state.offset;
  trendSlider.setAttribute("aria-valuetext", periodLabel(selected.frame) + " · " + (selected.value === null ? "資料不足" : selected.value + "種"));
  get("trend-selection").textContent = periodLabel(selected.frame) + " · " + (selected.value === null ? "資料不足" : selected.value + "種");
  get("trend").replaceChildren(canvas);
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
  try { sessionStorage.setItem(navKey,JSON.stringify({...state,picked:state.picked,search:get("search").value})); } catch {}

  if (live) {
    const date=state.archive && !state.offset ? state.picked : iso(frame.start);
    const args=new URLSearchParams({scope:state.area,date,version:NAV_DATA.version,level:state.level,lane:state.lane,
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
  const frame = period(today,state.offset,state.archive);
  const result = laneSummary(frame,state.area,state.focus,allowed());
  get("lane-help").textContent = isReference()
    ? frame.mode === "past" ? "選択した地域・時期の外部標本の記録から、同じ地域・時期のブログ観察記録に含まれる種を除いて表示します。"
      : "博物館の標本記録や文献をもとに、ブログの観察記録だけでは候補に挙がらなかったキノコを表示します。"
    : frame.mode === "past" ? "選択した地域・時期にブログで観察されたキノコを表示します。"
      : "このブログの過去の観察記録をもとに、選択した地域・時期の発生候補を表示します。";
  // PERSONAL-BEGIN
  if (live) {
    const historical=frame.mode==="past";
    get("lane-help").textContent=isReference() ?
      (historical ? "全国の標本集計です。選択地域での観察を示しません。" :
      "ブログ候補を除いた国内標本・図鑑の参考順位です。末尾は未掲載の研究用候補です。市町村での実績を示しません。") :
      (historical ? "撮影日と記事の観察日が一致した記録です。" : "過去の観察時期に近い順です。順位は発生確率を示しません。");
    if (!NAV_DATA.detail) get("lane-help").textContent+=" 地域内訳と3種未満の週・月のブログ実績は省略しています。";
    else if (!live.coverage(state.area)) get("lane-help").textContent+=" この地域の候補は資料不足です。";
  }
  if (live) {
    get("season-control").hidden=isReference() || frame.mode==="past";
    get("season-level").value=state.level;
    if (!get("season-control").hidden) get("lane-help").textContent+=" 注目は同時期の複数観察、季節候補は最も近い記録が前後56日以内です。";
  }
  diaryTarget(frame);
  // PERSONAL-END
  const mode = {past:"過去実績",now:live?"基準週の観察候補":"現在の観察候補",future:"将来の観察候補"}[frame.mode];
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
  const samples=NAV_DATA.annual;
  if(!samples?.length) return;
  const section=get("season-year");
  section.hidden=false;
  const menu=get("season-week");
  const index=state.annualIndex ?? Math.max(0,samples.findLastIndex(x=>x.date<=today));
  if(!menu.options.length) {
    samples.forEach((x,i)=>addOption(menu,md(stamp(x.date))+" の週",i));
    const canvas=svg("svg",{viewBox:"0 0 560 150", role:"img","aria-label":"1月から12月の週ごとの季節候補数"});
    const x=i=>30+i*510/(samples.length-1);
    const y=n=>114-96*n/Math.max(1,samples[0].normal.length);
    for(const level of ["all","season","highlight"]){
      const points=samples.map((r,i)=>x(i)+","+y(r.normal.filter(k=>live.includes(r.stages[k],level)).length)).join(" ");
      canvas.append(svg("polyline",{points,fill:"none",stroke:level==="all"?"#8d9e8a":"#275442",
        "stroke-width":level==="all"?1:2,"stroke-dasharray":level==="highlight"?"5 4":"none"}));
    }
    for(const [i,r] of samples.entries()){
      if(samples[i-1]?.date.slice(0,7)===r.date.slice(0,7)) continue;
      const label=svg("text",{x:x(i),y:139,"font-size":13});
      label.textContent=Number(r.date.slice(5,7))+"月";canvas.append(label);
    }
    get("season-chart").append(canvas);
    const grid=get("season-months");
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
  const sample=samples[index];
  const rows=sample.normal.map((id,i)=>({i:NAV_SPECIES.findIndex(s=>s.id===id),rank:i+1,source:"blog"}));
  const preview=rows.filter(r=>live.includes(sample.stages[NAV_SPECIES[r.i].id],state.level));
  const attention=Object.values(sample.stages).filter(stage=>stage==="highlight").length;
  const season=Object.values(sample.stages).filter(stage=>stage!=="all").length;
  get("season-count").textContent="全地域 · 注目 "+attention+"種 · 季節 "+season+"種 · 全順位 "+rows.length+"種";
  fillCards(get("season-cards"),{mode:"climatology"},{entries:preview,supported:rows.length>0},6);
}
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
get("reset").addEventListener("click", () => { state.archive = ""; state.offset = 0; render(); });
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
