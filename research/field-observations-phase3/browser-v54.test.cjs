"use strict";
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||"playwright");
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const {spawn}=require("node:child_process");
const shots=path.resolve(process.argv[2]);
fs.mkdirSync(shots,{recursive:true});
const driver=spawn(process.env.PYTHON||"python",["test_server54.py"],{stdio:["pipe","pipe","inherit"]});
const pipe=require("node:readline").createInterface({input:driver.stdout})[Symbol.asyncIterator]();
const fault=async cmd=>{driver.stdin.write(cmd+"\n");assert.equal((await pipe.next()).value,"true");};
let url,codes,browser;
const status=(p,path)=>p.evaluate(path=>fetch(path).then(r=>r.status),path);
const openTools=async p=>{
  if(!await p.locator("#labbar details").evaluate(e=>e.open))await p.click("#labbar summary");
};
const waitDiary=async p=>p.waitForFunction(()=>globalThis.Lab && typeof diaryReady!=="undefined" && diaryReady);
const waitNav=async p=>p.waitForFunction(()=>typeof state!=="undefined" && !!document.querySelector("#tab-cards"));
async function shot(p,w,name){
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+" overflow "+w);
  if([390,1280].includes(w))await p.screenshot({path:path.join(shots,name+"-"+w+".jpg"),quality:90});
}
async function start(w){
  const c=await browser.newContext({viewport:{width:w,height:880},hasTouch:w<=390,timezoneId:"Asia/Tokyo"});
  const p=await c.newPage();
  p.setDefaultTimeout(6500);
  p.on("pageerror",e=>{throw e;});
  p.on("request",r=>{
    assert.ok(r.url().startsWith(url)||r.url().startsWith("blob:"),"external request");
    if(r.method()==="POST")assert.ok(["login","logout","manage/prepare","manage/simulate","manage/rollback"].includes(r.url().replace(url+"api/","")));
  });
  await p.goto(url);
  await p.waitForFunction(()=>navigator.serviceWorker.controller);
  return p;
}
async function login(p,user="family"){
  await p.selectOption("#profile",user);
  await p.fill("#code",codes[user]);
  await p.click("#enter button");await waitNav(p);
  assert.equal(await p.evaluate(()=>Lab.user),user);
}
async function preview(w){
  const p=await start(w),ctx=p.context();
  await shot(p,w,"login");
  for(const path of ["/api/data/family","/api/manage/view","/synthetic1.json","/demo.js","/api/manage/office.html"])
    assert.equal(await status(p,path),401);
  await p.fill("#code","wrong");await p.click("#enter button");
  await p.waitForFunction(()=>document.querySelector("#entry-note").innerText.includes("コード"));
  await login(p);
  assert.equal(await status(p,"/api/data/guest"),403);
  assert.equal(await status(p,"/api/manage/office.html"),403);
  await p.evaluate(async()=>{await caches.open("kinoko-shell-unrelated");});
  await ctx.setOffline(true);
  await p.reload();await waitNav(p);
  await p.waitForSelector("#signal[data-off]");
  await shot(p,w,"nav");
  await p.selectOption("#season-level","all");
  const icon=p.locator("#cards .representative-photo").first();
  await icon.scrollIntoViewIfNeeded();
  await icon.evaluate(i=>i.decode());
  assert.equal(await icon.evaluate(i=>i.naturalWidth),192);
  await shot(p,w,"cards");
  await p.selectOption("#season-level","season");
  await p.click(".blog-back");
  assert.match(await p.innerText("#notice"),/通信/);

  await p.click("#tab-map");
  await p.waitForSelector("#notice",{state:"hidden"});
  await p.selectOption("#region","22130");
  await p.locator("#map").scrollIntoViewIfNeeded();
  await shot(p,w,"map");
  assert.ok(await p.locator(".map-selection-outline").count());
  await p.click("#tab-trend");
  await p.locator("#trend-week").press("ArrowRight");
  assert.equal(await p.inputValue("#week"),"1");
  assert.ok(await p.locator("#calendar tr").count()>1);
  await p.locator("#trend-week").scrollIntoViewIfNeeded();await shot(p,w,"trend");
  await p.click("#reset");
  await p.click("#diary-link");await waitDiary(p);
  assert.ok(await p.evaluate(()=>linkedForecast?.scope==="22130"));
  await p.click("#forecast");await p.waitForFunction(()=>savedForecast!==null);
  const hash=await p.evaluate(()=>savedForecast);
  assert.equal(await p.isChecked("#gps-on"),false);
  await p.check("#gps-on");
  await p.selectOption("#gps-mode",w===320?"failed":w===768?"denied":"ok");
  await p.click("#start");
  await p.waitForFunction(()=>mockEndpoints.get(active.id)?.start);
  assert.equal(await p.evaluate(()=>mockEndpoints.get(active.id).start.status),w===320?"failed":w===768?"denied":"ok");
  await p.locator('[data-state="found"]').first().click();
  await p.locator(".entry-fields").first().getByRole("textbox").fill("合成メモ");
  await p.click("#replica summary");await p.click("#replicate");
  assert.match(await p.innerText("#replica-status"),/未同期/);
  if(w!==390){
    await p.reload();await waitDiary(p);
    assert.ok(await p.evaluate(()=>!!active && !active.end));
    await p.check("#gps-on");
  }
  await p.waitForTimeout(1100);
  await p.click("#stop");await p.waitForFunction(()=>mockEndpoints.get(active.id)?.end);
  await p.click("#erase-start");
  assert.ok(await p.evaluate(()=>!mockEndpoints.get(active.id).start && !!mockEndpoints.get(active.id).end));
  await p.click("#erase-end");
  assert.ok(await p.evaluate(()=>!mockEndpoints.get(active.id).end));
  await p.click("#save-visit");await p.waitForSelector("#saved-dialog[open]");
  await shot(p,w,"saved");await p.click("#close-saved");
  await p.reload();await waitDiary(p);
  assert.ok(await p.evaluate(async h=>{
    const r=await read();return r[0].hash===h&&r[1].payload.details.rows[0].memo==="合成メモ"&&
      !/accuracyM|latitude|longitude|capturedAt/.test(JSON.stringify(r)+blogText(r[1].payload,true));
  },hash));
  await p.click("#backups summary");
  const d=p.waitForEvent("download");await p.click("#export");
  const backup=JSON.parse(fs.readFileSync(await (await d).path(),"utf8"));
  assert.equal(backup.origin,"synthetic_lab54_family");
  assert.ok(!/accuracyM|latitude|longitude|capturedAt/.test(JSON.stringify(backup)));
  await ctx.setOffline(false);
  await openTools(p);await p.click("#refresh-pack");
  await p.waitForFunction(()=>document.querySelector("#replica-status").textContent.includes("同期済み"));
  await p.click("#replica summary");
  await p.click("#replicate");await p.waitForTimeout(100);
  assert.ok(await p.evaluate(async()=>{
    const rows=await read(),other=structuredClone(rows);
    other[1].payload.details.rows[0].memo="もう一方の端末";
    const {hash,...base}=other[1];other[1].hash=await digest(base);
    Lab.store.setItem("replica",JSON.stringify([await checked(other)]));
    return rows.length===2;
  }));
  await p.click("#replicate");
  await p.waitForFunction(()=>document.querySelector("#replica-status").textContent.includes("競合"));
  await p.click("#replicate");await p.waitForTimeout(100);
  assert.equal(await p.evaluate(()=>JSON.parse(Lab.store.getItem("replica")).length),2);
  p.on("dialog",d=>d.accept());
  await p.click("#hide-replica");await p.waitForFunction(()=>!Lab.store.getItem("replica"));
  await p.click("#restore-replica");await p.waitForFunction(()=>JSON.parse(Lab.store.getItem("replica"))?.length===2);
  await p.click("#branch-export");await shot(p,w,"mirror");
  if(w===390)await ctx.setOffline(true);
  await openTools(p);await p.click("#leave");await p.waitForSelector("#enter");
  if(w===390){
    assert.equal(await p.evaluate(()=>localStorage.getItem("lab54.revoke")),"1");
    await ctx.setOffline(false);
    await p.waitForFunction(()=>!localStorage.getItem("lab54.revoke"));
  }
  assert.equal(await status(p,"/api/data/family"),401);
  assert.ok(await p.evaluate(async()=>{
    const db=await new Promise(resolve=>{let r=indexedDB.open("lab54");r.onsuccess=()=>resolve(r.result)});
    const n=await new Promise(resolve=>{let r=db.transaction("packs").objectStore("packs").count();r.onsuccess=()=>resolve(r.result)});
    db.close();
    return n===0&&(await Promise.all((await caches.keys()).map(async k=>
      (await (await caches.open(k)).keys()).every(x=>!x.url.includes("/api/"))))).every(Boolean);
  }));
  await login(p,"guest");await p.click("#diary-link");await waitDiary(p);
  assert.equal(await p.evaluate(async()=>(await read()).length),0);
  await p.setInputFiles("#import",{name:"lab.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(backup))});
  await p.waitForFunction(()=>document.querySelector("#status").textContent.includes("取り込めません"));
  await openTools(p);await p.click("#leave");await p.waitForSelector("#enter");
  await login(p);await p.click("#diary-link");await waitDiary(p);
  assert.equal(await p.evaluate(async()=>(await read())[0].hash),hash);
  await ctx.close();
  console.log(w,"offline, calendar, map, journal, isolation, mock location and fork checks passed");
}
async function updates(){
  const a=await start(1280),p=await start(390);
  await login(a,"manager");await openTools(a);await a.click("#manage");
  await a.waitForSelector("#prepare:enabled");await shot(a,1280,"manager");
  await a.setViewportSize({width:390,height:880});await shot(a,390,"manager");
  assert.equal(await status(a,"/api/manage/publish"),403);
  await login(p);
  await p.click("#diary-link");await waitDiary(p);await p.click("#forecast");
  await p.waitForFunction(()=>savedForecast!==null);
  const original=await p.evaluate(()=>Lab.store.getItem(KEY));
  await p.click("#start");await p.click(".return-button");await waitNav(p);
  await a.click("#prepare");await a.click("#simulate");await a.waitForSelector("#rollback:enabled");
  await openTools(p);
  const refresh=async()=>{await p.click("#refresh-pack");await p.waitForSelector("#apply-pack:visible");};
  await fault("bad-data");
  await p.click("#refresh-pack");
  await p.waitForFunction(()=>document.querySelector("#updates").textContent.includes("失敗"));
  assert.equal(await p.evaluate(()=>NAV_DATA.revision),1);
  await fault("reset");await refresh();await p.click("#apply-pack");
  assert.match(await p.innerText("#updates"),/日誌を保存/);
  await p.click("#diary-link");await waitDiary(p);
  await p.waitForTimeout(1100);await p.click("#stop");await p.click("#save-visit");
  await p.click("#close-saved");await p.click(".return-button");
  await waitNav(p);await openTools(p);await p.waitForSelector("#apply-pack");
  await p.evaluate(()=>{IDBObjectStore.prototype.put=()=>{throw new DOMException("full","QuotaExceededError")};});
  await p.click("#apply-pack");await p.waitForFunction(()=>document.querySelector("#updates").textContent.includes("空き容量"));
  await p.reload();await waitNav(p);await openTools(p);
  assert.equal(await p.evaluate(()=>NAV_DATA.revision),1);
  await p.context().setOffline(true);await p.click("#apply-pack");
  await p.waitForFunction(()=>document.querySelector("#updates").textContent.includes("空き容量"));
  await p.context().setOffline(false);await p.reload();await waitNav(p);await openTools(p);
  await p.click("#apply-pack");await p.waitForFunction(()=>globalThis.NAV_DATA?.revision===2);
  await p.click("#diary-link");await waitDiary(p);
  assert.equal(await p.evaluate(async()=>JSON.stringify([(await read())[0]])),original);
  await a.click("#rollback");await a.waitForSelector("#prepare:enabled");
  await p.click(".return-button");await waitNav(p);await openTools(p);
  await p.click("#apply-pack");await p.waitForFunction(()=>globalThis.NAV_DATA?.revision===1);
  await fault("expire");await p.reload();await p.waitForSelector("#enter");
  assert.equal(await p.locator("#cards").count(),0);
  await login(p);await p.evaluate(()=>{localStorage.setItem("lab54.active","invalid")});
  await p.context().setOffline(true);await p.reload();await p.waitForSelector("#enter");
  await p.context().setOffline(false);await login(p);
  await p.evaluate(async()=>{
    const name=(await caches.keys()).find(n=>n.startsWith("kinoko-shell-"));
    await (await caches.open(name)).delete("/app.js");
  });
  await p.reload();await waitNav(p);
  await fault("bad-shell");
  await p.evaluate(async()=>{const reg=await navigator.serviceWorker.ready;await reg.update().catch(()=>{});});
  await p.waitForTimeout(500);await p.context().setOffline(true);await p.reload();await waitNav(p);
  assert.ok(await p.evaluate(async()=>!(await navigator.serviceWorker.ready).waiting));
  console.log("manager, interrupted/corrupt updates, quota, active timer, rollback, expiry and stale shell passed");
}
(async()=>{
  try{
    let port;[port,codes]=JSON.parse((await pipe.next()).value);
    url="http://127.0.0.1:"+port+"/";
    browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--no-sandbox"]});
    await Promise.all([320,390,768,1280].map(preview));
    await updates();
  }finally{if(browser)await browser.close();driver.stdin.end();}
})().catch(e=>{console.error(e);process.exitCode=1});
