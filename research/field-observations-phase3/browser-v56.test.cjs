// Run via node browser-v55.test.cjs <evidence-directory> 56 to include all legacy checks.
const fs=require("node:fs"),assert=require("node:assert/strict");
module.exports=async function persistent({start,login,snap,url,base,tls,temp,get,set}){
  const ledger=temp+"/ledger",port=Number(new URL(url).port);
  const restart=async tag=>{
    const old=get().server;
    await new Promise(ok=>{old.close(ok);old.closeAllConnections();});
    const lab=(await import(base+"/serve.mjs?build="+tag)).laboratory(tls,ledger);
    await new Promise(ok=>lab.server.listen(port,"127.0.0.1",ok));
    set(lab);
  };
  await restart(1);
  const lost=await start(390),home=await start(1280);
  for(const file of ["private/family-1.json","private/guest-1.json","pins.mjs","gate.mjs","registry.sqlite","public/index.html"]){
    assert.equal(await home.evaluate(async path=>(await fetch(path)).status,file),403);
  }
  const rejected=await new Promise((ok,no)=>{
    const req=require("node:https").request(url+"api/challenge",{method:"POST",ca:tls.cert,
      headers:{Origin:"https://invalid.example","Content-Type":"application/json"}},r=>{r.resume();ok(r);});
    req.on("error",no);req.end("{}");
  });
  assert.equal(rejected.statusCode,403);
  assert.ok(!rejected.headers["access-control-allow-origin"]);
  assert.ok(await login(lost,"guest"));
  const target=[...get().sessions.values()][0];
  const cookie=(await lost.context().cookies())[0];
  assert.ok(cookie.httpOnly&&cookie.secure&&cookie.sameSite==="Strict"&&cookie.path==="/");
  assert.ok(await login(home,"guest"));
  assert.equal(await home.isVisible("#admin"),false);
  const show=async p=>{
    await p.click("#settings");await p.locator("#panel summary").nth(1).click();await p.click("#list");
    await p.waitForSelector("#devices button");await p.locator("#devices").scrollIntoViewIfNeeded();
  };
  await show(lost);await snap(lost,390,"registrations");await lost.click("#close");
  await lost.context().setOffline(true);await lost.reload();assert.ok(await login(lost,"guest",false));
  await show(home);await snap(home,1280,"registrations");
  home.once("dialog",d=>d.accept());
  await home.locator("#devices button").filter({hasText:"№"+target.generation+"　"}).click();
  await home.waitForFunction(()=>document.querySelector("#progress").textContent.includes("解除しました"));
  assert.ok(get().registry.get(target.device).revoked);
  assert.equal(await lost.evaluate(()=>bridge.user),"guest");
  await restart(2);
  assert.ok(get().registry.get(target.device).revoked);
  // No room for an encrypted state update. The extra local guard must still deny offline use.
  await lost.evaluate(()=>{IDBObjectStore.prototype.put=()=>{throw new DOMException("full","QuotaExceededError");};});
  await lost.context().setOffline(false);
  await lost.waitForSelector("#enter");
  await lost.context().setOffline(true);assert.ok(!await login(lost,"guest",false));
  await lost.context().setOffline(false);assert.ok(!await login(lost,"guest"));
  await lost.context().setOffline(true);assert.ok(!await login(lost,"guest",false));
  await lost.context().close();
  await home.reload();assert.ok(!await login(home,"guest",false));
  assert.ok(await login(home,"guest")); // Other device survives with its original key.
  assert.equal(await home.evaluate(()=>bridge.data.account),"guest");
  await home.context().close();
  console.log("two devices, persistent revocation and reauthentication across replacement passed");

  const file=base+"/private/family-1.json",raw=fs.readFileSync(file);
  const p=await start(390);
  fs.copyFileSync(base+"/private/guest-1.json",file);
  assert.ok(!await login(p));
  fs.writeFileSync(file,raw);
  assert.ok(await login(p));
  assert.equal(await p.evaluate(()=>bridge.data.revision),1);
  const cache=await p.evaluate(async()=>{
    const name=(await caches.keys())[0];
    const c=await caches.open(name);
    await c.put("/panel.css",new Response("broken"));
    return name;
  });
  await p.context().setOffline(true);
  assert.equal(await p.evaluate(()=>fetch("/panel.css").then(()=>"accepted",()=>"blocked")),"blocked");
  await p.context().setOffline(false);
  assert.ok(await p.evaluate(async()=>(await (await fetch("/panel.css")).text()).includes("box-sizing")));
  await p.context().close();

  // A different app build with a deliberately missing resource must never activate.
  const q=await start(768);
  const sw=base+"/personal/sw.js",source=fs.readFileSync(sw,"utf8");
  fs.writeFileSync(sw,source.replace(cache,cache+"-fault").replace("Object.keys(files)",'["/missing.css"]'));
  await restart(3);
  assert.ok(await q.evaluate(async()=>{
    const r=await navigator.serviceWorker.ready;
    const failed=new Promise(resolve=>{
      r.addEventListener("updatefound",()=>{
        const w=r.installing;
        w.onstatechange=()=>{if(w.state==="redundant")resolve(true);};
      },{once:true});
      setTimeout(()=>resolve(false),8000);
    });
    await r.update();
    return (await failed)&&!!r.active;
  }));
  fs.writeFileSync(sw,source);
  await q.context().setOffline(true);await q.reload();await q.waitForSelector("#enter");
  assert.deepEqual(await q.evaluate(()=>caches.keys()),[cache]);
  await q.context().close();
  console.log("cross-account object substitution, shell repair and failed SW upgrade passed");
};
