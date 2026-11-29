const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE_PATH || 'playwright');

const base = 'http://127.0.0.1:8765/';
const label = 'オオジョウゴタケ？';

(async () => {
  const evidence = process.argv[2];
  const browser = await chromium.launch(process.env.CANDIDATE_CHROMIUM
    ? { executablePath: process.env.CANDIDATE_CHROMIUM } : {});
  try {
    for (const [name, viewport, mobile] of [
      ['desktop', { width: 1440, height: 920 }, false],
      ['mobile', { width: 390, height: 844 }, true],
    ]) {
      const context = await browser.newContext({ viewport, isMobile: mobile, hasTouch: mobile });
      await context.route('**/*', route => {
        const url = new URL(route.request().url());
        const local = url.origin === new URL(base).origin;
        const image = url.hostname === 'cdn-ak.f.st-hatena.com' && route.request().resourceType() === 'image';
        if (url.hostname === 'cdn.jsdelivr.net' && url.pathname.startsWith('/npm/lightgallery@2.8.3/')) {
          const file = path.basename(url.pathname);
          const folder = url.pathname.includes('/fonts/') ? 'lightgallery/fonts' : 'lightgallery';
          const asset = path.join(evidence, '..', 'site', folder, file);
          if (fs.existsSync(asset)) return route.fulfill({ path: asset });
        }
        const imagesLoaded = url.href === 'https://unpkg.com/imagesloaded@5/imagesloaded.pkgd.min.js';
        return local || image || imagesLoaded ? route.continue() : route.abort();
      });
      const page = await context.newPage();
      await page.goto(base + 'research.html', { waitUntil: 'domcontentloaded' });
      const card = page.locator('.research-case').filter({
        has: page.locator('h2').filter({ hasText: /^オオジョウゴタケ？$/ }),
      });
      await card.waitFor({ state: 'attached' });
      assert.equal(await card.count(), 1, name + ' candidate case');
      await card.scrollIntoViewIfNeeded();
      await card.getByRole('heading', { name: label, exact: true }).waitFor();
      assert.match(await card.innerText(), /候補名あり/);
      assert.match(await card.innerText(), /2026年10月3日/);
      assert.match(await card.innerText(), /3枚/);
      assert.equal(await card.locator('[data-research-thread]').count(), 0);
      assert.match(await card.innerText(), /コメントの紐付けは管理人の確認待ち/);
      assert.equal(await card.locator('.research-article a').getAttribute('href'),
        'https://exsudoporus-ruber.hatenablog.jp/entry/2026/10/15/064155');
      const links = card.locator('.research-photo');
      assert.equal(await links.count(), 3);
      for (const image of await links.locator('img').all()) {
        await image.evaluate(el => { el.loading = 'eager'; });
        await image.evaluate(el => el.decode());
      }
      await card.screenshot({ path: path.join(evidence, name + '-case.png') });

      if (mobile) await links.first().tap();
      else await links.first().click();
      const dialog = page.getByRole('dialog', { name: '写真拡大' });
      await dialog.waitFor();
      const enlarged = dialog.locator('img');
      await enlarged.evaluate(el => el.decode());
      assert.equal(await enlarged.getAttribute('src'), await links.first().getAttribute('href'));
      const fit = await enlarged.evaluate(img => {
        const box = img.getBoundingClientRect();
        return getComputedStyle(img).objectFit === 'contain'
          && box.left >= 0 && box.right <= innerWidth
          && box.top >= 0 && box.bottom <= innerHeight;
      });
      assert.ok(fit, name + ' contains the full image within the viewport');
      await page.screenshot({ path: path.join(evidence, name + '-expanded.png') });
      if (mobile) await dialog.getByRole('button', { name: '次の写真' }).tap();
      else await page.keyboard.press('ArrowRight');
      await dialog.locator('img').evaluate(el => el.decode());
      assert.equal(await dialog.locator('img').getAttribute('src'), await links.nth(1).getAttribute('href'));
      await dialog.getByRole('button', { name: '写真を閉じる' }).click();
      await dialog.waitFor({ state: 'hidden' });

      await page.goto(base + encodeURIComponent(label) + '.html', { waitUntil: 'domcontentloaded' });
      const candidateHeading = page.locator('main h2, section h2').filter({ hasText: /^候補名あり$/ });
      await candidateHeading.waitFor({ state: 'attached' });
      assert.equal(await candidateHeading.count(), 1);
      assert.equal(await page.locator('.knowledge-panel,[data-food-safety]').count(), 0);
      assert.equal(await page.evaluate(() => typeof window.imagesLoaded), 'function');
      assert.equal(await page.evaluate(() => typeof window.lightGallery), 'function');
      const photo = page.locator('a.gallery-item').first();
      await page.waitForFunction(() => document.querySelector('a.gallery-item[data-lg-id]'));
      if (mobile) await photo.tap();
      else await photo.click();
      const lightGallery = page.locator('.lg-current .lg-image');
      await lightGallery.waitFor({ state: 'visible' });
      await lightGallery.evaluate(image => image.decode());
      assert.equal(await lightGallery.getAttribute('src'), await photo.getAttribute('href'));
      await context.close();
    }
    console.log('PASS: desktop and touch viewport, real photos, article link, and isolated enlargement.');
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
