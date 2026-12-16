// Only local generated folders. No data output, user profile, external pages or GPS.
"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const {pathToFileURL}=require("node:url");
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || "playwright");
const [full,pack,shots]=process.argv.slice(2).map(p=>path.resolve(p));
const load=folder=>JSON.parse(fs.readFileSync(path.join(folder,"demo.js"),"utf8").split(" = ")[1].trim().slice(0,-1));
const pageURL=(folder,name="index")=>pathToFileURL(path.join(folder,name+".html")).href;
fs.mkdirSync(shots,{recursive:true});
async function run(browser,width,folder){
  const info=load(folder);
  const ctx=await browser.newContext({offline:true,viewport:{width,height:width>800?900:844},hasTouch:width<800});
  const p=await ctx.newPage(),error=[];
  p.on("pageerror",()=>error.push("page error"));
  p.on("request",r=>{if(/^https?:/.test(r.url()))error.push("network request");});
  p.setDefaultTimeout(5000);
  const l=s=>p.locator(s);
  const check=async()=>{assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"overflow");assert.equal(error.length,0);};
  const click=async s=>width<800?l(s).tap():l(s).click();
  const slide=async(s,n)=>l(s).evaluate((el,n)=>{el.value=n;el.dispatchEvent(new Event("input"));},n);
  const ids=async s=>l(s+" article [data-favorite]").evaluateAll(nodes=>nodes.map(x=>x.dataset.favorite));
  const shot=async name=>{if(!info.detail && [1280,390].includes(width))await p.screenshot({path:path.join(shots,"v50-"+width+"-"+name+".jpg"),quality:88});};
  const match=(a,b)=>assert.ok(JSON.stringify(a)===JSON.stringify(b),"display vs aggregate");
  await p.clock.setFixedTime(new Date(info.asOf+"T02:00:00Z"));
  await p.goto(pageURL(folder));await check();
  if(info.filterVersion)await l("#season-level").selectOption("all");
  const now=info.forecast.all[0];
  match(await ids("#cards"),now.normal);
  await l("#results").evaluate(x=>x.scrollIntoView());
  await p.evaluate(()=>Promise.all([...document.images].filter(x=>x.getBoundingClientRect().top<innerHeight).map(x=>x.decode())));
  await shot("cards");
  if(width===1280 && !info.detail){
    const input=require("node:child_process").execFileSync("git",["show",info.pages+":portal-data.json"],{maxBuffer:20000000});
    await p.setInputFiles("#local-portal",{name:"portal-data.json",mimeType:"application/json",buffer:input});
    await p.waitForFunction(()=>photoIndex.size>0);
    assert.ok(await p.evaluate(()=>{
      const [url,id]=photoIndex.entries().next().value;
      const raw=JSON.stringify({[url+"?width=480"]:true});
      localStorage.setItem("lg_favorites",raw);
      updateFavorites();
      const ok=auto.has(id);
      favorite.set(id,false);updateFavorites();
      const unchanged=localStorage.getItem("lg_favorites")===raw;
      favorite.set(id,null);localStorage.removeItem("lg_favorites");updateFavorites();
      return ok && unchanged;
    }));
  }
  assert.ok(await l("#cards img").count());
  assert.ok(await l("#cards a[href]").evaluateAll(links=>links.every(a=>a.href.endsWith(encodeURIComponent(a.closest("article").querySelector("h3").textContent)+".html") && a.rel.includes("noreferrer"))));
  await l("#cards .live-guide summary").first().click();await check();
  await l("#cards .species-star").first().click();await click("#favorite-only");
  match(await ids("#cards"),now.normal.slice(0,1)); await click("#favorite-only");
  await slide("#week",2);match(await ids("#cards"),info.forecast.all[2].normal);
  await click("#tab-trend");assert.equal(await l("#trend-week").inputValue(),"2");
  await slide("#trend-week",1);assert.equal(await l("#week").inputValue(),"1");
  match(await ids("#weekly-cards"),info.forecast.all[1].normal.slice(0,6));
  await check();
  await click("#tab-cards");await click("#reset");await l("#lane").selectOption("reference");
  match(await ids("#cards"),now.reference.map(x=>x[0]));
  for(const status of ["yes","no"]){
    await l("#photo-status").selectOption(status);
    match(await ids("#cards"),now.reference.map(x=>x[0]).filter(k=>info.species.find(s=>s.id===k).photographed===(status==="yes")));
  }
  assert.equal(await l("#cards a[href]").count(),now.reference.filter(([k])=>info.species.find(s=>s.id===k).guide && !info.species.find(s=>s.id===k).photographed).length);
  await l("#photo-status").selectOption("");await check();
  await click("#tab-trend");
  const month=Object.keys(info.counts.national).filter(k=>!k.startsWith("w")).sort().at(-1);
  assert.equal(await l("#calendar-year").inputValue(),month.slice(0,4));
  await l("#calendar-year").selectOption(month.slice(0,4));
  await click('[data-month-header="'+Number(month.slice(-2))+'"]');
  assert.equal(await l("#month-cards article").count(),Math.min(24,Object.keys(info.counts.national[month]).length));
  await l("#lane").selectOption("normal");
  if(info.detail){
    await click("#tab-map");
    const cities=Object.keys(info.forecast).filter(k=>k.length===5);
    for(const city of cities){
      await l("#region").selectOption(city);
      match(await ids("#map-cards"),info.forecast[city][0].normal);
      assert.ok(await l(".map-selection-outline").getAttribute("d"));
      await slide("#week",3);match(await ids("#map-cards"),info.forecast[city][3].normal);
      await click("#reset");await check();
    }
    const empty=await p.evaluate(()=>NAV_BOUNDARIES.find(r=>!NAV_DATA.forecast[r.id]).id);
    await l("#region").selectOption(empty);
    assert.equal(await l("#map-cards article").count(),0);
    assert.match(await l("#map-selection").innerText(),/資料不足/);
    await l("#region").selectOption("all");
  }else assert.equal(await l("#tab-map").count(),0);
  await click("#tab-trend");
  const scopes=Object.keys(info.counts).filter(k=>k!=="national");
  let months=0;
  for(const scope of scopes){
    if(info.detail)await l("#calendar-region").selectOption(scope);
    const bins=info.counts[scope];
    for(const [key,values] of Object.entries(bins)){
      if(key.startsWith("w"))continue;
      const [year,m]=key.split("-");
      await l("#calendar-year").selectOption(year);
      const selector='[data-month-header="'+Number(m)+'"]';
      if(await l(selector).getAttribute("aria-pressed")!=="true")await l(selector).click();
      const keys=await ids("#month-cards");
      match(keys.sort(),Object.keys(values).sort((a,b)=>values[b]-values[a]||info.species.findIndex(s=>s.id===a)-info.species.findIndex(s=>s.id===b)).slice(0,24).sort());
      months++;
    }
    const key=Object.keys(bins).find(k=>k.startsWith("w"));
    if(!key)continue;
    await p.evaluate(day=>{get("archive-date").value=day;get("archive").requestSubmit();},new Date(Date.parse(info.asOf)+604800000*Number(key.slice(1))).toISOString().slice(0,10));
    assert.match(await l("#mode").innerText(),/過去/);
    match((await ids("#weekly-cards")).sort(),Object.keys(bins[key]).sort((a,b)=>bins[key][b]-bins[key][a]||a.localeCompare(b)).slice(0,6).sort());
    await check();
  }
  await click("#diary-link");await p.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady);
  assert.ok(await p.evaluate(()=>linkedForecast?.retrospective));
  await click("#forecast");await p.waitForFunction(()=>savedForecast!==null);
  assert.ok(await p.evaluate(async()=>(await read())[0].payload.retrospective));
  await ctx.close();
  console.log(width,info.detail?"local":"portable","calendar bins",months,"PASS");
}
async function diary(browser,width){
  const info=load(pack);
  const ctx=await browser.newContext({offline:true,viewport:{width,height:844}});
  const p=await ctx.newPage();p.setDefaultTimeout(6000);
  const fixed=Math.max(Date.parse(info.asOf+"T02:00:00Z"),Date.parse(info.generatedAt)+60000);
  await p.clock.setFixedTime(new Date(fixed));
  await p.goto(pageURL(pack));
  if(info.filterVersion)await p.selectOption("#season-level","all");
  await p.evaluate(()=>localStorage.setItem("kinoko_diary_v4_log","[]"));
  await p.click("#diary-link");await p.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady);
  await p.click("#forecast");await p.waitForFunction(()=>savedForecast!==null);
  const snap=await p.evaluate(async()=>JSON.stringify((await read())[0]));
  const f=JSON.parse(snap).payload;
  assert.equal(f.dataVersion,info.version);
  assert.ok(f.candidates.every(c=>c.lane==="normal"?info.forecast.all[0].normal[c.rank-1]===c.species:info.forecast.all[0].reference[c.rank-1][0]===c.species));
  await p.clock.setFixedTime(new Date(fixed+5000));await p.click("#start");
  await p.locator('[data-state="found"]').first().click();
  await p.locator(".entry-fields").first().getByRole("textbox").fill("確認用");
  await p.reload();await p.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady);
  await p.clock.setFixedTime(new Date(fixed+17000));await p.click("#stop");
  await p.click("#save-visit");await p.waitForSelector("#saved-dialog[open]");
  await p.click("#close-saved");
  assert.ok(await p.evaluate(async()=>{
    const r=await read();return r[1].payload.details.rows[0].memo==="確認用" && !!matchFor(r,r[1])
      && !matchFor(r,{...r[1],payload:{...r[1].payload,method:"manual"}}) &&
      !matchFor(r,{...r[1],payload:{...r[1].payload,startedAt:r[0].payload.createdAt}});
  }));
  await p.evaluate(()=>{NAV_DATA.forecast.all[0].normal.reverse();NAV_DATA.version="a".repeat(64);});
  assert.ok(await p.evaluate(async s=>JSON.stringify((await read())[0])===s,snap));
  for(const tab of ["forecast","visit","revision"]){
    await p.click('[data-list="'+tab+'"]');assert.ok((await p.innerText("#history-help")).length>10);
    assert.ok(await p.evaluate(()=>innerWidth>=document.documentElement.scrollWidth));
  }
  await p.click("#backups summary");
  const [download]=await Promise.all([p.waitForEvent("download"),p.click("#export")]);
  const json=fs.readFileSync(await download.path());
  assert.equal(JSON.parse(json).origin,"personal_v5");assert.ok(JSON.stringify(JSON.parse(json).appendLog[0])===snap,"backup bytes");
  assert.ok(await p.evaluate(()=>localStorage.getItem("kinoko_diary_v4_log")==="[]"));
  const fresh=await browser.newContext({offline:true});const page=await fresh.newPage();
  await page.goto(pageURL(pack,"diary"));await page.waitForFunction(()=>typeof diaryReady!=="undefined" && diaryReady);
  await page.setInputFiles("#import",{name:"backup.json",mimeType:"application/json",buffer:json});
  await page.waitForFunction(()=>document.getElementById("status").textContent.includes("復元しました"),null,{timeout:5000});
  const restored=await page.evaluate(async()=>JSON.stringify((await read())[0]));assert.ok(restored===snap,"restore mismatch "+width+" "+restored.length+" "+snap.length);
  await fresh.close();await ctx.close();console.log(width,"forecast, timer, memo, provenance and backup PASS");
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--no-sandbox"]});
  try {await Promise.all([320,390,768,1280].map(async w=>{await run(browser,w,pack);await diary(browser,w);await run(browser,w,full);}));}
  finally {await browser.close();}
})().catch(e=>{console.error(e.stack.split("\n").slice(0,10).join("\n"));process.exitCode=1});
