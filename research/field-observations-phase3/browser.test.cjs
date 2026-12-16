const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const build = path.resolve(process.argv[2]);
const shots = path.resolve(process.argv[3]);
const chromiumOptions = {executablePath:process.env.CHROMIUM_PATH || undefined,args:["--no-sandbox"]};
const fixtureDate = new Date("2026-12-09T01:00:00.000Z");
fs.mkdirSync(shots,{recursive:true});
const url = (edition,file="index.html") => pathToFileURL(path.join(build,edition,file)).href;

async function checkWidth(browser,edition,width) {
  const page = await browser.newPage({viewport:{width,height:920},offline:true,hasTouch:width<=390});
  const errors = [];
  page.on("pageerror",error => errors.push(error.message));
  page.on("request",request => { if (!request.url().startsWith("file:")) errors.push("unexpected network request"); });
  await page.clock.setFixedTime(fixtureDate);
  await page.goto(url(edition));
  const loc = selector => page.locator(selector);
  const cardCount = loc("#cards .card");
  const shot = name => page.screenshot({path:path.join(shots,edition+"-"+width+"-"+name+".jpg"),quality:86});
  assert.ok(await cardCount.count() > 0);
  assert.equal(await loc("#tab-map").count(),Number(edition==="personal"));
  assert.equal(await loc("#region").count(),Number(edition==="personal"));
  if (width===390 || width===1280) await shot("list");
  await loc("#lane").selectOption("reference");
  await loc("#photo-status").selectOption("no");
  assert.ok(await loc("#cards .unavailable-photo").count() > 0);
  assert.equal(await loc("#cards a:visible").count(),0);
  const star = loc("#cards .species-star").first();
  const label = await star.getAttribute("aria-label");
  await star.click();
  assert.equal(await star.getAttribute("aria-pressed"),"true");
  await loc("#favorite-only").check();
  assert.equal(await cardCount.count(),1);
  await loc("#favorite-only").uncheck();
  await page.reload();
  await loc("#photo-status").selectOption("no");
  await loc("#lane").selectOption("reference");
  assert.equal(await page.getByRole("button",{name:label}).first().getAttribute("aria-pressed"),"true");
  await loc("#lane").selectOption("normal");
  await loc("#favorite-settings summary").click();
  await loc("#mock-photos").check();
  assert.equal(await page.evaluate(() => NavFavorites.active("shiitake",favorite.overrides,auto)),true);
  assert.equal(await page.evaluate(() => localStorage.getItem("lg_favorites")),null);
  if (edition==="personal") {
    await loc("#tab-map").focus();
    await page.keyboard.press("Enter");
    await loc('#map [data-area="22130"]').evaluate(el=>el.click?.() || el.dispatchEvent(new MouseEvent("click")));
    assert.equal(await loc("#region").inputValue(),"22130");
    if (width===390 || width===1280) await shot("map");
  }
  await loc("#tab-trend").click();
  await loc("#trend-week").fill("1");
  assert.equal(await loc("#week").inputValue(),"1");
  await loc("#week").fill("0");
  assert.equal(await loc("#trend-week").inputValue(),"0");
  await loc("#calendar [data-month-header]").nth(11).click();
  assert.ok(await loc("#month-list").isVisible());
  await loc("#calendar [data-cal-month]").first().evaluate(el=>el.click());
  assert.ok(await loc("#calendar-preview").isVisible());
  await loc("#lane").selectOption("reference");
  assert.match(await loc("#calendar-caption").textContent(),/外部標本/);
  const viewport = await page.evaluate(() => [document.documentElement.scrollWidth,innerWidth]);
  assert.ok(viewport[0]<=viewport[1],viewport.toString());
  if (width===390 || width===1280) {
    await loc("#calendar-heading").scrollIntoViewIfNeeded();
    await shot("calendar");
  }
  assert.deepEqual(errors,[]);
  await page.close();
}

async function checkDiary() {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(),"kinoko-offline-"));
  const open = () => chromium.launchPersistentContext(profile,{...chromiumOptions,offline:true,
    viewport:{width:390,height:900},acceptDownloads:true});
  let context = await open();
  let page = context.pages()[0];
  let errors = [];
  const watch = p => {
    p.on("pageerror",error=>errors.push(error.message));
    p.on("request",request=>{if(!/^file:|^blob:/.test(request.url())) errors.push("unexpected network request");});
  };
  watch(page);
  await page.clock.setFixedTime(fixtureDate);
  await page.goto(url("personal","diary.html"));
  let loc = selector => page.locator(selector);
  assert.equal(await loc("#gps-on").isChecked(),false);
  const at = sec => page.clock.setFixedTime(new Date(+fixtureDate+sec*1000));
  const waitStatus = text => page.waitForFunction(value => document.querySelector("#status").textContent.includes(value),text);
  await loc("#forecast").click();
  await waitStatus("模擬候補を保存");
  await at(2);
  await loc("#gps-on").check();
  await loc("#gps-mode").selectOption("denied");
  await loc("#start").click();
  await page.waitForFunction(()=>document.getElementById("gps-result").textContent.includes("拒否"));
  await at(8);
  await page.waitForFunction(()=>document.getElementById("elapsed").textContent==="00:00:06");
  await loc("#forecast").click();
  await waitStatus("模擬候補を保存");
  await context.close();
  context = await open();
  try {
    page=context.pages()[0];
    watch(page);
    loc=selector=>page.locator(selector);
    await at(62);
    await page.goto(url("personal","diary.html"));
    await page.waitForFunction(()=>document.getElementById("elapsed").textContent==="00:01:00");
    assert.ok(await loc("#start").isDisabled());
    assert.equal(await loc("#gps-on").isChecked(),false);
    await page.screenshot({path:path.join(shots,"personal-390-stopwatch.jpg"),quality:86});
    await loc("#gps-on").check();
    await loc("#gps-mode").selectOption("failed");
    await loc("#stop").click();
    await page.waitForFunction(()=>document.getElementById("gps-result").textContent.includes("失敗"));
    await loc("#gps-delete").click();
    assert.equal(await page.evaluate(()=>mockEndpoints.size),0);
    await loc("details").filter({hasText:"生育環境"}).locator("summary").click();
    await loc('[value="demo_03"]').check();
    await loc("#save-visit").click();
    await waitStatus("探索を保存");
    await loc("#close-saved").click();
    const log = await page.evaluate(async()=>{const rows=await read();return {visit:rows.at(-1).payload,prior:matchFor(rows,rows.at(-1)).ordinal};});
    assert.equal(log.visit.method,"automatic");
    assert.equal(log.visit.seconds,60);
    assert.equal(log.prior,1);
    assert.equal(log.visit.photo,false);
    assert.match(await loc("#entries").textContent(),/参考候補：未撮影の模擬種C（1位）/);
    await loc("#entries").getByRole("button",{name:"確認・修正"}).click();
    await loc('[name="startTime"]').fill("09:58:00");
    await loc("#save-visit").click();
    await waitStatus("探索を保存");
    await loc("#close-saved").click();
    const correction=await page.evaluate(async()=>(await read()).at(-1).payload);
    assert.equal(correction.method,"corrected");
    assert.equal(correction.originalClock.start,log.visit.originalClock.start);
    assert.match(await loc("#entries").textContent(),/事前予測評価の対象外/);
    await loc("#clock-edit summary").click();
    await loc('[name="date"]').fill("2026-12-08");
    await loc('[name="startTime"]').fill("23:20");
    await loc('[name="endDate"]').fill("2026-12-09");
    await loc('[name="endTime"]').fill("00:10");
    await loc('[name="result"]').selectOption("none_seen");
    await loc("#save-visit").click();
    await waitStatus("探索を保存");
    await loc("#close-saved").click();
    const manual=await page.evaluate(async()=>(await read()).at(-1).payload);
    assert.equal(manual.method,"manual");
    assert.equal(manual.seconds,3000);
    await loc("#clock-edit summary").click();
    await loc('[name="minutes"]').fill("17");
    await loc("#save-visit").click();
    await waitStatus("探索を保存");
    await loc("#close-saved").click();
    assert.equal(await page.evaluate(async()=>(await read()).at(-1).payload.method),"estimate");
    const pending = page.waitForEvent("download");
    await loc("#backups summary").click();
    await loc("#export").click();
    const backup=await pending;
    const contents=fs.readFileSync(await backup.path(),"utf8");
    assert.doesNotMatch(contents,/latitude|longitude|accuracyM|private_only|gps/i);
    const backupData=JSON.parse(contents);
    await loc("#import").setInputFiles({name:"backup.json",mimeType:"application/json",buffer:Buffer.from(contents)});
    await waitStatus("すでに保存");
    await page.evaluate(() => localStorage.removeItem(KEY));
    await loc("#import").setInputFiles({name:"backup.json",mimeType:"application/json",buffer:Buffer.from(contents)});
    await waitStatus("バックアップを復元");
    const changed = structuredClone(backupData);
    changed.appendLog.at(-1).payload.seconds += 60;
    await loc("#import").setInputFiles({name:"changed.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(changed))});
    await waitStatus("取り込めませんでした");
    assert.equal(await page.evaluate(async()=>(await read()).length),backupData.appendLog.length);
    await loc("#gps-on").check();
    await loc("#gps-mode").selectOption("ok");
    await at(120);
    await loc("#start").click();
    await page.waitForFunction(() => document.getElementById("gps-result").textContent.includes("取得成功"));
    assert.equal(await page.evaluate(()=>[...mockEndpoints.values()][0].start.latitude),null);
    const storage = await page.evaluate(()=>JSON.stringify({...localStorage}));
    assert.doesNotMatch(storage,/latitude|longitude|accuracyM|private_only|gps/i);
    await at(110);
    await page.waitForFunction(()=>document.getElementById("clock-status").textContent.includes("変更"));
    for (const width of [320,1280]) {
      await page.setViewportSize({width,height:900});
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      if (width===1280) await page.screenshot({path:path.join(shots,"personal-1280-stopwatch.jpg"),quality:86});
    }
    assert.deepEqual(errors,[]);
  } finally {
    await context.close();
    fs.rmSync(profile,{recursive:true,force:true});
  }
}

(async () => {
  const browser = await chromium.launch(chromiumOptions);
  try {
    for (const edition of ["public","personal"]) {
      for (const width of [320,390,768,1280]) await checkWidth(browser,edition,width);
    }
  } finally { await browser.close(); }
  await checkDiary();
  console.log("Offline Chromium: 8 viewport/edition checks and persistent timer, revisions, backup, private mock GPS passed");
})().catch(error => { console.error(error);process.exitCode=1; });
