const assert = require("node:assert/strict");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const path = require("node:path");
const {pathToFileURL}=require("node:url");
const fs=require("node:fs");

const build=path.resolve(process.argv[2]), regional=path.resolve(process.argv[3]), shots=path.resolve(process.argv[4]);
const NodeFollowing=4;
const fixed=new Date("2026-12-12T01:00:00.000Z");
const url=(base,file)=>pathToFileURL(path.join(base,file)).href;

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--no-sandbox"]});
  try {
    for(const width of [390,1280]){
      const context=await browser.newContext({viewport:{width,height:920},offline:true,acceptDownloads:true,reducedMotion:width<600?"reduce":"no-preference"});
      const errors=[];
      const page=await context.newPage();
      page.on("pageerror",e=>errors.push(e.message));
      await page.clock.setFixedTime(fixed);
      await page.goto(url(build,"personal/index.html"));
      const l=selector=>page.locator(selector);
      await l("#tab-map").click();
      await l("#region").selectOption("22130");
      const overlay=l(".map-selection-outline");
      assert.equal(await overlay.getAttribute("d"),await page.evaluate(()=>NAV_DATA.outlines["22130"]));
      assert.equal(await overlay.evaluate(el=>el.compareDocumentPosition(el.parentElement.querySelector(".pref-name")) & Node.DOCUMENT_POSITION_FOLLOWING),NodeFollowing);
      assert.equal(await overlay.evaluate(el=>getComputedStyle(el).pointerEvents),"none");
      assert.equal(await overlay.evaluate(el=>getComputedStyle(el).animationName),width<600?"none":"selection-pulse");
      await l("#lane").selectOption("reference");
      await page.screenshot({path:path.join(shots,"v41-map-"+width+".jpg")});
      await l("#diary-link").click();
      await l(".entry-fields").first().waitFor();
      assert.ok(await l("a.return-button").count()===2);
      const guide=l(".entry-fields a").first();
      assert.equal(await guide.getAttribute("target"),"_blank");
      if (fs.existsSync(path.join(build,"personal/representative-photos"))) {
        await page.waitForFunction(()=>[...document.querySelectorAll(".entry-heading img")].some(img=>img.naturalWidth>0));
      }
      const n=l('button#forecast');
      await n.click();
      await page.waitForFunction(()=>document.querySelector("#status").textContent.includes("発生ナビの模擬候補を保存"));
      const frozen=await page.evaluate(async()=>(await read()).at(-1));
      await page.clock.setFixedTime(new Date(+fixed+2000));
      await l("#start").click();
      await l("#stop").waitFor();
      const first=l(".entry-fields").first();
      await first.locator('[data-state="found"]').click();
      await first.getByLabel("一言メモ（任意）").fill("非公開メモ候補");
      if(await l(".entry-fields [data-state=searched]").count()>1) await l(".entry-fields [data-state=searched]").nth(1).click();
      await l("#add-found").click();
      await l(".entry-fields").last().getByLabel("候補外の発見（仮名可）").fill("未同定の仮名");
      await l(".entry-fields").last().getByLabel("一言メモ（任意）").fill("別の記録");
      await l("a.return-button").last().click();
      await page.waitForFunction(()=>document.querySelector("#region")?.options.length>1);
      assert.equal(await l("#region").inputValue(),"22130");
      assert.equal(await l("#lane").inputValue(),"reference");
      assert.equal(await l("#tab-map").getAttribute("aria-selected"),"true");
      await l("#diary-link").click();
      await page.waitForFunction(()=>document.querySelectorAll(".entry-fields").length>0);
      assert.equal(await l(".entry-fields").first().getByLabel("一言メモ（任意）").inputValue(),"非公開メモ候補");
      assert.ok(await l("#start").isDisabled());
      assert.deepEqual(await page.evaluate(async()=>(await read())[0]),frozen);
      await page.clock.setFixedTime(new Date(+fixed+122000));
      await l("#stop").click();
      await l('[name="result"]').selectOption("none_seen");
      await l("#save-visit").click();
      await page.waitForFunction(()=>document.querySelector("#status").textContent.includes("探索結果を確認"));
      await l('[name="result"]').selectOption("observed");
      await l("#save-visit").click();
      await page.waitForFunction(()=>document.querySelector("#status").textContent.includes("探索を保存"));
      const p=await page.evaluate(async()=>(await read()).at(-1).payload);
      assert.ok(p.details.rows.some(r=>r.state==="found" && r.id));
      assert.ok(p.details.rows.some(r=>r.state==="unchecked"));
      assert.ok(p.details.rows.some(r=>r.state==="searched"));
      assert.ok(p.details.rows.some(r=>!r.id&&!r.identified&&r.name==="未同定の仮名"));
      assert.equal(p.details.forecast,frozen.hash);
      await page.screenshot({path:path.join(shots,"v41-diary-"+width+".jpg")});
      await l("#close-saved").click();
      await l("#save-receipt").getByRole("button",{name:"ブログ執筆用の記録"}).click();
      assert.doesNotMatch(await l("#blog-copy-text").inputValue(),/非公開メモ候補|未同定の仮名|22130/);
      await l("#copy-memos").check();
      assert.match(await l("#blog-copy-text").inputValue(),/非公開メモ候補/);
      await l("#blog-copy-text").fill("本人が確認した文面");
      await l("#copy-blog").click();
      await page.waitForFunction(()=>document.querySelector("#copy-status").textContent.includes("コピー"));
      assert.match(await l("#copy-status").textContent(),/コピー/);
      await page.screenshot({path:path.join(shots,"v41-copy-"+width+".jpg")});
      await l("#close-blog").click();
      await l("#entries").getByRole("button",{name:"確認・修正"}).click();
      await first.getByLabel("一言メモ（任意）").fill("追記・修正");
      await l("#save-visit").click();
      await page.waitForFunction(()=>document.querySelector("#status").textContent.includes("探索を保存"));
      const history=await page.evaluate(async()=>(await read()).filter(row=>row.kind==="visit"));
      assert.equal(history[0].payload.details.rows[0].memo,"非公開メモ候補");
      assert.equal(history[1].payload.details.rows[0].memo,"追記・修正");
      await page.goto(url(build,"personal/publication.html"));
      await l('[name="municipality"]').check();
      await l('[name="municipal_map"]').check();
      await l('[name="shiitake-region"]').check();
      const dl=page.waitForEvent("download");
      await l("#export-settings").click();
      const settings=JSON.parse(fs.readFileSync(await (await dl).path(),"utf8"));
      assert.equal(settings.municipal_map,true);
      assert.equal(settings.species.shiitake.region,false);
      await page.screenshot({path:path.join(shots,"v41-settings-"+width+".jpg")});
      await page.goto(url(regional,"public/index.html"));
      await l("#tab-map").click();
      assert.equal(await l("#map [data-area]").count(),2);
      assert.equal(await l("#diary-link").count(),0);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
      assert.deepEqual(errors,[]);
      await page.goto(url(build,"personal/diary.html"));
      const old=await page.evaluate(async()=>{
        const payload={date:"2026-12-10",area:"other",createdAt:"2026-12-10T03:00:00.000Z",
          timeZone:"Asia/Tokyo",seconds:600,method:"estimate",precision:"approximate",sessionId:null,
          originalClock:null,startedAt:null,endedAt:null,replaces:null,viewed:null,result:"observed",
          photo:false,habitat:null,species:["demo_01"]};
        const row={ordinal:1,previous:null,kind:"visit",payload};
        return [{...row,hash:await digest(row)}];
      });
      await page.evaluate(()=>localStorage.removeItem(KEY));
      await l("#import").setInputFiles({name:"legacy.json",mimeType:"application/json",buffer:Buffer.from(
        JSON.stringify({schema:4,origin:"synthetic_fixture",appendLog:old}))});
      await page.waitForFunction(()=>document.querySelector("#status").textContent.includes("バックアップを復元"));
      assert.deepEqual(await page.evaluate(()=>read()),old);
      await context.close();
    }
  } finally { await browser.close(); }
  console.log("Ver.4.1 integration: 390px and 1280px passed");
})().catch(e=>{console.error(e);process.exitCode=1;});
