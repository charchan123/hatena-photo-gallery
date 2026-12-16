"use strict";
// All records are created in a fresh offline browser context. No real journal input.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || "playwright");
const [root,shots,baseline]=process.argv.slice(2).map(x=>path.resolve(x));
fs.mkdirSync(shots,{recursive:true});
const url=(base,file)=>pathToFileURL(path.join(base,"personal",file)).href;
const fixed=new Date("2026-12-13T03:00:00Z");

async function geometry(page) {
  const problems=await page.evaluate(()=>{
    const errors=[];
    if(document.documentElement.scrollWidth>innerWidth)errors.push("body overflow");
    const dialog=get("saved-dialog");
    if(dialog.open){
      const r=dialog.getBoundingClientRect();
      if(r.y<0||r.bottom>innerHeight+1||Math.abs(r.y+r.height/2-innerHeight/2)>1||
        dialog.scrollWidth>dialog.clientWidth)errors.push("modal outside viewport");
    }
    for (const selector of [".record-actions",".history-switch",".save-group","#saved-dialog[open]"]){
      for(const el of document.querySelectorAll(selector)){
        const buttons=[...el.querySelectorAll(":scope > button,:scope > a")].filter(b=>b.offsetWidth);
        if(!buttons.length)continue;
        const sizes=buttons.map(b=>b.getBoundingClientRect());
        if(buttons.some(b=>b.offsetHeight<44||b.scrollWidth>b.clientWidth||b.scrollHeight>b.clientHeight) ||
            sizes.some(r=>Math.abs(r.height-sizes[0].height)>1 || Math.abs(r.width-sizes[0].width)>1))
          errors.push([selector,sizes.map(r=>[r.width,r.height])]);
        for(let i=1;i<sizes.length;i++){
          const prev=sizes[i-1],curr=sizes[i];
          const gap=prev.y===curr.y ? curr.x-prev.right : curr.y-prev.bottom;
          if(gap< (7) ||gap>12.5)errors.push([selector,gap]);
        }
      }
    }
    const history=get("entries"),cards=[...history.children];
    if(cards.length>1 && cards[1].offsetTop-cards[0].offsetTop-cards[0].offsetHeight<8)errors.push("history gap");
    const panels=document.querySelectorAll(".grid>.panel");
    const a=panels[0].getBoundingClientRect(),b=panels[1].getBoundingClientRect();
    if(innerWidth<=800 ? b.top<a.bottom : a.top!==b.top||a.right>b.left)errors.push("panels");
    return errors;
  });
  assert.deepEqual(problems,[]);
}

// A mixed append log based on a browser-saved synthetic payload, including older schema rows.
async function populate(page) {
  return page.evaluate(async()=>{
    const log=await read();
    const base=log.find(r=>r.kind==="visit").payload;
    const forecast=log.find(r=>r.kind==="forecast").payload;
    const appendFixture=async(kind,payload)=>{
      const row={kind,payload,previous:log.at(-1).hash,ordinal:log.length+1};
      log.push({...row,hash:await digest(row)});
    };
    for(let i=300;i>0;i--){
      const date=dayText(new Date(Date.parse("2026-12-12T03:00:00Z")-i*86400000));
      const createdAt=date+"T04:00:00.000Z";
      const {details,...legacy}=base;
      const payload={...legacy,date,createdAt,seconds:(i%120+1)*60,area:i%2?"shizuoka":"yamanashi"};
      if(i%2)payload.details={...details,submission:crypto.randomUUID()};
      await appendFixture("visit",payload);
      if(i<=7){
        await appendFixture("visit",{...payload,replaces:log.at(-1).hash,seconds:7200+i*60,
          details:{...details,submission:crypto.randomUUID()}});
        await appendFixture("forecast",{...forecast,date,createdAt});
      }
    }
    localStorage.setItem(KEY,JSON.stringify(log));
    const t0=performance.now();
    draw(await read());
    const count=get("entries").childElementCount;
    get("entries").getBoundingClientRect();
    return {rows:log.length,renderMs:Math.round(performance.now()-t0),count,last:log.at(-1).hash};
  });
}

async function run(browser,width,old=false) {
  const ctx=await browser.newContext({locale:"ja-JP",offline:true,hasTouch:width<=390,viewport:{width,height:width===320?480:860},acceptDownloads:true});
  const page=await ctx.newPage();
  page.setDefaultTimeout(5000);
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("request",r=>{if(!/^(file|blob):/.test(r.url()))errors.push("network request");});
  const l=s=>page.locator(s);
  const capture=async name=>{
    await page.screenshot({path:path.join(shots,(old?"v42":"v43")+"-"+width+"-"+name+".jpg"),quality:90});
  };
  const align=async selector=>l(selector).evaluate(el=>el.scrollIntoView({block:"center"}));
  const click=async s=>{
    if(s.startsWith("#saved-actions"))await l(s).evaluate(el=>el.scrollIntoView({block:"center"}));
    return width<=390 ? l(s).tap() : l(s).click();
  };
  const save=async()=>{await click("#save-visit");await l(old?"#save-receipt":"#saved-dialog[open]").waitFor();};
  const count=async()=>page.evaluate(async()=>(await read()).length);
  await page.clock.setFixedTime(fixed);
  const hash=new URLSearchParams({date:"2026-12-13",scope:"22",candidates:JSON.stringify([
    {species:"hiratake",source:"blog"},{species:"shiitake",source:"blog"},{species:"enokitake",source:"blog"}])});
  await page.goto(url(old?baseline:root,"diary.html")+"#"+hash);
  await page.waitForFunction(()=>diaryReady);
  if(!old)assert.equal(await l("#draft-status").textContent(),"未入力");
  await click("#forecast");
  await page.waitForFunction(()=>savedForecast!==null);
  await click("#clock-edit summary");
  await l('[name="minutes"]').fill("85");
  const first=l(".entry-fields").first();
  await first.locator('[data-state="found"]').click();
  await first.getByRole("textbox").fill("幼菌が多かった");
  await l(".entry-fields").nth(1).locator('[data-state="searched"]').click();
  await l(".entry-fields").nth(1).getByRole("textbox").fill("昨年の場所で探した");
  await click("#add-found");
  await l(".extra input[type=text]").first().fill("不明のキノコ");
  await l(".extra input[type=text]").last().fill("写真を後で確認");
  if(!old){
    await page.evaluate(()=>{
      const set=Storage.prototype.setItem;
      window.restoreSet=()=>Storage.prototype.setItem=set;
      Storage.prototype.setItem=function(key,value){
        if(key===DRAFT)throw new DOMException("Storage","QuotaExceededError");
        return set.call(this,key,value);
      };
    });
    await first.getByRole("textbox").fill("容量不足のテスト");
    assert.match(await l("#draft-status").textContent(),/下書きを保存できませんでした。.*容量/);
    await page.evaluate(()=>window.restoreSet());
    await first.getByRole("textbox").fill("幼菌が多かった");
    await page.reload();await page.waitForFunction(()=>diaryReady);
    assert.equal(await first.getByRole("textbox").inputValue(),"幼菌が多かった");
    assert.match(await l("#draft-status").textContent(),/下書き保存済み/);
    await page.evaluate(()=>window.scrollTo(0,0));await capture("draft");
    await geometry(page);
  }
  await save();
  if(old){
    await capture("after-save");
    await align("#save-receipt");await capture("receipt");
    await ctx.close();return;
  }
  await geometry(page);
  const dims=await l("#saved-actions>*").first().boundingBox();
  console.log(width,"modal button",dims.width,dims.height);
  if(width===320){
    assert.ok(await l("#close-saved").evaluate(el=>el.getBoundingClientRect().bottom<=innerHeight));
  }
  await capture("saved");
  if(width===320){
    await page.setViewportSize({width,height:360});
    await l("#saved-dialog").evaluate(el=>el.scrollTop=el.scrollHeight);
    assert.ok(await l("#saved-dialog").evaluate(el=>el.scrollTop>0));
  }
  for(const sel of ["#saved-data","#receipt-data","#entries"]){
    assert.match(await l(sel).textContent(),/発見 1種未発見 1種未同定 1件メモ 3件/);
  }
  if(width===768)await page.keyboard.press("Escape");else await click("#close-saved");
  await l("#saved-dialog").waitFor({state:"hidden"});
  if(width===320)await page.setViewportSize({width,height:480});
  await align("#save-receipt");await capture("receipt");
  await click("#receipt-actions button:first-child");
  await click("#add-found");
  const extra=l(".extra").last();
  await extra.getByRole("textbox").first().fill(" ヒラタケ ");
  await extra.getByRole("checkbox").check();
  await click("#add-found");
  await extra.getByRole("textbox").first().fill("候補外で確認した名前".repeat(6));
  await extra.getByRole("checkbox").check();
  await geometry(page);
  await save();
  assert.match(await l("#saved-data").textContent(),/発見 2種未発見 1種未同定 1件/);
  await click("#saved-actions button:nth-child(2)");
  assert.match(await l("#blog-copy-text").inputValue(),/発見種数　2種（別途、未同定1件）/);
  assert.doesNotMatch(await l("#blog-copy-text").inputValue(),/幼菌|不明のキノコ|候補外で確認した名前/);
  await click("#copy-memos");assert.match(await l("#blog-copy-text").inputValue(),/幼菌/);
  await click("#close-blog");
  assert.equal(await l("#entries article").count(),1);
  await click("#add-found");await extra.getByRole("textbox").first().fill("退避を確認");
  await click("#entries button:first-child");
  await page.evaluate(()=>window.scrollTo(0,0));await capture("edit-top");
  await first.getByRole("textbox").fill("修正のテスト");
  await align("#cancel-bottom");await capture("edit-bottom");
  page.once("dialog",d=>d.dismiss());await click("#cancel-bottom");
  assert.equal(await first.getByRole("textbox").inputValue(),"修正のテスト");
  page.once("dialog",d=>d.accept());await click("#cancel-bottom");
  assert.equal(await extra.getByRole("textbox").first().inputValue(),"退避を確認");
  await click("#entries button:first-child");await save();
  await click("#saved-actions button:first-child");
  await l("#cancel-edit").waitFor();
  await save();await click("#saved-actions button:nth-child(3)");
  assert.equal(await extra.getByRole("textbox").first().inputValue(),"退避を確認");
  await click("#entries button:first-child");await save();
  await click("#saved-actions a");await l("#diary-link").waitFor();
  await page.goto(url(root,"diary.html"));await page.waitForFunction(()=>diaryReady);
  const stats=await populate(page);
  console.log(width,stats.rows,"rows checked + first cards laid out in",stats.renderMs,"ms");
  assert.equal(stats.count,5);
  assert.equal(stats.rows,320);
  for(const [tab,total] of [["visit",301],["forecast",8],["revision",11]]){
    await click('[data-list="'+tab+'"]');
    await l(".history-switch").evaluate(el=>el.scrollIntoView({block:"start"}));
    await geometry(page);
    assert.equal(await l("#entries article").count(),5);
    assert.match(await l("#history-count").textContent(),new RegExp("全"+total+"件中 5件"));
    if(tab==="visit") {
      assert.match(await l("#entries h3").first().textContent(),/2026年12月13日/);
      if(width>800)assert.ok(await page.evaluate(()=>document.querySelector(".history").offsetHeight<=document.querySelector(".panel").offsetHeight+1));
    }
    await capture(tab);
    await click("#show-more");
    assert.equal(await l("#entries article").count(),Math.min(total,10));
    if(tab==="revision")assert.equal(await l("#entries button").count(),0);
  }
  assert.equal(await count(),stats.rows);
  await click("#backups summary");
  const dl=page.waitForEvent("download");await click("#export");
  const contents=fs.readFileSync(await (await dl).path());
  assert.equal(JSON.parse(contents).appendLog.at(-1).hash,stats.last);
  await page.evaluate(()=>localStorage.removeItem(KEY));
  await l("#import").setInputFiles({name:"history.json",mimeType:"application/json",buffer:contents});
  await page.waitForFunction(()=>get("status").textContent.includes("復元しました"));
  assert.equal(await count(),stats.rows);
  assert.equal(await page.evaluate(async()=>(await read()).at(-1).hash),stats.last);
  assert.deepEqual(errors,[]);
  await ctx.close();
}
// Reuse the actual previous browser exporter, including its digest and field order.
async function migrate(browser){
  let ctx=await browser.newContext({offline:true,acceptDownloads:true});
  let page=await ctx.newPage();
  page.setDefaultTimeout(5000);
  await page.clock.setFixedTime(fixed);
  const l=s=>page.locator(s);
  const open=async base=>{
    await page.goto(url(base,"diary.html"));
    await page.waitForFunction(()=>diaryReady);
  };
  await open(baseline);
  await l("#clock-edit summary").click();
  await l('[name="minutes"]').fill("32");
  await l("#save-visit").click();
  await l("#save-receipt").waitFor();
  await l("#add-found").click();
  await l(".extra input[type=text]").first().fill("旧版の仮名");
  const download=async id=>{
    const wait=page.waitForEvent("download");
    await l("#"+id).click();
    return fs.readFileSync(await (await wait).path());
  };
  const history=await download("export"),draft=await download("export-draft");
  await ctx.close();
  ctx=await browser.newContext({offline:true,acceptDownloads:true});
  page=await ctx.newPage();
  page.setDefaultTimeout(5000);
  await page.clock.setFixedTime(fixed);
  await open(root);
  await l("#backups summary").click();
  const upload=async(id,buffer)=>l("#"+id).setInputFiles({name:id+".json",mimeType:"application/json",buffer});
  await upload("import",history);
  await page.waitForFunction(()=>get("status").textContent.includes("復元しました"));
  await upload("import-draft",draft);
  await page.waitForFunction(()=>get("draft-status").textContent.includes("バックアップから復元"));
  assert.equal(await l(".extra input[type=text]").first().inputValue(),"旧版の仮名");
  assert.deepEqual(await page.evaluate(()=>read()),JSON.parse(history).appendLog);
  const changed=JSON.parse(draft);
  changed.draft.reviewRows[0].name="改変後";
  await upload("import-draft",Buffer.from(JSON.stringify(changed)));
  await page.waitForFunction(()=>get("status").textContent.includes("復元できません"));
  assert.equal(await l(".extra input[type=text]").first().inputValue(),"旧版の仮名");
  await ctx.close();
  console.log("Previous release export, verified history and draft import, altered draft rejection passed");
}

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--no-sandbox"]});
  try{
    if(baseline)await migrate(browser);
    if(baseline)for(const width of [1280,390])await run(browser,width,true);
    for(const width of [1280,390,320,768])await run(browser,width);
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
