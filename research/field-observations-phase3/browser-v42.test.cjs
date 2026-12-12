const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||"playwright");
const [build,shots,before]=process.argv.slice(2).map(p=>path.resolve(p));
fs.mkdirSync(shots,{recursive:true});
const url=(base,file)=>pathToFileURL(path.join(base,"personal",file)).href;
const date=new Date("2026-12-12T01:00:00Z");
const basePayload={date:"2026-12-09",area:"shizuoka",createdAt:"2026-12-09T04:00:00.000Z",timeZone:"Asia/Tokyo",
  seconds:1800,method:"estimate",precision:"approximate",sessionId:null,originalClock:null,startedAt:null,endedAt:null,
  replaces:null,viewed:null,result:"observed",photo:false,habitat:null,species:[]};
async function seedLegacy(page) {
  await page.evaluate(async payload=>{
    const row={ordinal:1,previous:null,kind:"visit",payload};
    const hash=await digest(row);
    localStorage.setItem(KEY,JSON.stringify([{...row,hash}]));
    localStorage.setItem("kinoko_diary_v41_draft",JSON.stringify({fields:{date:"2026-12-09",area:"shizuoka",minutes:"30"},
      photo:false,legacy:[],linkedForecast:null,savedForecast:null,reviewRows:[],editing:hash,touched:true}));
  },basePayload);
}
async function context(browser,width) {
  const c=await browser.newContext({offline:true,acceptDownloads:true,reducedMotion:width<600?"reduce":"no-preference",
    viewport:{width,height:900}});
  const page=await c.newPage();await page.clock.setFixedTime(date);return {c,page};
}
async function openFromNav(page,base,past=false) {
  await page.goto(url(base,"index.html"));
  await page.locator("#region").selectOption("22130");
  if (past) await page.locator("#week").fill("-1");
  await page.locator("#diary-link").click();
}
async function regress(browser,width) {
  const {c,page}=await context(browser,width);
  const errors=[];page.on("pageerror",err=>errors.push(err.message));
  const l=s=>page.locator(s), wait=(selector,part)=>page.waitForFunction(([s,p])=>document.querySelector(s)?.textContent.includes(p),[selector,part]);
  await page.goto(url(build,"diary.html"));
  await seedLegacy(page);
  await openFromNav(page,build);
  const first=l(".entry-fields").first();
  await first.waitFor();
  assert.equal(await l("#entry-h").textContent(),"新しい探索記録");
  await l("#resume-edit").waitFor();
  await first.getByLabel("一言メモ（任意）").fill("新規下書きの保護");
  await l("#resume-edit").click();
  await wait("#edit-target","2026-12-09");
  assert.equal(await l(".entry-fields").count(),0);
  page.once("dialog",d=>d.accept());
  await l("#cancel-edit").click();
  assert.equal(await first.getByLabel("一言メモ（任意）").inputValue(),"新規下書きの保護");
  await first.locator('[data-state="found"]').click();
  await first.locator('[data-state="searched"]').click();
  assert.equal(await first.locator('[aria-pressed="true"]').getAttribute("data-state"),"searched");
  await l("#add-found").click();
  await l(".entry-fields.extra").getByLabel("候補外の発見（仮名可）").fill("仮のキノコ");
  page.once("dialog",d=>d.dismiss());
  await l(".entry-fields.extra").getByRole("button",{name:"このキノコを削除"}).click();
  assert.equal(await l(".entry-fields.extra").count(),1);
  await l("#clock-edit summary").click();
  await l('[name="minutes"]').fill("25");
  for(const [failure,message] of [["QuotaExceededError","容量"],["SecurityError","拒否"],["readback","読み戻して"],["invalid","形式"]]){
    await page.evaluate(failure=>{
      window.oldSet=Storage.prototype.setItem;window.oldGet=Storage.prototype.getItem;
      if(failure==="invalid"){window.wasLog=localStorage.getItem(KEY);localStorage.setItem(KEY,"{}");return;}
      if(failure==="readback"){
        // The write reaches storage, then verification observes an unexpected response.
        Storage.prototype.setItem=function(key,value){const r=window.oldSet.call(this,key,value);
          if(key===KEY) window.afterWrite=true;return r;};
        Storage.prototype.getItem=function(key){if(key===KEY&&window.afterWrite) return null;return window.oldGet.call(this,key);};
        return;
      }
      Storage.prototype.setItem=function(key,value){if(key===KEY) throw new DOMException("simulated",failure);return window.oldSet.call(this,key,value);};
    },failure);
    await l("#save-visit").click();
    await wait("#save-status",message);
    assert.equal(await first.getByLabel("一言メモ（任意）").inputValue(),"新規下書きの保護");
    assert.equal(await l("#save-receipt").isVisible(),false);
    await page.evaluate(failure=>{
      Storage.prototype.setItem=window.oldSet;Storage.prototype.getItem=window.oldGet;
      if(failure==="invalid") localStorage.setItem(KEY,window.wasLog);
    },failure);
  }
  await l("#save-visit").evaluate(button=>{button.click();button.click();});
  await l("#saved-dialog[open]").waitFor();await wait("#save-status","探索を保存しました");
  assert.match(await l("#receipt-data").textContent(),/25分.*未発見 1種.*メモ 1件/);
  assert.equal(await page.evaluate(async()=>(await read()).length),2);
  await l("#close-saved").click();
  await l("#receipt-actions").getByRole("button",{name:"ブログ執筆用の記録"}).click();
  assert.doesNotMatch(await l("#blog-copy-text").inputValue(),/新規下書きの保護/);
  await l("#copy-memos").check();assert.match(await l("#blog-copy-text").inputValue(),/新規下書きの保護/);
  await l("#close-blog").click();
  await page.evaluate(()=>localStorage.removeItem(DRAFT));
  await openFromNav(page,build,true);
  await wait("#linked-scope","事後入力用");
  assert.equal((await l('[name="date"]').inputValue())<"2026-12-12",true);
  await l("#forecast").click();await wait("#status","事後入力用");
  assert.equal(await page.evaluate(async()=>(await read()).at(-1).payload.model),"retrospective-fixture-v42");
  const pending=page.waitForEvent("download");
  await l("#backups summary").click();
  await l("#export-draft").click();
  const backup=await pending;
  assert.match(backup.suggestedFilename(),/draft-v4\.3-2026-12/);
  const contents=fs.readFileSync(await backup.path());
  await l('[name="date"]').fill("2026-12-01");
  page.once("dialog",d=>d.dismiss());
  await l("#import-draft").setInputFiles({name:"draft.json",mimeType:"application/json",buffer:contents});
  await page.waitForFunction(()=>document.querySelector("#import-draft").value==="");
  assert.equal(await l('[name="date"]').inputValue(),"2026-12-01");
  page.once("dialog",d=>d.accept());
  await l("#import-draft").setInputFiles({name:"draft.json",mimeType:"application/json",buffer:contents});
  await wait("#draft-status","バックアップから復元");
  assert.equal(await l('[name="date"]').inputValue(),"2026-12-05");
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await l("#entry-h").scrollIntoViewIfNeeded();
  await page.screenshot({path:path.join(shots,"v42-diary-"+width+".jpg")});
  await page.evaluate(async payload=>{
    const row={ordinal:1,previous:null,kind:"visit",payload:{...payload,species:["shiitake"],details:{
      forecast:null,rows:[{id:"shiitake",name:null,memo:"旧版",state:"searched",source:"blog",identified:true}]
    }}};
    localStorage.setItem(KEY,JSON.stringify([{...row,hash:await digest(row)}]));
    localStorage.removeItem(DRAFT);
  },basePayload);
  await page.goto(url(build,"diary.html"));
  await wait("#entries","食い違い");
  await l("#entries").getByRole("button",{name:"確認・修正"}).click();
  await l(".needs-review").first().waitFor();
  await l("#save-visit").click();
  await wait("#save-status","確認結果を選んで");
  await l(".entry-fields [data-state=unchecked]").click();
  await l("#save-visit").click();
  await l("#saved-dialog[open]").waitFor();await wait("#save-status","探索を保存しました");
  assert.deepEqual(await page.evaluate(async()=>(await read()).at(-1).payload.species),[]);
  await page.goto(url(build,"index.html"));
  await l("#tab-map").click();
  const geometry=await page.evaluate(()=>[...document.querySelectorAll("[data-area]")].map(el=>[el.dataset.area,el.getAttribute("d")]).sort((a,b)=>a[1].length-b[1].length));
  for (const [id,d] of [geometry[0],geometry.at(-1),geometry.find(r=>r[0]==="19201")]) {
    await l("#region").selectOption(id);
    const outline=l(".map-selection-outline");
    const expected=await page.evaluate(id=>NAV_DATA.outlines[id],id);
    assert.equal(await outline.getAttribute("d"),expected ?? d);
    if(id==="22130"){
      assert.notEqual(expected,d);
      assert.equal((expected.match(/M/g)??[]).length,1,"Hamamatsu is drawn with one exterior across ward seams");
    }
    assert.deepEqual(await outline.evaluate(el=>{
      const style=getComputedStyle(el);
      return [style.fill,style.strokeWidth,style.vectorEffect,
        Boolean(el.compareDocumentPosition(el.parentNode.querySelector(".map-label")) & Node.DOCUMENT_POSITION_FOLLOWING)];
    }),["none","3.8px","non-scaling-stroke",true]);
  }
  await l("#region").selectOption("22130");
  await l(".map-graphic").screenshot({path:path.join(shots,"v42-map-"+width+".jpg")});
  await l("#diary-link").click();
  await l("#entry-h").waitFor();
  await l("#start").click();
  await wait("#clock-status","探索中");
  await page.clock.setFixedTime(new Date(+date+8000));
  await l("#stop").click();
  await wait("#clock-status","計時を終了");
  const timer=await page.evaluate(()=>JSON.parse(localStorage.getItem(ACTIVE)));
  await page.evaluate(()=>{
    window.oldSet=Storage.prototype.setItem;
    Storage.prototype.setItem=function(k,v){
      if (k===KEY) throw new DOMException("simulated","QuotaExceededError");
      return window.oldSet.call(this,k,v);
    };
  });
  await l("#save-visit").click();
  await wait("#save-status","容量");
  assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem(ACTIVE))),timer);
  assert.equal(await l("#elapsed").textContent(),"00:00:08");
  await page.evaluate(()=>{Storage.prototype.setItem=window.oldSet;});
  await l("#save-visit").click();
  await l("#saved-dialog[open]").waitFor();await wait("#save-status","探索を保存しました");
  assert.equal(await page.evaluate(()=>localStorage.getItem(ACTIVE)),null);
  assert.deepEqual(errors,[]);
  await c.close();
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--no-sandbox"]});
  try {
    if(before){
      const {c,page}=await context(browser,1280);
      await page.goto(url(before,"diary.html"));await seedLegacy(page);await openFromNav(page,before);
      await page.locator("#cancel-edit").waitFor();
      assert.equal(await page.locator(".entry-fields").count(),0);
      console.log("Ver.4.1 old edit hides linked candidate fields: reproduced");
      await c.close();
    }
    for(const width of [390,1280])await regress(browser,width);
    console.log("Ver.4.2 diary protection: 390px and 1280px passed");
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
