"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || "playwright");
const [before,after,shots]=process.argv.slice(2).map(p=>path.resolve(p));
const names=["シイタケ","ウスヒラタケ","ヒラタケ","オオワライタケ","ヤマドリタケモドキ","チチアワタケ","アイタケ","アオロウジ"];
fs.mkdirSync(shots,{recursive:true});
const file=(root,name)=>pathToFileURL(path.join(root,name)).href;
const baseline=JSON.parse(fs.readFileSync(path.join(before,"build.json"),"utf8"));

async function checkChartLabels(locator) {
  const limits=await locator.evaluate(svg=>{
      const rect=svg.getBoundingClientRect();
      const boxes=[...svg.querySelectorAll("text")].map(n=>n.getBoundingClientRect());
      return {ok:boxes.every((b,i)=>b.left>=rect.left-1 && b.right<=rect.right+1 && b.top>=rect.top-1 && b.bottom<=rect.bottom+1 &&
        boxes.every((a,j)=>i===j || a.right<=b.left || b.right<=a.left || a.bottom<=b.top || b.bottom<=a.top)),rect:rect.toJSON(),boxes:boxes.map((b,i)=>[svg.querySelectorAll("text")[i].textContent,b.x,b.y,b.width,b.height])};
    });
  assert.ok(limits.ok,JSON.stringify(limits));
}

async function check(browser,root,width,isOld,priorLog) {
  const ctx=await browser.newContext({viewport:{width,height:900},offline:true,hasTouch:width<600});
  const p=await ctx.newPage(), errors=[];
  p.on("pageerror",error=>errors.push(error.message));
  p.setDefaultTimeout(6000);
  const shot=async (id,name)=>{
    if(![390,1280].includes(width))return;
    await p.locator(id).evaluate(e=>e.scrollIntoView({block:"start"}));
    await p.screenshot({path:path.join(shots,`${isOld?"before":"after"}-${width}-${name}.jpg`),quality:86});
  };
  const choose=async id=>p.click(id);
  const scroll=async id=>p.locator(id).evaluate(el=>el.scrollIntoView());
  await p.clock.setFixedTime(new Date("2026-12-13T11:00:00+09:00"));
  await p.goto(file(root,"index.html"));
  assert.equal(await p.evaluate(()=>NAV_DATA.version),baseline.version);
  assert.deepEqual(await p.locator("#cards h3").allTextContents(),names);
  if(!isOld){
    assert.deepEqual(await p.locator("#cards .display-rank").allTextContents(),names.map((_,i)=>(i+1)+"位"));
    assert.deepEqual(await p.locator("#cards .display-rank").evaluateAll(nodes=>nodes.map(n=>Number(n.title.match(/(\d+)位/)[1]))),[1,2,3,7,10,16,17,18]);
    await p.selectOption("#season-level","highlight");
    assert.equal(await p.locator("#cards article").count(),0);
    assert.match(await p.locator("#highlight-note").innerText(),/同時期の観察が複数そろっていません/);
    await p.selectOption("#season-level","season");
    await p.selectOption("#photo-status","no");
    assert.equal(await p.locator("#cards .display-rank").count(),0);
    await p.selectOption("#photo-status","");
    await p.locator("#cards [data-favorite]").nth(3).click();
    await choose("#favorite-only");
    assert.deepEqual(await p.locator("#cards .display-rank").allTextContents(),["1位"]);
    await choose("#favorite-only");
    await p.locator("#cards [data-favorite]").nth(3).click();
  }
  await shot("#results","cards");
  await choose("#tab-trend");
  if(!isOld){
    assert.deepEqual((await p.locator("#trend .point-value").allTextContents()),["8","4","3","5","3"]);
    assert.equal(await p.locator('#trend text[data-offset="-1"]').count(),0);
    assert.match(await p.locator("#trend-missing").innerText(),/資料なし・非表示/);
    assert.match(await p.locator("#trend").innerText(),/種数（種）/);
    await p.locator("#trend-week").press("ArrowRight");
    assert.equal(await p.locator("#trend .point-value.point-selected").textContent(),"4");
    await p.locator("#trend-week").press("ArrowLeft");
    await checkChartLabels(p.locator("#trend svg"));
  }
  await shot(".weekly-section","weekly");
  assert.equal(await p.locator("#season-week option").count(),53);
  await p.selectOption("#season-week","32");
  if(!isOld) {
    assert.match(await p.locator("#season-count").innerText(),/8月13日.*17種.*55種.*69種/);
    assert.equal(await p.locator("#season-chart polyline").count(),2);
    await checkChartLabels(p.locator("#season-chart svg"));
    assert.match(await p.locator("#season-chart").innerText(),/種数（種）/);
    assert.ok(await p.locator("#season-cards .highlight-badge").count()>0);
  }
  await shot("#season-year","annual");
  await choose("#diary-link");
  await p.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady);
  await choose("#forecast");
  await p.waitForFunction(()=>!!savedForecast);
  await scroll(".history");
  if(!isOld){
    assert.deepEqual(await p.locator("#entries .saved-visible li").allTextContents(),names);
    assert.equal(await p.locator("#entries .saved-all").getAttribute("open"),null);
    assert.equal(await p.locator("#entries .saved-all li:visible").count(),0);
    await choose("#entries .saved-all summary");
    assert.equal(await p.locator("#entries .saved-all li:visible").count(),113);
    assert.match(await p.locator("#entries .saved-all").innerText(),/図鑑未掲載・研究用候補/);
    await choose("#entries .saved-all summary");
    assert.match(await p.locator("#entries h3").innerText(),/全地域$/);
    assert.ok(!(await p.locator("#entries").innerText()).includes("7310448573"));
  }
  await shot(".history","history");
  const original=await p.evaluate(async()=>(await read())[0]);
  if(priorLog){
    assert.deepEqual(original,priorLog);
    await p.evaluate(async original=>{
      // Old real data snapshots have no checkpoint for the visible list.
      const payload={...original.payload};
      for(const key of ["visible","filterVersion","lane","level"]) delete payload[key];
      const prefix={ordinal:1,previous:null,kind:"forecast",payload};
      localStorage.setItem(KEY,JSON.stringify([{...prefix,hash:await digest(prefix)}]));
    },priorLog);
    await p.reload();
    await p.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady);
    await choose('[data-list="forecast"]');
    assert.equal(await p.locator("#entries .saved-visible").count(),0);
    assert.match(await p.locator("#entries").innerText(),/旧版の保存記録/);
  }
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);
  await ctx.close();
  return original;
}

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--no-sandbox"]});
  try {
    const old=await check(browser,before,1280,true);
    await check(browser,before,390,true);
    for(const width of [320,390,768,1280]) {
      await check(browser,after,width,false,old);
      console.log(width,"verified ranks, selected season, chart layout, exact historical rows, and folding");
    }
  } finally {await browser.close();}
})().catch(error=>{console.error(error.message);process.exitCode=1;});
