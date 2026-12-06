"use strict";

const { day, iso, asDay, jstToday, demoEvents, selection, cardsFor, monthly } = window.Forecast;
const species = window.DEMO_SPECIES;
const today = jstToday();
const year = Number(today.slice(0, 4));
const events = demoEvents(species, year);
const get = id => document.getElementById(id);
const slider = get("week");
const region = get("region");
const archiveDate = get("archive-date");
const cards = get("cards");
const chart = get("chart");
const switches = document.querySelectorAll(".switch button");
function shortDate(stamp) {
  const d = new Date(stamp);
  return (d.getUTCMonth() + 1) + "月" + d.getUTCDate() + "日";
}
let archive = "";
let view = "cards";

archiveDate.max = iso(asDay(today) - day);
archiveDate.min = `${year - 3}-01-01`;
archiveDate.value = `${year - 1}${today.slice(4)}`;

function formatRange(range) {
  const startYear = new Date(range.start).getUTCFullYear();
  const endYear = new Date(range.end).getUTCFullYear();
  const last = (endYear === startYear ? "" : endYear + "年") + shortDate(range.end);
  return startYear + "年" + shortDate(range.start) + "〜" + last;
}

function render() {
  const offset = Number(slider.value);
  const range = selection(today, offset, archive);
  const names = { past: "過去実績", now: "現在の観察候補", future: "将来の観察候補" };
  const title = names[range.mode];
  get("mode").textContent = title;
  get("period").textContent = formatRange(range);
  slider.setAttribute("aria-valuetext", (archive ? "過去の日付を指定中" : offset === 0 ? "今日" : Math.abs(offset) + (offset < 0 ? "週間前" : "週間後")));
  get("results-heading").textContent = range.mode === "past" ? "観察されたキノコ" : "観察候補";
  const found = cardsFor(events, range, today, region.value);
  const explanation = range.mode === "past" ? "この期間に記録された種（デモ）" : "過去の同時期に複数年の記録がある種（デモ）";
  get("basis").textContent = `${explanation} · ${found.length}種`;
  cards.replaceChildren();
  if (!found.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = range.mode === "past"
      ? "観察記録なし。この期間のデモ記録はありません。"
      : "候補を表示するためのデモ記録が不足しています。";
    cards.append(empty);
  }
  for (const item of found) {
    const kind = species[item.index];
    const card = get("card-template").content.cloneNode(true);
    card.querySelector(".specimen").classList.add(kind.form, kind.tone);
    card.querySelector("h3").textContent = kind.name;
    card.querySelector(".card-stat").textContent = range.mode === "past"
      ? `この期間に ${item.count}日観察`
      : `${item.years}年にわたり観察 · 同時期 ${item.count}件`;
    const link = card.querySelector("a");
    link.href = "https://charchan123.github.io/hatena-photo-gallery/" + encodeURIComponent(kind.name) + ".html";
    link.setAttribute("aria-label", kind.name + "の図鑑を見る（別タブ）");
    cards.append(card);
  }
  const chartYear = range.mode === "past" ? new Date(range.start).getUTCFullYear() : year - 1;
  const values = monthly(events, today, region.value, chartYear);
  get("chart-caption").textContent = `${chartYear}年の合成実績 · 棒の長さは観察件数（種と日で集計）`;
  get("bars").replaceChildren();
  const peak = Math.max(1, ...values);
  values.forEach((count, i) => {
    const bar = document.createElement("li");
    const label = document.createElement("span");
    const value = document.createElement("strong");
    const track = document.createElement("progress");
    label.textContent = `${i + 1}月`;
    value.textContent = count;
    track.max = peak;
    track.value = count;
    track.setAttribute("aria-label", `${i + 1}月 ${count}件`);
    bar.append(label, track, value);
    get("bars").append(bar);
  });
  cards.hidden = view !== "cards";
  chart.hidden = view !== "chart";
  for (const toggle of switches) toggle.setAttribute("aria-pressed", String(toggle.dataset.view === view));
}

slider.addEventListener("input", () => { archive = ""; render(); });
region.addEventListener("change", render);
get("reset").addEventListener("click", () => {
  archive = "";
  slider.value = "0";
  view = "cards";
  get("archive-picker").open = false;
  render();
});
get("archive").addEventListener("submit", event => {
  event.preventDefault();
  archive = archiveDate.value;
  slider.value = "0";
  view = "cards";
  render();
});
for (const toggle of switches) toggle.addEventListener("click", () => { view = toggle.dataset.view; render(); });
render();
