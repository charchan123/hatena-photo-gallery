(function (root) {
  "use strict";
  const day = 86400000;
  const japanDate = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Tokyo", dateStyle: "short" });
  const asDay = value => Date.parse(value + "T00:00:00Z");
  const iso = stamp => new Date(stamp).toISOString().slice(0, 10);
  const jstToday = (now = new Date()) => japanDate.format(now);
  function demoEvents(species, currentYear) {
    const events = [];
    for (let year = currentYear - 3; year <= currentYear; year++) {
      species.forEach((kind, speciesIndex) => {
        kind.months.forEach(month => kind.areas.forEach(area => {
          [3, 10, 17, 24].forEach((base, week) => {
            if ((year + speciesIndex * 2 + week + area) % 5 === 0) return;
            const date = iso(Date.UTC(year, month - 1, base + (year + week * speciesIndex + area) % 3));
            events.push({ date, speciesIndex, area });
          });
        }));
      });
    }
    return events;
  }
  function selection(today, offset, archive) {
    const start = archive ? asDay(archive) : asDay(today) + day * 7 * offset;
    const mode = archive || offset < 0 ? "past" : offset > 0 ? "future" : "now";
    return { start, end: mode === "past" ? Math.min(start + 6 * day, asDay(today) - day) : start + 6 * day, mode };
  }
  function cardsFor(events, range, today, region) {
    const cutoff = asDay(today);
    const year = new Date(cutoff).getUTCFullYear();
    const groups = new Map();
    for (const event of events) {
      if (region !== "all" && event.area !== Number(region)) continue;
      const stamp = asDay(event.date);
      const date = new Date(stamp);
      if (stamp >= cutoff) continue;
      if (range.mode === "past") {
        if (stamp < range.start || stamp > range.end) continue;
      } else {
        if (date.getUTCFullYear() >= year) continue;
        const monthDay = value => {
          const d = new Date(value);
          return Date.UTC(2000, d.getUTCMonth(), d.getUTCDate()) / day;
        };
        const delta = ((monthDay(stamp) - monthDay(range.start)) % 366 + 366) % 366;
        if (delta > 13 && delta < 359) continue;
      }
      let group = groups.get(event.speciesIndex);
      if (!group) {
        group = { speciesIndex: event.speciesIndex, dates: new Set(), years: new Set() };
        groups.set(event.speciesIndex, group);
      }
      group.dates.add(event.date);
      group.years.add(date.getUTCFullYear());
    }
    return [...groups.values()].map(entry => ({
      index: entry.speciesIndex, count: entry.dates.size, years: entry.years.size
    })).filter(entry => range.mode === "past" || entry.years >= 2)
      .sort((a, b) => b.years - a.years || b.count - a.count || a.index - b.index);
  }
  function monthly(events, today, region, year) {
    const counts = Array.from({ length: 12 }, () => new Set());
    for (const event of events) {
      if (event.date >= today || Number(event.date.slice(0, 4)) !== year
          || (region !== "all" && event.area !== Number(region))) continue;
      counts[Number(event.date.slice(5, 7)) - 1].add(event.speciesIndex + ":" + event.date);
    }
    return counts.map(bucket => bucket.size);
  }
  const api = { day, iso, asDay, jstToday, demoEvents, selection, cardsFor, monthly };
  if (typeof module !== "undefined") module.exports = api;
  else root.Forecast = api;
})(typeof window === "undefined" ? null : window);
