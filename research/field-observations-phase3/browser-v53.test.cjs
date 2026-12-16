"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || "playwright");
const [old,site,shots]=process.argv.slice(2).map(p=>path.resolve(p));
const url=(root,name)=>pathToFileURL(path.join(root,name)).href;
const baseClock=new Date("2026-12-13T02:00:00Z");
const scenes=[
 ["冬","2026-12-13T02:00:00Z","2026-12-13"],
 ["春","2027-04-02T02:00:00Z","2027-04-02"],
 ["初夏","2027-06-25T15:00:00Z","2027-06-26"],
 ["夏","2027-08-13T02:00:00Z","2027-08-13"],
 ["秋","2027-10-15T02:00:00Z","2027-10-15"],
 ["年越し","2027-12-30T02:00:00Z","2027-12-30"],
 ["閏日","2028-02-28T15:00:00Z","2028-02-29"]
];
fs.mkdirSync(shots,{recursive:true});

async function oldEntry(browser){
 const ctx=await browser.newContext({offline:true});
 const p=await ctx.newPage();
 await p.clock.setFixedTime(baseClock);
 await p.goto(url(old,"index.html"));
 await p.click("#diary-link");
   await p.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady);
   await p.click("#forecast");
 await p.waitForFunction(()=>typeof savedForecast!=="undefined" && savedForecast);
 const rows=await p.evaluate(()=>localStorage.getItem(KEY));
 await ctx.close();
 return rows;
}

async function check(browser,width,fixture){
 const ctx=await browser.newContext({offline:true,viewport:{width,height:940}});
 const p=await ctx.newPage(),errors=[];
 p.on("pageerror",e=>errors.push(e.message));
 p.setDefaultTimeout(7000);
 for(const [index,[title,clock,date]] of scenes.entries()){
  await p.clock.setFixedTime(new Date(clock));await p.goto(url(site,"index.html"));
  await p.click("#tab-cards");await p.click("#reset");
  assert.equal(await p.locator("#clock-date").innerText(),"今日（日本時間） "+date);
  assert.match(await p.locator(".preview-notice").innerText(),/資料の基準日 2026-12-12/);
  assert.equal(await p.evaluate(()=>Forecast.iso(selectedFrame().start)),date);
  const ranks=await p.evaluate(date=>NAV_DATA.daily.all[date.slice(5)].normal.filter(k=>NAV_DATA.daily.all[date.slice(5)].stages[k]!=="all"),date);
  assert.deepEqual(await p.locator("#cards [data-favorite]").evaluateAll(els=>els.map(el=>el.dataset.favorite)),ranks);
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  if(index<5 && [390,1280].includes(width)){
   await p.locator(".controls").evaluate(n=>n.scrollIntoView({block:"start"}));
   await p.screenshot({path:path.join(shots,`${index+1}-${title}-${width}.jpg`),quality:86});
  }
  if(index===0)assert.ok(await p.evaluate(()=>NAV_DATA.forecast.all.every((r,i)=>JSON.stringify(r)===JSON.stringify(NAV_DATA.daily.all[Forecast.iso(Forecast.stamp(NAV_DATA.asOf)+7*i*Forecast.DAY).slice(5)]))));
  if(index===5)assert.match(await p.locator("#period").innerText(),/2028/);
  if(index===2){
   await p.click("#tab-trend");
   await p.locator("#trend-week").press("ArrowLeft");
   assert.match(await p.locator("#trend-selection").innerText(),/収録期間外/);
   assert.match(await p.locator("#lane-help").innerText(),/観察実績は不明/);
   await p.click("#reset");await p.locator("#trend-week").press("ArrowRight");
   assert.equal(await p.evaluate(()=>Forecast.iso(selectedFrame().start)),"2027-07-03");
   await p.click("#diary-link");
   await p.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady);
   await p.click("#forecast");
   await p.waitForFunction(()=>typeof savedForecast!=="undefined" && savedForecast);
   assert.deepEqual(await p.evaluate(async()=>{const {date,retrospective}= (await read()).at(-1).payload;return [date,retrospective]}),["2027-07-03",false]);
  }
 }
 await p.goto(url(site,"diary.html"));
 await p.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady);
 await p.evaluate(raw=>localStorage.setItem(KEY,raw),fixture);
 await p.reload();
 await p.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady);
 assert.deepEqual(await p.evaluate(async()=>await read()),JSON.parse(fixture));
 await p.click('[data-list="forecast"]');
 assert.ok(await p.locator("#entries .saved-visible li").count()>0);
 await p.clock.install({time:new Date("2028-02-28T14:59:55Z")});
 await p.goto(url(site,"index.html"));await p.click("#tab-cards");await p.click("#reset");
 await p.clock.fastForward(31000);
 assert.match(await p.locator("#clock-date").innerText(),/2028-02-29/);
 assert.deepEqual(errors,[]);
 await ctx.close();
 console.log(width,"JST boundary, seasons, leap day, unknown past, diary link and old hash passed");
}

(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--no-sandbox"]});
 try{const fixture=await oldEntry(browser);for(const width of [320,390,768,1280])await check(browser,width,fixture);}
 finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
