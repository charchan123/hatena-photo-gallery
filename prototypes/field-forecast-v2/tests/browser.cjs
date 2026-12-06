const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const root = path.resolve(__dirname,"..");
const index = pathToFileURL(path.join(root,"index.html")).href;
const fixed = new Date("2026-12-05T15:30:00Z");

async function pointInside(shape) {
  return shape.evaluate(el => {
    const b = el.getBBox();
    for (const f of [.5,.4,.6,.3,.7]) {
      for (const g of [.5,.4,.6,.3,.7]) {
        const p = new DOMPoint(b.x+b.width*f,b.y+b.height*g);
        if (el.isPointInFill(p)) {
          const v = p.matrixTransform(el.getScreenCTM());
          return {x:v.x,y:v.y};
        }
      }
    }
    throw new Error("No hit target");
  });
}

(async()=>{
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH, args:["--no-sandbox"]});
  const widths = [];
  try {
    for (const width of [320,390,768,1280]) {
      const mobile = width < 600;
      const page = await browser.newPage({viewport:{width,height:mobile ? 850 : 930},isMobile:mobile,
        hasTouch:mobile,deviceScaleFactor:1, timezoneId:"America/Los_Angeles"});
      const errors=[], requests=[];
      page.on("pageerror",err=>errors.push(err.message));
      page.on("request",r=>{ if (/^https?:/.test(r.url())) requests.push(r.url()); });
      await page.clock.setFixedTime(fixed);
      await page.goto(index);
      const get = id => page.locator("#"+id), text = id => get(id).innerText();
      const nav = label => page.locator(".views").getByRole("button",{name:label}).click();
      const shrinks = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
      const shot = id => page.screenshot({path:path.join(root,"screenshots",id+".jpg"),type:"jpeg",quality:76,fullPage:true});
      assert.match(await text("period"),/2026年12月6日/);
      assert.match(await text("mode"),/現在/);
      assert.equal(await page.locator(".map-area").count(),62);
      assert.equal(await page.locator(".map-area.lack").count()>40,true);
      assert.equal(await shrinks(),true);
      if (width===1280) await shot("01-pc-today");
      if (width===390) await shot("02-phone-cards");

      await nav("地域地図");
      const city = page.locator('[data-area="19202"]');
      await city.scrollIntoViewIfNeeded();
      const pt = await pointInside(city);
      if (mobile) await page.touchscreen.tap(pt.x,pt.y); else await page.mouse.click(pt.x,pt.y);
      assert.equal(await get("region").inputValue(),"19202");
      assert.match(await text("map-selection"),/富士吉田市/);
      assert.equal(await city.getAttribute("aria-pressed"),"true");
      if (width===390) await shot("03-phone-map");
      const fills = () => page.locator(".map-area").evaluateAll(xs=>xs.map(x=>x.getAttribute("class")).join("|"));
      const originalFills = await fills();
      await get("week").press("ArrowLeft");
      assert.notEqual(await fills(),originalFills);
      assert.match(await text("mode"),/過去実績/);
      await get("region").selectOption("22213");
      assert.equal(await page.locator('[data-area="22213"]').getAttribute("aria-pressed"),"true");

      await nav("発生傾向");
      assert.equal(await get("trend").locator("button").count(),9);
      await get("trend").locator('[data-week="4"]').click();
      assert.equal(await get("week").inputValue(),"4");
      assert.match(await text("mode"),/将来/);
      assert.match(await text("period"),/2027年1月3日/);
      assert.equal(await get("trend").locator(".series.past").count()>0,true);
      assert.equal(await get("trend").locator(".series.candidate").count()>0,true);
      if (width===1280) await shot("04-pc-trend");
      await get("region").selectOption("all");
      await get("search").fill("シイタケ");
      assert.equal(await get("calendar").locator("tbody tr").count(),1);
      await get("calendar").getByRole("button",{name:"シイタケ"}).click();
      assert.equal(await get("species").inputValue(),"1");
      assert.match(await text("basis"),/シイタケ/);
      await get("search").fill("");
      if (width===390) await shot("05-phone-calendar");
      assert.equal(await shrinks(),true);
      await get("archive-picker").locator("summary").click();
      await get("archive-date").fill("2025-07-03");
      await get("archive").getByRole("button",{name:"実績を見る"}).click();
      assert.match(await text("period"),/2025年7月3日/);
      assert.equal(await get("calendar-year").inputValue(),"2025");
      await get("reset").click();
      await nav("キノコ一覧");
      assert.equal(await get("week").inputValue(),"0");
      await get("region").selectOption("19346");
      assert.match(await text("cards"),/資料が不足/);
      assert.equal(await shrinks(),true);
      assert.deepEqual(errors,[]);
      assert.deepEqual(requests,[]);
      widths.push(width);
      await page.close();
    }
    console.log(JSON.stringify({engine:browser.version(),widths,touch:[320,390],checks:"pass"},null,2));
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
