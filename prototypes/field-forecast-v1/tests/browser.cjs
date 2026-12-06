const assert = require("node:assert/strict");
const { mkdirSync } = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const root = path.resolve(__dirname, "..");
const index = pathToFileURL(path.join(root, "index.html")).href;
const out = path.join(root, "screenshots");
const instant = new Date("2026-12-05T15:30:00Z");

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || undefined, args: ["--no-sandbox"],
  });
  mkdirSync(out, { recursive: true });
  const checks = [];
  try {
    for (const width of [320, 390, 768, 1280]) {
      const mobile = width < 600;
      const page = await browser.newPage({
        viewport: { width, height: mobile ? 850 : 920 },
        deviceScaleFactor: 1, isMobile: mobile, hasTouch: mobile,
        timezoneId: "America/Los_Angeles",
      });
      const external = [];
      const errors = [];
      page.on("pageerror", error => errors.push(error.message));
      page.on("request", request => { if (/^https?:/.test(request.url())) external.push(request.url()); });
      await page.clock.setFixedTime(instant);
      await page.goto(index);
      const text = selector => page.locator(selector).innerText();
      const overflow = () => page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
      const shot = async name => page.screenshot({
        path: path.join(out, name + ".jpg"), type: "jpeg", quality: 77, fullPage: true,
      });
      const keys = async key => page.locator("#week").press(key);
      assert.match(await text("#mode"), /現在/);
      assert.match(await text("#period"), /2026年12月6日/);
      assert.equal(await page.locator("#week").inputValue(), "0");
      const initial = await text("#cards");
      assert.ok(await page.locator(".card").count() >= 3);
      assert.equal(await overflow(), false);
      if (width === 1280) await shot("01-pc-today");
      if (width === 390) await shot("02-mobile-today");

      await keys("ArrowLeft");
      assert.match(await text("#mode"), /過去実績/);
      assert.match(await text("#period"), /2026年11月29日/);
      assert.notEqual(await text("#cards"), initial);
      if (width === 1280) await shot("03-pc-history");

      await keys("End");
      assert.match(await text("#mode"), /将来/);
      assert.match(await text("#period"), /2027年1月3日/);
      assert.notEqual(await text("#cards"), initial);
      if (width === 1280) await shot("04-pc-future");

      await page.locator("#reset").click();
      assert.equal(await text("#cards"), initial);
      await page.locator("#region").selectOption("1");
      assert.notEqual(await text("#cards"), initial);
      assert.match(await text("#cards"), /ツチグリ/);
      assert.doesNotMatch(await text("#cards"), /ヒラタケ/);
      if (width === 390) await shot("05-mobile-region");

      await page.getByRole("button", { name: "月別グラフ" }).click();
      assert.equal(await page.locator("#cards").isVisible(), false);
      assert.equal(await page.locator("#bars progress").count(), 12);
      assert.match(await text("#chart-caption"), /2025年/);
      const allMonths = await text("#bars");
      await page.locator("#region").selectOption("0");
      assert.notEqual(await text("#bars"), allMonths);
      assert.equal(await overflow(), false);
      if (width === 390) await shot("06-mobile-chart");

      await page.locator("#archive-picker summary").click();
      await page.locator("#archive-date").fill("2025-12-01");
      await page.getByRole("button", { name: "実績を見る" }).click();
      assert.match(await text("#period"), /2025年12月1日/);
      assert.match(await text("#mode"), /過去/);

      await page.locator("#archive-date").fill("2025-09-01");
      await page.getByRole("button", { name: "実績を見る" }).click();
      assert.match(await text("#cards"), /ホコリタケ/);
      await page.locator("#archive-date").fill("2025-02-28");
      await page.getByRole("button", { name: "実績を見る" }).click();
      await page.locator("#region").selectOption("1");
      assert.match(await text("#cards"), /観察記録なし/);
      await page.locator("#reset").click();
      assert.match(await text("#mode"), /現在/);
      assert.equal(await page.locator("#region").inputValue(), "1");
      assert.equal(await overflow(), false);
      assert.deepEqual(external, []);
      assert.deepEqual(errors, []);
      const hrefs = await page.locator(".card a").evaluateAll(links => links.map(a => a.href));
      assert.ok(hrefs.length);
      for (const href of hrefs) assert.match(href, /^https:\/\/charchan123\.github\.io\/hatena-photo-gallery\/[^/?#]+\.html$/);
      checks.push({ width, mobileEmulation: mobile, result: "pass" });
      await page.close();
    }
    console.log(JSON.stringify({ engine: browser.version(), checks }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
