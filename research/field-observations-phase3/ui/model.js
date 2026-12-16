(function (root) {
  "use strict";
  const DAY = 86400000;
  const stamp = date => Date.parse(date + "T00:00:00Z");
  const iso = time => new Date(time).toISOString().slice(0, 10);
  const jst = (now = new Date()) => new Intl.DateTimeFormat("sv-SE", {timeZone:"Asia/Tokyo", dateStyle:"short"}).format(now);
  const yearOf = time => new Date(time).getUTCFullYear();
  const monthOf = time => new Date(time).getUTCMonth();
  function eventsFor(profiles, species, year) {
    return Object.entries(profiles).flatMap(([area, indices], position) =>
      indices.flatMap(i => species[i].months.flatMap(month =>
        Array.from({length:4}, (_, delta) => year - 3 + delta).flatMap(y =>
          [3, 10, 17, 24].filter((_, week) =>
            (i + position) % 7 === 1 ? y === year - 1 : (y + week + position + i) % (2 + i % 3) !== 0
          ).map(d => ({area, i, date:iso(Date.UTC(y, month - 1, d + (y + i + position) % 3))}))
        )
      ))
    );
  }
  function period(today, offset, archive = "") {
    const cutoff = stamp(today);
    const start = stamp(archive || today) + offset * 7 * DAY;
    const past = Boolean(archive) || offset < 0;
    return {start, end:past ? Math.min(start + 6 * DAY, cutoff - DAY) : start + 6 * DAY,
      mode:past ? "past" : offset === 0 ? "now" : "future", cutoff};
  }
  function matchesArea(observed, selected) {
    return selected === "all" || observed === selected || (selected.length === 2 && observed.startsWith(selected));
  }
  function seasonDay(time) {
    const d = new Date(time);
    return Date.UTC(2000, d.getUTCMonth(), d.getUTCDate()) / DAY;
  }
  function summarize(events, frame, area, focus = null, favorites = null) {
    const startSeason = seasonDay(frame.start);
    const pool = new Map();
    for (const event of events) {
      const time = stamp(event.date);
      if (!Number.isFinite(time) || time >= frame.cutoff || !matchesArea(event.area, area)) continue;
      if (frame.mode === "past") {
        if (time < frame.start || time > frame.end) continue;
      } else {
        const phase = (seasonDay(time) - startSeason + 366) % 366;
        if (phase > 13 && phase < 359) continue;
      }
      if (!pool.has(event.i)) pool.set(event.i, new Set());
      pool.get(event.i).add(event.date);
    }
    const entries = [...pool].filter(([i]) => (focus === null || i === focus) && (favorites === null || favorites.has(i))).map(([i, dates]) => {
      const years = new Set([...dates].map(d => d.slice(0, 4))).size;
      return {i, count:dates.size, years, tier:frame.mode === "past" ? "actual" : years >= 2 ? "repeat" : "single"};
    }).sort((a,b) => b.years - a.years || b.count - a.count || a.i - b.i);
    return {entries, supported:pool.size > 0, primary:entries.filter(x => x.tier !== "single").length};
  }
  function calendar(events, today, area, year, speciesCount) {
    const coverage = new Set();
    const grid = Array.from({length:speciesCount}, () => Array.from({length:12}, () => new Set()));
    for (const event of events) {
      if (event.date >= today || Number(event.date.slice(0,4)) !== year || !matchesArea(event.area, area)) continue;
      const month = monthOf(stamp(event.date));
      if (!Number.isInteger(month) || !grid[event.i]) continue;
      coverage.add(month);
      grid[event.i][month].add(event.date);
    }
    return grid.map(row => row.map((set, month) => ({count:set.size, known:coverage.has(month)})));
  }
  const api = {DAY, stamp, iso, jst, yearOf, monthOf, eventsFor, period, matchesArea, summarize, calendar};
  if (typeof module !== "undefined") module.exports = api;
  else root.Forecast = api;
})(globalThis);
