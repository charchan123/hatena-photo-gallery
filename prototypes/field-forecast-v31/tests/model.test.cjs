const test = require("node:test");
const assert = require("node:assert/strict");
const m = require("../model");
require("../boundaries");
require("../demo");
const today = "2026-12-06";

test("Japanese midnight and forward windows", () => {
  assert.equal(m.jst(new Date("2026-12-05T14:59:59Z")), "2026-12-05");
  assert.equal(m.jst(new Date("2026-12-05T15:00:00Z")), today);
  assert.equal(m.iso(m.period(today,4).start), "2027-01-03");
  assert.equal(m.iso(m.period(today,-1).end), "2026-12-05");
  assert.equal(m.iso(m.period(today,0,"2026-12-04").end), "2026-12-05");
});
test("prefecture-only observations never leak into a municipality", () => {
  assert.equal(m.matchesArea("22","22213"), false);
  assert.equal(m.matchesArea("22213","22"), true);
  assert.equal(m.matchesArea("19","22"), false);
  const rows = [{date:"2025-12-05", area:"22", i:0}];
  assert.equal(m.summarize(rows,m.period(today,0),"22").supported,true);
  assert.equal(m.summarize(rows,m.period(today,0),"22213").supported,false);
});
test("current year before cutoff is usable; future target does not move cutoff", () => {
  const rows = [
    {date:"2025-12-01",area:"22100",i:0}, {date:"2026-12-05",area:"22100",i:0},
    {date:"2026-12-05",area:"22130",i:0}, {date:"2026-12-06",area:"22100",i:1},
    {date:"2026-12-15",area:"22100",i:2},
  ];
  assert.deepEqual(m.summarize(rows,m.period(today,0),"22").entries,
    [{i:0,count:2,years:2,tier:"repeat"}]);
  assert.deepEqual(m.summarize(rows,m.period(today,1),"22").entries,[]);
});
test("leap and annual cycle, single-year references and actuals", () => {
  const rows = [{date:"2024-02-29",area:"19",i:0},{date:"2025-03-01",area:"19",i:0},{date:"2024-12-31",area:"19",i:1}];
  const near = m.summarize(rows,m.period("2026-03-01",0),"19");
  assert.equal(near.entries[0].tier,"repeat");
  assert.equal(m.summarize(rows,m.period("2026-01-01",0),"19").entries[0].tier,"single");
  assert.equal(m.summarize(rows,m.period(today,0,"2024-02-28"),"19").entries[0].tier,"actual");
});
test("known zero and absent survey coverage stay distinct", () => {
  const rows = [{date:"2025-12-03",area:"22100",i:0}];
  const result = m.summarize(rows,m.period(today,0),"22100",1);
  assert.deepEqual(result,{entries:[],supported:true,primary:0});
  assert.equal(m.summarize(rows,m.period(today,0),"22130",1).supported,false);
  const grid = m.calendar(rows,today,"22",2025,2);
  assert.deepEqual(grid[1][11],{count:0,known:true});
  assert.deepEqual(grid[1][10],{count:0,known:false});
});
test("synthetic profiles key to distinct actual administrative areas", () => {
  assert.equal(NAV_BOUNDARIES.length,62);
  assert.equal(new Set(NAV_BOUNDARIES.map(area => area.id)).size,62);
  for (const area of NAV_BOUNDARIES) {
    assert.match(area.path,/^M[\d., MZ-]+Z$/);
    assert.equal(area.id.slice(0,2),area.parent);
    assert.ok(Object.keys(area).every(key=>["id","name","parent","path","label"].includes(key)));
  }
  for (const code of Object.keys(NAV_PROFILES)) {
    assert.ok(code.length === 2 || NAV_BOUNDARIES.some(area=>area.id===code));
  }
});
