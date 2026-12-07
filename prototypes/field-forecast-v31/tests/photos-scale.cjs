const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const root = path.resolve(__dirname,"..");
const temp = fs.mkdtempSync(path.join(os.tmpdir(),"nav-v3-scale-"));

(async()=>{
  for (const f of ["index.html","style.css","app.js","model.js","demo.js","boundaries.js",
    "prefecture-outlines.js","representative-photos.js","favorites.js"]) fs.copyFileSync(path.join(root,f),path.join(temp,f));
  fs.appendFileSync(path.join(temp,"demo.js"), `
    for(let n=1;n<=114;n++){
      NAV_PROFILES["22"].push(NAV_SPECIES.length);
      NAV_SPECIES.push({id:"fixture-"+n,name:"試験用キノコ "+String(n).padStart(3,"0"),
        tone:"amber",form:"cluster",months:[1,4,7,10,11,12]});
    }
    globalThis.NAV_TEST_COUNT=NAV_SPECIES.length;
  `);
  // Intentionally missing local portrait. Chromium must retain its illustration.
  fs.writeFileSync(path.join(temp,"representative-photos.js"),
    'globalThis.NAV_REPRESENTATIVE_PHOTOS={shiitake:"representative-photos/missing.jpg"};');
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--no-sandbox"]});
  try {
    const page=await browser.newPage({viewport:{width:390,height:850},isMobile:true,hasTouch:true});
    await page.clock.setFixedTime(new Date("2026-12-05T15:30:00Z"));
    await page.goto(pathToFileURL(path.join(temp,"index.html")).href);
    const measurements=await page.evaluate(()=>{
      const start=performance.now();
      document.querySelector("#tab-trend").click();
      return {milliseconds:Math.round(performance.now()-start),rows:document.querySelectorAll("#calendar tbody tr").length};
    });
    assert.equal(measurements.rows,24);
    assert.equal(await page.locator("#weekly-cards .card").count(),6);
    assert.match(await page.locator("#weekly-count").innerText(),/上位6／\d+種/);
    assert.match(await page.locator("#cal-range").innerText(),/1〜24／120種/);
    await page.locator("#calendar tbody tr").nth(1).locator("th .calendar-species").click();
    await page.waitForFunction(()=>!document.querySelector("#preview-photo img"));
    assert.equal(await page.locator("#preview-photo .specimen:not(.has-photo)").count(),1);
    await page.locator("#cal-next").click();
    assert.match(await page.locator("#cal-range").innerText(),/25〜48／120種/);
    await page.locator('[data-month-header="12"]').click();
    const totals=await page.locator("#month-scope").innerText();
    assert.ok(Number(totals.match(/(\d+)種$/)[1])>24);
    assert.equal(await page.locator("#month-cards article").count(),24);
    await page.locator("#month-more").click();
    assert.equal(await page.locator("#month-cards article").count(),48);

    await page.locator("#search").fill("試験用キノコ 114");
    assert.equal(await page.locator("#calendar tbody tr").count(),1);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    const photos=process.env.NAV_PREVIEW_ROOT;
    if(photos){
      await page.goto(pathToFileURL(path.join(photos,"index.html")).href);
      const first=page.locator("#cards .representative-photo").first();
      await first.scrollIntoViewIfNeeded();
      await page.waitForFunction(()=>!!document.querySelector("#cards .has-photo"));
      const values={};
      async function ready(selector) {
        const portrait=page.locator(selector);
        await portrait.scrollIntoViewIfNeeded();
        await portrait.waitFor({state:"visible"});
        await page.waitForFunction(s=>document.querySelector(s)?.closest(".has-photo")!==null &&
          document.querySelector(s)?.naturalWidth>0,selector);
        return portrait.getAttribute("src");
      }
      values.cards=await ready("#cards .card:first-child .representative-photo");
      await page.locator("#tab-map").click();
      values.map=await ready("#map-cards .card:first-child .representative-photo");
      await page.locator("#tab-trend").click();
      values.week=await ready("#weekly-cards .card:first-child .representative-photo");
      const heading=await page.locator("#weekly-cards .card:first-child h3").innerText();
      await page.locator("#search").fill(heading);
      values.calendar=await ready("#calendar .representative-photo");
      await page.locator("#calendar th .calendar-species").click();
      values.preview=await ready("#preview-photo .representative-photo");
      assert.equal(new Set(Object.values(values)).size,1);
    }
    console.log(JSON.stringify({species:120,rowsPerPage:24,trendRenderMs:measurements.milliseconds,
      missingImage:"pass",sharedPrivatePortrait:photos?"pass":"not run"},null,2));
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>fs.rmSync(temp,{recursive:true,force:true}));
