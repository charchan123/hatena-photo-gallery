"use strict";

const { DAY, stamp, iso, jst, yearOf, monthOf, eventsFor, period, summarize, calendar } = Forecast;
const get = id => document.getElementById(id);
const svg = (tag, attrs) => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name,value] of Object.entries(attrs)) node.setAttribute(name, value);
  return node;
};
const today = jst();
const year = yearOf(stamp(today));
const state = {area:"all", focus:null, offset:0, archive:"", view:"cards", calendarYear:year - 1};
const events = eventsFor(NAV_PROFILES, NAV_SPECIES, year);
const PREF = {"19":"山梨県", "22":"静岡県"};
const region = get("region"), slider = get("week"), picker = get("archive-date");
const regionName = id => id === "all" ? "すべての地域" : PREF[id] || NAV_BOUNDARIES.find(row => row.id === id)?.name;
const graphSteps = [-4,-3,-2,-1,0,1,2,3,4];

function addOption(node, label, value) {
  node.add(new Option(label, value));
}
addOption(region, "すべての地域", "all");
for (const code of ["22", "19"]) {
  addOption(region, PREF[code] + " 全域", code);
  const group = document.createElement("optgroup");
  group.label = PREF[code] + "の市町村";
  for (const item of NAV_BOUNDARIES.filter(r => r.parent === code)) {
    group.append(new Option(item.name, item.id));
  }
  region.append(group);
}
NAV_SPECIES.forEach((kind,i) => addOption(get("species"), kind.name, i));
for (let y = year; y >= year - 3; y--) addOption(get("calendar-year"), y + "年", y);
picker.min = (year - 3) + "-01-01";
picker.max = iso(stamp(today) - DAY);
picker.value = (year - 1) + "-07-01";

function setWeek(offset) {
  state.offset = offset;
  render();
}
function setArea(area) {
  state.area = area;
  render();
}
function guideLink(anchor, kind) {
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
  return !summary.supported ? "資料不足" : actual ? count + "種の観察"
    : count + "種の候補" + (summary.entries.length > count ? "・参考" + (summary.entries.length - count) + "種" : "");
}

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
for (const row of NAV_BOUNDARIES.filter(row => row.label)) {
  const label = svg("text",{x:row.label[0],y:row.label[1],class:"map-label","data-label":row.id,"aria-hidden":"true"});
  get("map").append(label);
}

function renderMap(frame, summary) {
  const historical = frame.mode === "past";
  get("map-caption").textContent = historical ? "選択週の合成実績・観察された種数" : "選択週の合成候補・複数年の記録がある種数";
  const amounts = new Map();
  for (const row of NAV_BOUNDARIES) {
    const local = summarize(events, frame, row.id, state.focus);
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
    label.textContent = regionName(label.dataset.label) + " " + (local.supported ? local.primary : "–");
  }
  get("map-selection").textContent = regionName(state.area) + " · " + countText(summary, historical);
}

function renderCards(frame, summary) {
  const actual = frame.mode === "past";
  get("results-heading").textContent = actual ? "観察されたキノコ" : "観察候補";
  get("basis").textContent = regionName(state.area) + " · " + countText(summary, actual) +
    (state.focus === null ? "" : " · " + NAV_SPECIES[state.focus].name);
  get("cards").replaceChildren();
  for (const item of summary.entries) {
    const kind = NAV_SPECIES[item.i];
    const card = get("card-template").content.cloneNode(true);
    card.querySelector(".specimen").classList.add(kind.form, kind.tone);
    card.querySelector("h3").textContent = kind.name;
    card.querySelector(".card-stat").textContent = item.tier === "actual" ? "観察 " + item.count + "日" :
      (item.tier === "repeat" ? "複数年 · " + item.years + "年の記録" : "参考 · 1年のみの記録");
    const anchor = card.querySelector("a");
    guideLink(anchor, kind);
    get("cards").append(card);
  }
  if (!summary.entries.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = !summary.supported ? "この地域と週の資料が不足しています。" : "選択したキノコの観察記録はありません。";
    get("cards").append(empty);
  }
}

function renderTrend() {
  const points = graphSteps.map(offset => {
    const frame = period(today, offset, state.archive);
    const out = summarize(events, frame, state.area, state.focus);
    return {offset, frame, value:out.supported ? out.primary : null, available:frame.start <= frame.end};
  });
  const max = Math.max(2, ...points.map(p => p.value || 0));
  const x = offset => 35 + (offset + 4) * 53;
  const y = count => 151 - count * 112 / max;
  const canvas = svg("svg",{viewBox:"0 0 500 172",role:"img","aria-label":"週別の観察種数と複数年候補種数の推移"});
  const text = (value, tx, ty, klass) => {
    const node = svg("text",{x:tx,y:ty,class:klass}); node.textContent = value; canvas.append(node);
  };
  for (const mark of [0,max]) {
    canvas.append(svg("line",{x1:29,x2:468,y1:y(mark),y2:y(mark),class:"grid-line"}));
    text(mark,8,y(mark)+4,"chart-label");
  }
  canvas.append(svg("line",{x1:x(0),x2:x(0),y1:22,y2:151,class:"today-line"}));
  text(state.archive ? "選択日" : "今日", x(0)-12, 15, "chart-label");
  canvas.append(svg("line",{x1:x(state.offset),x2:x(state.offset),y1:21,y2:151,class:"week-line"}));
  points.forEach((p, i) => {
    const prev = points[i-1], kind = p.frame.mode === "past" ? "past" : "candidate";
    if (p.value === null) return;
    if (prev && prev.value !== null && (prev.frame.mode === "past") === (kind === "past")) {
      canvas.append(svg("line",{x1:x(prev.offset),x2:x(p.offset),y1:y(prev.value),y2:y(p.value),class:"series "+kind}));
    }
    canvas.append(svg("circle",{cx:x(p.offset),cy:y(p.value),r:p.offset===state.offset ? 6 : 4,class:"dot "+kind}));
  });
  const axis = document.createElement("div");
  axis.className = "axis";
  for (const point of points) {
    const button = document.createElement("button");
    button.dataset.week = point.offset;
    button.className = "pill";
    button.setAttribute("aria-pressed", String(point.offset === state.offset));
    button.textContent = (monthOf(point.frame.start)+1) + "/" + new Date(point.frame.start).getUTCDate();
    button.setAttribute("aria-label", md(point.frame.start) + "の週 " +
      (point.value === null ? "資料不足" : point.value + "種"));
    button.disabled = !point.available;
    button.addEventListener("click", () => {
      setWeek(point.offset);
      get("trend").querySelector('[data-week="' + point.offset + '"]').focus();
    });
    axis.append(button);
  }
  get("trend").replaceChildren(canvas, axis);
}

function renderCalendar() {
  const values = calendar(events, today, state.area, state.calendarYear, NAV_SPECIES.length);
  get("calendar-caption").textContent = regionName(state.area) + " · " + state.calendarYear + "年の合成実績";
  const table = document.createElement("table");
  const heading = table.createTHead().insertRow();
  const make = (tag, value) => {
    const node = document.createElement(tag); node.textContent = value; return node;
  };
  for (const label of ["キノコ", ...Array.from({length:12}, (_,i)=>i+1)]) {
    const th = make("th",label); th.scope = "col"; heading.append(th);
  }
  const body = table.createTBody(), query = get("search").value.trim().normalize("NFKC");
  values.forEach((row,i) => {
    const kind = NAV_SPECIES[i];
    if (!kind.name.normalize("NFKC").includes(query)) return;
    const line = body.insertRow(), header = make("th","");
    header.scope = "row";
    const focus = make("button", kind.name);
    focus.setAttribute("aria-pressed", String(state.focus === i));
    focus.dataset.calSpecies = i;
    focus.addEventListener("click", () => {
      state.focus = state.focus === i ? null : i;
      render();
      get("calendar").querySelector('[data-cal-species="' + i + '"]').focus();
    });
    const anchor = make("a","↗");
    anchor.target = "_blank"; anchor.rel = "noopener noreferrer"; guideLink(anchor, kind);
    header.append(focus, anchor); line.append(header);
    row.forEach((cell,month) => {
      const td = line.insertCell();
      td.className = !cell.known ? "lack" : cell.count === 0 ? "zero" : cell.count <= 2 ? "low" : "high";
      const label = (month+1) + "月 " + (!cell.known ? "資料不足" : cell.count === 0 ? "記録なし" : cell.count + "件");
      td.title = label;
      const screenReader = make("span",label); screenReader.className = "sr-only";
      const visible = make("span",cell.known ? (cell.count || "·") : "–"); visible.setAttribute("aria-hidden","true");
      td.append(screenReader,visible);
    });
  });
  get("calendar").replaceChildren(body.rows.length ? table : make("p","一致するキノコがありません。"));
}

function render() {
  const frame = period(today,state.offset,state.archive);
  const result = summarize(events,frame,state.area,state.focus);
  get("mode").textContent = {past:"過去実績",now:"現在の観察候補",future:"将来の観察候補"}[frame.mode];
  get("period").textContent = periodLabel(frame);
  get("center-label").textContent = state.archive ? "選択日" : "今日";
  get("future-label").textContent = state.archive ? "後の週" : "将来候補";
  region.value = state.area;
  get("species").value = state.focus ?? "";
  slider.value = state.offset;
  slider.setAttribute("aria-valuetext",periodLabel(frame));
  get("calendar-year").value = state.calendarYear;
  document.querySelector(".dashboard").dataset.view = state.view;
  get("trend-pane").hidden = state.view !== "trend";
  document.querySelectorAll("[data-view][aria-pressed]").forEach(button =>
    button.setAttribute("aria-pressed", String(button.dataset.view === state.view)));
  renderMap(frame,result);
  renderCards(frame,result);
  renderTrend();
  renderCalendar();
}
region.addEventListener("change", () => setArea(region.value));
slider.addEventListener("input", () => setWeek(Number(slider.value)));
get("species").addEventListener("change", event => { state.focus = event.target.value === "" ? null : Number(event.target.value); render(); });
get("search").addEventListener("input", renderCalendar);
get("calendar-year").addEventListener("change", event => { state.calendarYear = Number(event.target.value); renderCalendar(); });
get("reset").addEventListener("click", () => { state.archive = ""; state.offset = 0; render(); });
get("archive").addEventListener("submit", event => {
  event.preventDefault(); state.archive = picker.value; state.offset = 0;
  state.calendarYear = Number(picker.value.slice(0,4)); render();
});
document.querySelectorAll(".views button").forEach(button =>
  button.addEventListener("click", () => { state.view = button.dataset.view; render(); }));
render();
