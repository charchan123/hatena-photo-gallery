const test = require("node:test");
const assert = require("node:assert/strict");
const { day, jstToday, selection, cardsFor, monthly } = require("../model.js");

const today = "2026-12-06";
const fixtures = [
  { date: "2024-12-05", area: 0, speciesIndex: 0 },
  { date: "2024-12-05", area: 1, speciesIndex: 0 },
  { date: "2025-12-09", area: 0, speciesIndex: 0 },
  { date: "2025-12-09", area: 1, speciesIndex: 1 },
  { date: "2026-12-01", area: 1, speciesIndex: 1 },
  { date: today, area: 1, speciesIndex: 1 }
];

test("the day changes at Japanese midnight", () => {
  assert.equal(jstToday(new Date("2026-12-05T14:59:59Z")), "2026-12-05");
  assert.equal(jstToday(new Date("2026-12-05T15:00:00Z")), today);
});

test("weekly offsets and the archive distinguish periods", () => {
  const current = selection(today, 0, "");
  assert.equal(current.mode, "now");
  assert.equal(selection(today, 1, "").start - current.start, 7 * day);
  assert.equal(selection(today, -1, "").end, current.start - day);
  assert.equal(selection(today, 0, "2025-12-06").mode, "past");
  assert.equal(selection(today, 0, "2026-12-03").end, current.start - day);
});

test("multi-year candidates deduplicate a species and day across regions", () => {
  const current = selection(today, 0, "");
  assert.deepEqual(cardsFor(fixtures, current, today, "all"), [{ index: 0, count: 2, years: 2 }]);
  assert.deepEqual(cardsFor(fixtures, current, today, "1"), []);
  assert.deepEqual(cardsFor(fixtures, selection(today, -1, ""), today, "1"),
    [{ index: 1, count: 1, years: 1 }]);
  assert.equal(monthly(fixtures, today, "all", 2026)[11], 1);
});

test("seasonal evidence wraps at New Year", () => {
  const dates = ["2023-12-31", "2024-01-04", "2025-01-05"];
  const events = dates.map(date => ({ date, area: 0, speciesIndex: 0 }));
  assert.deepEqual(cardsFor(events, selection("2026-01-02", 0, ""), "2026-01-02", "all"),
    [{ index: 0, count: 3, years: 3 }]);
});
