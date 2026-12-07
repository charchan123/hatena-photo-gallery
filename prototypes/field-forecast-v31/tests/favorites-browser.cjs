const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const f = require("../favorites");
const root = process.env.NAV_PREVIEW_ROOT || path.resolve(__dirname,"..");
const index = pathToFileURL(path.join(root,"index.html")).href;
const now = new Date("2026-12-05T15:30:00Z");
const shot = (page,file) => page.screenshot({path:path.join(root,"screenshots",file+".jpg"),type:"jpeg",quality:68,fullPage:true});

async function local(browser,width){
  const mobile=width<600;
  const context=await browser.newContext({viewport:{width,height:mobile?850:930},isMobile:mobile,hasTouch:mobile,offline:true});
  const page=await context.newPage();
  const errors=[];
  page.on("pageerror",error=>errors.push(error.message));
  await page.clock.setFixedTime(now);
  await page.goto(index);
  const q=(s)=>page.locator(s), nav=(id)=>q("#tab-"+id).click(), star=(where)=>q(where+' [data-favorite="shiitake"]');
  const on=async where=>star(where).getAttribute("aria-pressed");
  assert.equal(await on("#cards"),"false");
  if(width===1280) await shot(page,"09-pc-before-star");
  await q("#favorite-settings summary").click();
  await q("#mock-photos").check();
  assert.equal(await on("#cards"),"true");
  if(width===1280) await shot(page,"10-pc-after-photo-star");
  await star("#cards").click();
  assert.equal(await on("#cards"),"false");
  await q("#favorite-reset-species").selectOption("shiitake");
  await q("#favorite-reset").click();
  assert.equal(await on("#cards"),"true");
  await nav("map"); assert.equal(await on("#map-cards"),"true");
  await nav("trend"); assert.equal(await on("#weekly-cards"),"true");
  await q("#search").fill("シイタケ");
  assert.equal(await q("#calendar .species-star").count(),0);
  const before = await q("#week").inputValue(), target = await q("#species").inputValue();
  for (let month=1;month<=12;month++){
    const item=q('[data-month-header="'+month+'"]');
    if(mobile) await item.tap(); else await item.click();
    assert.equal(await item.getAttribute("aria-pressed"),"true");
    assert.match(await q("#month-heading").innerText(),new RegExp("^"+month+"月"));
    assert.equal(await q("#week").inputValue(),before);
    assert.equal(await q("#species").inputValue(),target);
    if(mobile) await item.tap(); else await item.click();
    assert.equal(await item.getAttribute("aria-pressed"),"false");
    assert.equal(await q("#month-list").isVisible(),false);
    assert.equal(await item.evaluate(e=>e===document.activeElement),true);
  }
  await q('[data-month-header="12"]').click();
  assert.equal(await on("#month-cards"),"true");
  await q("#calendar .calendar-species").click();
  assert.equal(await q("#month-list").isVisible(),false);
  assert.equal(await q('[data-month-header="12"]').getAttribute("aria-pressed"),"false");
  assert.equal(await on("#calendar-preview"),"true");
  await q("#species").selectOption(target);
  await q('[data-month-header="12"]').click();
  assert.equal(await q("#calendar-preview").isVisible(),false);
  await q('#calendar [data-cal-month="12"]').focus();
  await page.keyboard.press("Enter");
  assert.equal(await on("#calendar-preview"),"true");
  assert.equal(await q("#month-list").isVisible(),false);
  await q('[data-month-header="12"]').click();
  await q("#calendar-year").selectOption("2024");
  assert.match(await q("#month-scope").innerText(),/2024年/);
  await q("#calendar-region").selectOption("22");
  assert.match(await q("#month-scope").innerText(),/静岡県/);
  await q("#search").fill("");
  await q("#favorite-only").check();
  assert.equal(await q("#calendar tbody tr").count(),1);
  assert.match(await q("#weekly-count").innerText(),/1種の候補|参考1種/);
  assert.equal(await q("#month-cards .card").count(),1);
  if(width===390) await shot(page,"11-phone-month-favorites");
  if(width===1280) await shot(page,"12-pc-month-favorites");
  await star("#month-cards").click();
  assert.match(await q("#month-cards").innerText(),/お気に入りのキノコがまだありません/);
  await nav("map");
  assert.equal(await q("#map .map-area.low,#map .map-area.high").count(),0);
  assert.ok(await q("#map .map-area.zero").count()>0);
  await nav("trend");
  assert.match(await q("#trend-selection").innerText(),/0種/);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  assert.deepEqual(errors,[]);
  if (process.env.NAV_PREVIEW_ROOT && width===1280) {
    await q("#favorite-only").uncheck();
    await nav("cards");
    const card=q("#cards .card").first(), image=card.locator("img");
    await image.scrollIntoViewIfNeeded();
    await page.waitForFunction(()=>document.querySelector("#cards .card img")?.naturalWidth>0);
    await card.hover();
    await page.waitForFunction(()=>getComputedStyle(document.querySelector("#cards .card:hover img")).transform.startsWith("matrix(1.04"));
    assert.match(await card.evaluate(e=>getComputedStyle(e).transform),/,\s*-2\)$/);
    assert.equal(await image.evaluate(e=>getComputedStyle(e).transitionDuration),"0.35s");
    await page.emulateMedia({reducedMotion:"reduce"});
    assert.equal(await image.evaluate(e=>getComputedStyle(e).transform),"none");
  }
  await context.close();
}
async function sameOrigin(browser){
  const context=await browser.newContext();
  const base=f.PORTAL.replace("portal-data.json",""), app=base+"prototype/index.html";
  const url="https://fixture.invalid/shiitake.jpg";
  const requests=[];
  const portal={version:1,production:{cutover_active:true},subjects:[
    {gallery_name:"シイタケ",mushroom_master_id:"shiitake",taxonomy:{subject_type:"mushroom",canonical_name:"シイタケ"}}
  ],observations:[{observation_id:"fixture-a",src:url,gallery_name:"シイタケ",mushroom_master_id:"shiitake",
    classification:{status:"confirmed_named_mushroom",subject_type:"mushroom",subject_state_status:"accepted_subject",
      taxonomy_match_type:"canonical_exact",taxonomy_canonical_name:"シイタケ"}}]};
  await context.route("**/*",async route=>{
    const uri=route.request().url(); requests.push(uri);
    if(uri===f.PORTAL) return route.fulfill({json:portal});
    if(uri===base+"writer.html") return route.fulfill({contentType:"text/html",body:"<title>storage fixture</title>"});
    if(!uri.startsWith(base+"prototype/"))return route.abort();
    const relative=uri.slice((base+"prototype/").length);
    const file=path.resolve(root,relative);
    if(!file.startsWith(root+path.sep)||!fs.existsSync(file))return route.abort();
    return route.fulfill({path:file});
  });
  const a=await context.newPage(), b=await context.newPage();
  await a.clock.setFixedTime(now);
  await b.goto(base+"writer.html"); await a.goto(app);
  const star=a.locator('#cards [data-favorite="shiitake"]');
  const pressed=value=>a.waitForFunction(v=>document.querySelector('#cards [data-favorite="shiitake"]').getAttribute("aria-pressed")===v,value);
  await b.evaluate(({key,url})=>localStorage.setItem(key,JSON.stringify({[url+"?width=600"]:true})),{key:f.PHOTO_KEY,url});
  await pressed("true");
  await star.click(); await pressed("false");
  assert.equal(await b.evaluate(key=>JSON.parse(localStorage.getItem(key))["https://fixture.invalid/shiitake.jpg?width=600"],f.PHOTO_KEY),true);
  await a.reload(); await pressed("false");
  await b.evaluate(key=>localStorage.removeItem(key),f.KEY); await pressed("true");
  await b.evaluate(key=>localStorage.setItem(key,"{}"),f.PHOTO_KEY); await pressed("false");
  assert.ok(requests.includes(f.PORTAL));
  assert.ok(requests.every(uri=>uri.startsWith(base)));
  await context.close();
}
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:["--no-sandbox"]});
 try{
   for(const width of [320,390,768,1280])await local(browser,width);
   await sameOrigin(browser);
   console.log(JSON.stringify({widths:[320,390,768,1280],offline:true,fixtureSameOrigin:true,photoStorageReadOnly:true},null,2));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
