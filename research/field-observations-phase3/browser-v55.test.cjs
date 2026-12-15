"use strict";
// Ephemeral local HTTPS with a pinned SPKI. No certificate, test code or key is written to the evidence.
const {chromium}=require("playwright"),fs=require("node:fs"),path=require("node:path"),
  assert=require("node:assert/strict"),{execFileSync:exec}=require("node:child_process"),crypto=require("node:crypto");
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
  const device=Array.from(lab.devices.keys()).at(-1);
  assert.equal(await post(p,"manage",{device,revision:2}),403);
  assert.equal(await post(p,"data",{device,user:"guest"}),403);
  assert.equal(await post(p,"data",{device}),200);
  for(const page of ["synthetic1.json","/api/data","serve.mjs"])
    assert.ok(await p.evaluate(async url=>(await fetch(url)).status>=400,page));
  await p.frameLocator("#screen").locator("#tab-map").waitFor();
  await ctx.setOffline(true);
  let f=child(p);
  await snap(p,w,"nav");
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
    const db=await new Promise(resolve=>{const r=indexedDB.open("field-lab55");r.onsuccess=()=>resolve(r.result);});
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
async function recovery(){}
async function faults(){}
(async()=>{
  try{
    const base=temp+"/site";
    exec("python",["build_lab55.py",base]);
    exec("openssl",["req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=127.0.0.1",
      "-addext","subjectAltName=IP:127.0.0.1","-keyout",temp+"/key","-out",temp+"/cert"],{stdio:"ignore"});
    const tls={key:fs.readFileSync(temp+"/key"),cert:fs.readFileSync(temp+"/cert")};
    const pin=crypto.createHash("sha256").update(crypto.createPublicKey(tls.cert).export({type:"spki",format:"der"})).digest("base64");
    lab=(await import(base+"/serve.mjs")).laboratory(tls);
    await new Promise(ok=>lab.server.listen(0,"127.0.0.1",ok));
    url="https://127.0.0.1:"+lab.server.address().port+"/";
    browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--ignore-certificate-errors-spki-list="+pin]});
    for(const w of [390,320,768,1280])await exercise(w);
    await faults();
    assert.deepEqual(problems,[]);
  }finally{
    await browser?.close();lab?.server.close();fs.rmSync(temp,{recursive:true,force:true});
  }
})().catch(e=>{console.error(e.name,e.message.slice(0,170),e.stack.split("\n").filter(l=>l.includes("test.cjs:")).slice(-3));process.exitCode=1;});
