"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || "playwright");
const [folder,shots]=process.argv.slice(2).map(x=>path.resolve(x));
const url=file=>pathToFileURL(path.join(folder,file)).href;
fs.mkdirSync(shots,{recursive:true});

async function check(browser,width){
  const ctx=await browser.newContext({offline:true,viewport:{width,height:900},hasTouch:width<600});
  const page=await ctx.newPage();
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.setDefaultTimeout(6000);
  await page.clock.setFixedTime(new Date("2026-12-13T11:00:00+09:00"));
  await page.goto(url("index.html"));
  const ids=()=>page.locator("#cards [data-favorite]").evaluateAll(nodes=>nodes.map(x=>x.dataset.favorite));
  for(const stage of ["season","highlight","all"]){
    await page.selectOption("#season-level",stage);
    const expected=await page.evaluate(stage=>NAV_DATA.forecast.all[0].normal.filter(k=>
      LiveFeed.includes(NAV_DATA.forecast.all[0].stages[k],stage)),stage);
    assert.deepEqual(await ids(),expected);
  }
  assert.equal(await page.locator("#cards img").count(),await page.evaluate(()=>NAV_DATA.forecast.all[0].normal.filter(id=>id in NAV_REPRESENTATIVE_PHOTOS).length));
  await page.selectOption("#season-level","season");
  if([390,1280].includes(width)){
    await page.locator("#results").evaluate(n=>n.scrollIntoView());
    await page.screenshot({path:path.join(shots,"v51-"+width+"-cards.jpg"),quality:88});
  }
  const visible=await ids();
  await page.click("#tab-trend");
  const picks=[0,13,22,32,41];
  for(const i of picks){
    await page.selectOption("#season-week",String(i));
    const cards=await page.locator("#season-cards [data-favorite]").evaluateAll(nodes=>nodes.map(x=>x.dataset.favorite));
    const expect=await page.evaluate(i=>NAV_DATA.annual[i].normal.filter(k=>NAV_DATA.annual[i].stages[k]!=="all").slice(0,6),i);
    assert.deepEqual(cards,expect);
    if(width===1280){
      await page.locator("#season-year").evaluate(n=>n.scrollIntoView());
      await page.screenshot({path:path.join(shots,"v51-week-"+i+".jpg"),quality:86});
    }
  }
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"horizontal overflow");
  await page.click("#diary-link");
  await page.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady);
  await page.click("#forecast");
  await page.waitForFunction(()=>!!savedForecast);
  const snapshot=await page.evaluate(async()=>(await read())[0].payload);
  assert.deepEqual(snapshot.visible,visible);
  assert.ok(snapshot.candidates.length>snapshot.visible.length);
  assert.equal(snapshot.filterVersion,"season-week-v1");
  if(width===390){
    await page.locator(".history").evaluate(n=>n.scrollIntoView());
    await page.screenshot({path:path.join(shots,"v51-diary.jpg"),quality:88});
  }
  await page.evaluate(()=>{
    const original=Storage.prototype.setItem;
    Storage.prototype.setItem=function(k,v){
      if(k===ACTIVE)throw new DOMException("blocked","QuotaExceededError");
      return original.call(this,k,v);
    };
    get("start").click();
    if(active || !get("status").textContent.includes("開始できません")) throw Error("unsafe storage failure");
    Storage.prototype.setItem=original;
    get("start").click();
    const id=active?.id;
    get("start").click();
    if(!id || active?.id!==id || JSON.parse(localStorage.getItem(ACTIVE)).id!==id) throw Error("start did not commit synchronously");
    location.reload();
  }).catch(e=>{if(!e.message.includes("Execution context was destroyed"))throw e;});
  await page.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady && !!active);
  assert.deepEqual(await page.evaluate(async()=>(await read())[0].payload),snapshot);
  assert.deepEqual(errors,[]);
  await ctx.close();
  console.log(width,"season levels, annual previews, approved photos, immutable snapshot, quota and immediate reload passed");
}

(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--no-sandbox"]});
 try {for(const width of [320,390,768,1280])await check(browser,width);}
 finally {await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
