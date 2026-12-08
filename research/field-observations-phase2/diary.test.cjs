const assert=require("node:assert/strict");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||"playwright");
const file=pathToFileURL(path.join(__dirname,"diary.html")).href;
const key="kinoko_diary_synthetic_v1";

(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--no-sandbox"]});
 try{
  for(const width of [320,390,768,1280]){
   const ctx=await browser.newContext({offline:true,acceptDownloads:true,viewport:{width,height:850},hasTouch:width<600});
   const page=await ctx.newPage(),requests=[];
   const click=q=>width<600?page.locator(q).tap():page.locator(q).click();
   page.on("request",r=>requests.push(r.url()));
   await page.goto(file);
   await page.locator("input[type=date]").fill("2090-01-01");
   await click("#forecast");
   await page.waitForFunction(()=>document.querySelector("#status").textContent.includes("模擬候補を保存しました"));
   await page.locator("input[name=minutes]").fill("20");
   await page.locator("select[name=result]").selectOption("none_seen");
   await click("#save-visit");
   await page.waitForFunction(()=>document.querySelector("#entries").textContent.includes("撮影なし"));
   assert.match(await page.locator("#entries").innerText(),/一致記録なし/);
   await page.locator("select[name=result]").selectOption("few");
   await click("summary");
   await page.locator('[value=demo_02]').check();
   await click("#save-visit");
   await page.waitForFunction(()=>document.querySelector("#entries").textContent.includes("模擬種B（2位）"));
   const first=await page.evaluate(k=>JSON.parse(localStorage.getItem(k))[0],key);
   assert.equal(first.payload.candidates.length,3);
   assert.equal(first.payload.dataVersion,"synthetic-v1");
   const dl=page.waitForEvent("download");await click("#export");assert.equal((await dl).suggestedFilename(),"kinoko-diary-demo.json");
   await page.reload();
   await page.waitForFunction(()=>document.querySelector("#entries").textContent.includes("模擬種B（2位）"));
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
   await page.evaluate(k=>{const a=JSON.parse(localStorage.getItem(k));a[0].payload.model="invalid";localStorage.setItem(k,JSON.stringify(a));},key);
   await page.reload();
   await page.waitForFunction(()=>document.querySelector("#status").textContent.includes("整合性"));
   assert.equal(requests.every(u=>u.startsWith("file:")),true);
   await ctx.close();
  }
  console.log("Chromium: 320, 390, 768, 1280 px; offline, no photo, frozen ranking, match, export, reload and tamper check");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
