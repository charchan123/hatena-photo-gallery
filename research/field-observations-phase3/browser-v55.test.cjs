"use strict";
// Ephemeral local HTTPS with a pinned SPKI. No certificate, test code or key is written to the evidence.
const {chromium}=require("playwright"),fs=require("node:fs"),path=require("node:path"),
  assert=require("node:assert/strict"),{execFileSync:exec}=require("node:child_process"),crypto=require("node:crypto");
const variant=process.argv[3]==="56"?"56":"55";
function getDevices(){
  return variant==="55"?lab.devices:lab.registry.read(()=>new Map(
    lab.registry.db.prepare("SELECT id,revoked FROM devices ORDER BY generation").all().map(d=>[d.id,d])));
}
const shots=path.resolve(process.argv[2]);
fs.mkdirSync(shots,{recursive:true});
const temp=fs.mkdtempSync("/tmp/field55-");
const secret=()=>crypto.randomBytes(24).toString("hex");
const phrase=secret(),marker=secret(),problems=[];
let url,browser,lab;
async function start(w){
  const ctx=await browser.newContext({viewport:{width:w,height:w===320?598:860},hasTouch:w<400,timezoneId:"Asia/Tokyo"});
  const p=await ctx.newPage();
  p.setDefaultTimeout(6500);
  p.on("pageerror",e=>{problems.push(e.name);console.log(e.name,e.stack?.split("\n").slice(1,3));});
  p.on("console",m=>{if(m.text().includes(marker)||m.text().includes(phrase))problems.push("console");});
  p.on("request",r=>{
    const s=r.url()+(r.postData()||"");
    if(!r.url().startsWith(url)&&!r.url().startsWith("blob:")||s.includes(marker)||s.includes(phrase))problems.push("request");
  });
  await p.addInitScript(name=>window.testDB=name,"field-lab"+variant);
  await p.goto(url);await p.waitForFunction(()=>navigator.serviceWorker.controller);
  return p;
}
const child=p=>p.frames().find(f=>/\/(nav|diary)\.html$/.test(f.url()));
const diary=async p=>{await p.frameLocator("#screen").locator("#start").waitFor();const f=child(p);await f.waitForFunction(()=>window.busy&&!window.busy());return f;};
async function login(p,user="family",code=true,pass=phrase){
  await p.selectOption("#who",user);
  await p.fill("#pass",pass);
  if(code)await p.fill("#code",lab.codes.get(user));
  await p.click("#enter");
  await p.waitForFunction(()=>window.bridge||document.querySelector("#error").textContent);
  return p.evaluate(()=>!!window.bridge);
}
async function snap(p,w,name){
  for(const f of [p.mainFrame(),child(p)].filter(Boolean))
    assert.ok(await f.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+" width "+w);
  if([390,1280].includes(w))await p.screenshot({path:path.join(shots,name+"-"+w+".png")});
}
const post=(p,resource,extra={})=>p.evaluate(async([r,x])=>(await fetch("/api/"+r,{method:"POST",
  headers:{"Content-Type":"application/json"},body:JSON.stringify({user:window.bridge?.user,device:"00000000-0000-0000-0000-000000000000",...x})})).status,[resource,extra]);
async function exercise(w){
  const p=await start(w),ctx=p.context();
  assert.ok(await post(p,"data")>=400);
  await snap(p,w,"lock");
  assert.ok(await login(p));
  const device=Array.from(getDevices().keys()).at(-1);
  assert.equal(await post(p,"manage",{device,revision:2}),403);
  assert.equal(await post(p,"data",{device,user:"guest"}),403);
  assert.equal(await post(p,"data",{device}),403);
  for(const page of ["synthetic1.json","/api/data","serve.mjs"])
    assert.ok(await p.evaluate(async url=>(await fetch(url)).status>=400,page));
  await p.frameLocator("#screen").locator("#tab-map").waitFor();
  await ctx.setOffline(true);
  let f=child(p);
  await snap(p,w,"nav");
  if(w===1280){
    await p.click("#settings");await p.click("#export");
    await p.waitForSelector("#keybox:visible");await p.click("#close");
  }
  await f.click("#tab-map");await f.selectOption("#region","22130");
  assert.ok(await f.locator(".map-selection-outline").count());
  await f.click("#tab-trend");await f.locator("#trend-week").press("ArrowRight");
  assert.equal(await f.inputValue("#week"),"1");
  assert.ok(await f.locator("#calendar tr").count()>1);
  await f.click("#reset");await f.click("#diary-link");f=await diary(p);
  assert.ok(await f.evaluate(()=>linkedForecast?.scope==="22130"));
  await f.click("#forecast");await f.waitForFunction(()=>savedForecast!==null);
  await f.evaluate(()=>Lab.flush());
  await f.evaluate(()=>{get("start").click();get("start").click();});
  await f.waitForFunction(()=>active&&!pending);
  const id=await f.evaluate(()=>active.id);
  await f.locator('[data-state="found"]').first().click();
  await f.locator(".entry-fields").first().getByRole("textbox").fill(marker);
  await f.evaluate(()=>Lab.flush());
  await p.reload();await p.waitForSelector("#enter");
  assert.ok(!await login(p,"family",false,secret()));
  assert.ok(await login(p,"family",false));f=await diary(p);
  assert.ok(await f.evaluate(([id,m])=>active.id===id&&reviewRows.some(r=>r.memo===m),[id,marker]));
  await p.waitForTimeout(1100);
  await f.click("#stop");await f.waitForFunction(()=>active.end&&!pending);
  await f.click("#save-visit");await f.waitForSelector("#saved-dialog[open]");
  await snap(p,w,"saved");await f.click("#close-saved");
  await p.click("#settings");await snap(p,w,"device");
  const dl=p.waitForEvent("download");
  await p.click("#export");await p.waitForSelector("#keybox:visible");
  const key=await p.inputValue("#recovery");
  const file=fs.readFileSync(await (await dl).path(),"utf8");
  assert.ok(![marker,key,phrase].some(x=>file.includes(x)));
  const old=await f.evaluate(async()=>({schema:4,origin:journalOrigin,appendLog:await read()}));
  assert.equal(old.appendLog.length,2);
  await scan(p,[key,marker,phrase]);
  if(w===390)await recovery(p,file,key,old,device);
  await ctx.close();
  console.log(w,"passed");
}
async function scan(p,strings){
  assert.ok(await p.evaluate(async terms=>{
    const db=await new Promise(resolve=>{const r=indexedDB.open(window.testDB);r.onsuccess=()=>resolve(r.result);});
    const text=[JSON.stringify(localStorage),JSON.stringify(sessionStorage)];
    for(const name of db.objectStoreNames){
      const values=await new Promise(resolve=>{const r=db.transaction(name).objectStore(name).getAll();r.onsuccess=()=>resolve(r.result);});
      text.push(JSON.stringify(values));
    }
    db.close();
    for(const name of await caches.keys()){
      const c=await caches.open(name);
      for(const r of await c.keys()){
        if(r.url.includes("/api/"))return false;
        text.push(await (await c.match(r)).text());
      }
    }
    return !terms.some(t=>text.some(s=>s.includes(t)));
  },strings));
}
async function recovery(source,file,key,old,device){
  // Source context unavailable. A new browser profile with different wrapping keys.
  await source.context().close();
  const p=await start(390);
  assert.ok(await login(p));
  await p.frameLocator("#screen").locator("#diary-link").click();let f=await diary(p);
  await f.click("#forecast");await f.waitForFunction(()=>savedForecast!==null);
  await f.evaluate(()=>Lab.flush());
  const prior=await f.evaluate(()=>savedForecast);
  async function load(doc,secretValue,success,legacy=false){
    if(!await p.isVisible("#panel"))await p.click("#settings");
    if(!await p.isVisible("#file"))await p.locator("#panel summary").first().click();
    await p.setInputFiles("#file",{name:"restore.k55",mimeType:"application/octet-stream",buffer:Buffer.from(doc)});
    if(!legacy)await p.fill("#restoreKey",secretValue);
    if(success){
      p.once("dialog",x=>{if(legacy)p.once("dialog",y=>y.accept());return x.accept();});
      await Promise.all([p.waitForEvent("load"),p.click(legacy?"#old":"#restore")]);
    }else{
      await p.click("#restore");await p.waitForFunction(()=>document.querySelector("#progress").textContent.includes("できません"));
    }
  }
  await load(file,"wrong",false);
  let tamper=JSON.parse(file);
  tamper.box.c=(tamper.box.c[0]==="A"?"B":"A")+tamper.box.c.slice(1);
  await load(JSON.stringify(tamper),key,false);
  assert.equal(await f.evaluate(()=>savedForecast===null),false);
  await p.evaluate(()=>{window.put=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(){throw new DOMException("full","QuotaExceededError");};});
  p.once("dialog",x=>x.accept());await load(file,key,false);
  await p.evaluate(()=>{IDBObjectStore.prototype.put=window.put;});
  await p.reload();assert.ok(await login(p,"family",false));
  assert.ok(await p.evaluate(h=>JSON.parse(bridge.store.getItem("kinoko_real_v5_log"))[0].hash===h,prior));
  await load(file,key,true);
  async function reopen(expected){
    assert.ok(await login(p,"family",false));
    await p.frameLocator("#screen").locator("#diary-link").click();
    f=await diary(p);
    assert.ok(await f.evaluate(async e=>(await read()).at(-1).hash===e,expected));
  }
  await reopen(old.appendLog.at(-1).hash);
  await p.click("#settings");await p.locator("#panel summary").first().click();
  p.once("dialog",d=>d.accept());
  await Promise.all([p.waitForEvent("load"),p.locator("#branches button").first().click()]);
  await reopen(prior);
  await load(JSON.stringify(old),"",true,true);await reopen(old.appendLog.at(-1).hash);
  await p.click("#settings");await p.locator("#panel summary").nth(1).click();await p.click("#list");
  p.once("dialog",d=>d.accept());await p.locator("#devices button").first().click();
  await p.waitForFunction(()=>document.querySelector("#progress").textContent.includes("解除"));
  assert.ok(getDevices().get(device).revoked&&![...lab.sessions.values()].some(x=>x.device===device));
  const next=secret();
  await p.fill("#next",next);
  await Promise.all([p.waitForEvent("load"),p.click("#change")]);
  assert.ok(!await login(p,"family",false));
  assert.ok(await login(p,"family",false,next));
  await p.context().setOffline(true);
  await p.click("#settings");
  await Promise.all([p.waitForEvent("load"),p.click("#logout")]);
  assert.ok(!await login(p,"family",false,next));
  await p.context().setOffline(false);assert.ok(await login(p,"family",true,next));
  assert.ok(await p.evaluate(()=>JSON.parse(bridge.store.getItem("kinoko_real_v5_log")).length===2));
  await p.click("#lock");await p.waitForSelector("#enter");
  assert.ok(await login(p,"guest"));
  await load(file,key,false);
  await p.context().close();
  console.log("recovery, quota, old JSON, branch, lost device, phrase change, offline logout, foreign account passed");
}
async function faults(){
  const p=await start(768),ctx=p.context();
  assert.ok(await login(p));
  const device=Array.from(getDevices().keys()).at(-1);
  const other=await ctx.newPage();
  await other.goto(url);assert.ok(!await login(other,"family",false));await other.close();
  await p.frameLocator("#screen").locator("#diary-link").click();
  let f=await diary(p);
  await p.evaluate(()=>{
    window.original=SubtleCrypto.prototype.encrypt;
    SubtleCrypto.prototype.encrypt=async()=>{throw Error("synthetic");};
  });
  await f.click("#start");await f.waitForFunction(()=>!pending);
  assert.ok(await f.evaluate(()=>!active&&!Lab.store.getItem(ACTIVE)));
  await p.evaluate(()=>SubtleCrypto.prototype.encrypt=original);
  // A reload before the encryption resolves must leave the previous valid head.
  await p.evaluate(()=>{
    SubtleCrypto.prototype.encrypt=()=>new Promise(()=>{});
    document.querySelector("iframe").contentDocument.querySelector("#start").click();
  });
  p.once("dialog",d=>d.accept());await p.reload();
  assert.ok(await login(p,"family",false));
  assert.ok(await p.evaluate(()=>!bridge.store.getItem("kinoko_real_v5_running")));
  const admin=await start(390);assert.ok(await login(admin,"manager"));
  const manage=async n=>{
    if(!await admin.isVisible("#panel")){await admin.click("#settings");await admin.click("#admin summary");}
    await admin.click('[data-release="'+n+'"]');
    await admin.waitForFunction(()=>document.querySelector("#progress").textContent.includes("変更"));
  };
  await manage(2);
  await p.route("**/api/data",r=>r.fulfill({json:{value:"{}",hash:"invalid"}}));
  await p.click("#settings");await p.click("#update");
  await p.waitForFunction(()=>document.querySelector("#progress").textContent.includes("できません"));
  assert.equal(await p.evaluate(()=>bridge.data.revision),1);
  await p.unroute("**/api/data");
  await Promise.all([p.waitForEvent("load"),p.click("#update")]);
  assert.ok(await login(p,"family",false));
  assert.equal(await p.evaluate(()=>bridge.data.revision),2);
  await manage(0);
  await p.click("#settings");await p.click("#update");
  await p.waitForFunction(()=>document.querySelector("#progress").textContent.includes("停止"));
  await p.click("#close");
  await manage(1);await admin.context().close();
  // Make a locked copy stale, then swap user, purpose or ciphertext.
  await p.evaluate(async()=>{
    const {openVault}=await import("/vault.js");
    window.openTest=openVault;
    window.changeState=async fn=>{
      const db=await new Promise(ok=>{let r=indexedDB.open(window.testDB);r.onsuccess=()=>ok(r.result);});
      await new Promise(ok=>{
        const t=db.transaction("state","readwrite"),s=t.objectStore("state"),r=s.get("family");
        r.onsuccess=()=>{const a=r.result;fn(a);s.put(a,"family");};t.oncomplete=ok;
      });db.close();
    };
    await changeState(a=>window.oldHead=structuredClone(a));
  });
  await p.evaluate(async pass=>{
    const a=await openTest("family",pass,false),b=await openTest("family",pass,false);
    await a.save({});
    let failed=false;try{await b.save({});}catch{failed=true;}
    if(!failed)throw Error("stale writer");
  },phrase);
  assert.ok(await p.evaluate(async pass=>{
    const rejected=async()=>{try{await openTest("family",pass,false);return false;}catch{return true;}};
    await changeState(a=>{window.validHead=structuredClone(a);a.body=oldHead.body;});
    if(!await rejected())return false;
    await changeState(a=>a.body=a.wrap);
    if(!await rejected())return false;
    await changeState(a=>Object.assign(a,oldHead));
    if(!await rejected())return false;
    await changeState(a=>Object.assign(a,validHead));
    return validHead.body.i!==oldHead.body.i&&validHead.body.s!==oldHead.body.s;
  },phrase));
  await ctx.setOffline(true);await p.reload();
  assert.ok(await login(p,"family",false));
  await p.frameLocator("#screen").locator("#diary-link").click();
  f=await diary(p);await f.click("#start");await f.waitForFunction(()=>active&&!pending);
  await f.evaluate(()=>Lab.flush());
  const started=await f.evaluate(()=>active.start);
  await p.evaluate(()=>{const t=Date.now();Date.now=()=>t-3600000;});
  await p.waitForSelector("#enter");
  await p.evaluate(()=>{const t=Date.now();Date.now=()=>t+13*3600000;});
  assert.ok(!await login(p,"family",false));
  await p.reload();assert.ok(!await login(p,"family",false));
  await ctx.setOffline(false);assert.ok(await login(p));
  await ctx.setOffline(true);await p.reload();assert.ok(await login(p,"family",false));
  f=await diary(p);assert.ok(await f.evaluate(t=>active.start===t,started));
  lab.sessions.clear();await ctx.setOffline(false);
  await p.waitForSelector("#enter");
  await ctx.setOffline(true);assert.ok(!await login(p,"family",false));
  await ctx.close();
  console.log("exclusive writer, interrupted commit, crypto failure, stale state, time, revocation, corrupt update and rollback passed");
}
(async()=>{
  try{
    const base=temp+"/site";
    exec("python",["build_lab"+variant+".py",base]);
    exec("openssl",["req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=127.0.0.1",
      "-addext","subjectAltName=IP:127.0.0.1","-keyout",temp+"/key","-out",temp+"/cert"],{stdio:"ignore"});
    const tls={key:fs.readFileSync(temp+"/key"),cert:fs.readFileSync(temp+"/cert")};
    const pin=crypto.createHash("sha256").update(crypto.createPublicKey(tls.cert).export({type:"spki",format:"der"})).digest("base64");
    lab=(await import(base+"/serve.mjs")).laboratory(tls,temp+"/ledger");
    await new Promise(ok=>lab.server.listen(0,"127.0.0.1",ok));
    url="https://127.0.0.1:"+lab.server.address().port+"/";
    browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--ignore-certificate-errors-spki-list="+pin]});
    for(const w of [390,320,768,1280])await exercise(w);
    await faults();
    if(variant==="56")await require("./browser-v56.test.cjs")({
      start,login,snap,url,base,tls,temp,get:()=>lab,set:x=>lab=x
    });
    assert.deepEqual(problems,[]);
  }finally{
    await browser?.close();
    if(lab?.server.listening)await new Promise(ok=>lab.server.close(ok));
    fs.rmSync(temp,{recursive:true,force:true});
  }
})().catch(e=>{console.error(e.name,e.message.slice(0,170),e.stack.split("\n").filter(l=>l.includes("test.cjs:")).slice(-3));process.exitCode=1;});
