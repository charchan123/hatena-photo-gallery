'use strict';

// Exercise candidate guide HTML with the real vendor bundle and unchanged host
// handlers. All requests are fulfilled locally, including the production origins.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE_PATH || 'playwright');

const root = path.resolve(process.argv[2]);
const manifest = JSON.parse(fs.readFileSync(path.join(root, 'manifest.json')));
const PH = 'https://exsudoporus-ruber.hatenablog.jp';
const CH = 'https://charchan123.github.io';
const LOCAL = 'http://127.0.0.1:8768';
const galleryPath = '/hatena-photo-gallery/';
const probe = process.argv.includes('--probe');
const mime = {
  '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css',
  '.png': 'image/png', '.webp': 'image/webp', '.woff': 'font/woff', '.woff2': 'font/woff2',
};
const report = { cases: [], errors: [], compactExifChecks: 0 };

function photo(portrait) {
  const [w, h] = portrait ? [600, 900] : [1200, 800];
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">
    <rect x="3" y="3" width="${w-6}" height="${h-6}" fill="#41644b" stroke="#ffc97b" stroke-width="6"/>
    <text x="24" y="80" fill="white" font-size="44">${portrait ? 'Portrait' : 'Landscape'}</text></svg>`;
}

async function run() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || undefined,
    ignoreDefaultArgs: ['--hide-scrollbars'],
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  try {
    async function setup({ width, height = 844, host = null, fault = null, single = false, research = false }) {
      const touch = width < 500;
      const context = await browser.newContext({
        viewport: { width, height }, hasTouch: touch, isMobile: touch, reducedMotion: 'reduce',
      });
      const child = research ? 'research.html' : single ? manifest.guide_single : manifest.guide_multi;
      const childURL = (host === 'local' ? LOCAL : CH) + galleryPath + encodeURIComponent(child);
      await context.route('**/*', async route => {
        const request = route.request();
        const url = new URL(request.url());
        assert.equal(request.method(), 'GET');
        if (host && url.pathname === '/isolated-host' && [PH, LOCAL].includes(url.origin)) {
          let html = fs.readFileSync(path.join(root, 'parent-template.html'), 'utf8').replace('CHILD_URL', childURL);
          if (host === 'body') {
            html = html.replace('id="kinoko-home-portal"', 'id="galleryWrapper"')
              .replace('<!-- HOST_SCROLL_STYLE -->', '<style>html{overflow:hidden}body{height:100vh;overflow-y:scroll}</style>');
          }
          // Inject failures only into this routed copy of the parent.
          if (fault === 'reject') html = html.replace("} else if (data.type === 'photoOpening') {",
            "} else if (data.type === 'photoOpening') { iframe.contentWindow.postMessage({type:'photoOpeningAck',id:data.id,ok:false},galleryOrigin); return;");
          if (fault === 'timeout') html = html.replace(
            "iframe.contentWindow.postMessage({type:'photoOpeningAck', id:data.id, ok}, galleryOrigin);",
            '/* ACK dropped in the fixture */');
          if (fault === 'delay') html = html.replace(
            "iframe.contentWindow.postMessage({type:'photoOpeningAck', id:data.id, ok}, galleryOrigin);",
            "setTimeout(() => iframe.contentWindow.postMessage({type:'photoOpeningAck', id:data.id, ok}, galleryOrigin), 500);");
          return route.fulfill({ contentType: 'text/html', body: html });
        }
        if ((request.resourceType() === 'image' || url.hostname === 'cdn-ak.f.st-hatena.com') &&
            !url.pathname.endsWith('.webp')) {
          return route.fulfill({ contentType: 'image/svg+xml',
            body: photo([...url.pathname].reduce((sum, char) => sum + char.charCodeAt(0), 0) % 2 === 0) });
        }
        const vendor = ['cdn.jsdelivr.net', 'unpkg.com'].includes(url.hostname);
        const folder = path.join(root, vendor ? 'vendor' : research ? 'after' : 'guide');
        const name = vendor ? url.pathname.split('/').pop() : decodeURIComponent(url.pathname.slice(galleryPath.length));
        if (!vendor && (![CH, LOCAL].includes(url.origin) || !url.pathname.startsWith(galleryPath))) return route.abort();
        const file = path.resolve(folder, name);
        if (!file.startsWith(folder + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) return route.abort();
        return route.fulfill({ path: file, contentType: mime[path.extname(file)] || 'application/octet-stream' });
      });
      await context.addInitScript(() => {
        window.embedEvidence = { messages: [], starts: [], clicks: [], hostReady: false };
        const evidence = window.embedEvidence;
        const scroll = () => scrollY || document.body.scrollTop;
        addEventListener('message', event => {
          if (event.source === parent && event.origin === 'https://exsudoporus-ruber.hatenablog.jp' &&
              event.data?.type === 'requestHeight' && event.data.photoOpeningProtocol === 1) evidence.hostReady = true;
          if (event.source === document.querySelector('#photoGallery')?.contentWindow &&
              ['https://charchan123.github.io', 'http://127.0.0.1:8768'].includes(event.origin) &&
              ['photoOpening', 'photoOpeningCancel', 'lgOpening', 'lgClosed'].includes(event.data?.type)) {
            evidence.messages.push({ ...event.data, y: scroll() });
          }
        });
        addEventListener('lgBeforeOpen', () => evidence.starts.push({ height: innerHeight, y: scroll() }), true);
        addEventListener('click', event => {
          if (event.isTrusted && event.target.closest('.guide-photo-hero, .gallery-item, .research-photo')) evidence.clicks.push(scroll());
        }, true);
      });
      const page = await context.newPage();
      page.on('pageerror', error => report.errors.push(error.message));
      await page.goto(host ? (host === 'local' ? LOCAL : PH) + '/isolated-host' : childURL);
      if (host) await page.frameLocator('#photoGallery').locator(research ? '.research-photo' : '#tab-guide').first().waitFor();
      const frame = host ? page.frames().find(f => f.url() === childURL) : page;
      if (host && host !== 'local') await frame.waitForFunction(() => window.embedEvidence.hostReady);
      return { context, page, frame, width, height };
    }

    async function geometry(s) {
      const viewport = s.page.viewportSize();
      const frameBox = await s.page.locator('#photoGallery').count()
        ? await s.page.locator('#photoGallery').boundingBox() : { x: 0, y: 0 };
      const metrics = await s.frame.evaluate(() => {
        const bounds = selector => {
          const el = document.querySelector(selector);
          if (!el || !el.getClientRects().length) return null;
          const r = el.getBoundingClientRect();
          return { x:r.x, y:r.y, right:r.right, bottom:r.bottom, width:r.width, height:r.height };
        };
        return { height:innerHeight, image:bounds('.lg-current img.lg-object'),
          close:bounds('.lg-close'), caption:bounds('.lg-sub-html'),
          ratio:document.querySelector('.lg-current img.lg-object')?.naturalWidth /
            document.querySelector('.lg-current img.lg-object')?.naturalHeight };
      });
      return { ...metrics, viewport, frameBox };
    }
    function fits(m) {
      const { viewport, frameBox } = m;
      assert.ok(Math.abs(m.height - viewport.height) <= 1, 'child viewport height ' + JSON.stringify(m));
      for (const key of ['image', 'close', 'caption']) {
        const rect = m[key];
        assert.ok(rect && rect.width > 0 && rect.height > 0 && rect.x + frameBox.x >= -1 &&
          rect.y + frameBox.y >= -1 && rect.right + frameBox.x <= viewport.width + 1 &&
          rect.bottom + frameBox.y <= viewport.height + 1, key + ' not contained ' + JSON.stringify(m));
      }
      assert.ok(Math.abs(m.image.width / m.image.height - m.ratio) < .02, 'image retains aspect ratio');
    }
    async function swipe(s) {
      const { width, height } = s.page.viewportSize();
      const client = await s.context.newCDPSession(s.page);
      const send = (type, touches) => client.send('Input.dispatchTouchEvent', {type, touchPoints:touches});
      const start = Math.round(width * .8), y = Math.round(height * .45);
      await send('touchStart', [{x:start, y}]);
      for (let step = 1; step <= 8; step++) {
        await send('touchMove', [{x:Math.round(start - step * width * .07), y}]);
      }
      await send('touchEnd', []);
      await client.detach();
    }
    const hostState = s => s.page.evaluate(() => {
      const html = document.documentElement, body = document.body;
      return { y:scrollY || body.scrollTop, root:getComputedStyle(html).overflowY,
        body:getComputedStyle(body).overflowY, gutter:innerWidth-html.clientWidth,
        open:!!document.querySelector('[data-kinoko-lightbox]:popover-open') };
    });
    async function opened(s) {
      await s.frame.waitForFunction(() => document.querySelector('.lg-current img.lg-object')?.naturalWidth > 0);
      await s.frame.locator('.lg-outer.lg-visible').waitFor();
      await s.frame.waitForTimeout(450);
    }
    async function close(s, keyboard = false) {
      if (keyboard) await s.page.keyboard.press('Escape'); else await s.frame.locator('.lg-close').click();
      await s.frame.locator('.lg-show').waitFor({ state:'detached' });
      await s.page.waitForFunction(() => !document.querySelector('[data-kinoko-lightbox]:popover-open'));
    }
    async function select(s, type) {
      if (type === 'tile') {
        await s.frame.locator('#tab-gallery').click();
        const trigger = s.frame.locator('.gallery-item').last();
        await trigger.waitFor();
        await s.frame.waitForFunction(() => document.querySelector('.gallery-item[data-lg-id]'));
        return trigger;
      }
      const trigger = s.frame.locator('.guide-photo-hero');
      if (await s.frame.locator('.guide-thumb-btn').count() > 1) await s.frame.locator('.guide-thumb-btn').nth(1).click();
      return trigger;
    }
    async function position(s, trigger) {
      await trigger.scrollIntoViewIfNeeded();
      // Bring the trigger to the middle without moving the inner iframe viewport.
      if (await s.page.locator('#photoGallery').count()) {
        const rect = await trigger.boundingBox();
        await s.page.evaluate(delta => {
          const body = document.body;
          (getComputedStyle(document.documentElement).overflowY === 'hidden' ? body : window)
            .scrollBy({ top:delta, behavior:'instant' });
        }, rect.y + rect.height / 2 - s.height / 2);
      }
      await s.page.waitForTimeout(150);
      return hostState(s);
    }
    async function verifyCase(width, host, type, {single = false, rotate = false} = {}) {
      const s = await setup({ width, host, single });
      const trigger = await select(s, type);
      const url = await trigger.getAttribute('href');
      const caption = await s.frame.locator('.gallery-item').evaluateAll((nodes, url) =>
        nodes.find(n => n.getAttribute('href') === url)?.dataset.subHtml, url);
      const before = await position(s, trigger);
      if (host) assert.ok(before.y > 120, 'test starts well below the document top');
      await trigger.click();
      await opened(s);
      const initial = await geometry(s);
      const started = await s.frame.evaluate(() => window.embedEvidence.starts[0]);
      const during = await hostState(s);
      const messages = await s.page.evaluate(() => window.embedEvidence.messages);
      if (probe) {
        await s.page.screenshot({path:path.join(root,'screenshots',`guide-before-${host}-${width}-${type}.png`)});
        if (host !== 'local') await close(s);
        report.cases.push({width, host, type, initial, started, before, during, after:await hostState(s), messages});
        await s.context.close();
        return;
      }
      fits(initial);
      assert.equal(await s.frame.locator('.lg-current img.lg-object').getAttribute('src'), url);
      assert.ok(await s.frame.locator('.lg-sub-html').evaluate((node, caption) => {
        const expected = document.createElement('template');
        expected.innerHTML = caption;
        return node.innerHTML === expected.innerHTML;
      }, caption), 'the selected photograph keeps its complete capture caption');
      const typography = await s.frame.locator('.lg-sub-html').evaluate(node => {
        const middle=node.querySelector('.exif-middle'), bottom=node.querySelector('.exif-bottom-row'),
          capture=node.querySelector('.exif-capture-row'), title=node.querySelector('.exif-title');
        if (!middle || !bottom || !capture || !title) return null;
        const m=getComputedStyle(middle), b=getComputedStyle(bottom), t=getComputedStyle(title);
        return {middleMargin:m.marginBottom,bottomMargin:b.marginBottom,
          titleSize:t.fontSize,titleMargin:t.marginBottom,middleSize:m.fontSize,bottomSize:b.fontSize,
          middleLine:parseFloat(m.lineHeight),bottomLine:parseFloat(b.lineHeight),
          middleGap:bottom.getBoundingClientRect().top-middle.getBoundingClientRect().bottom,
          captureGap:capture.getBoundingClientRect().top-bottom.getBoundingClientRect().bottom};
      });
      if (typography) {
        const compact=width<=520 || s.height<=600;
        assert.equal(typography.titleSize,compact?'17px':'20px');
        assert.equal(typography.titleMargin,compact?'3px':'6px');
        assert.equal(typography.middleSize,compact?'12px':'15px');
        assert.equal(typography.bottomSize,compact?'12px':'14px');
        assert.equal(typography.middleMargin,'1px');
        assert.equal(typography.bottomMargin,'1px');
        assert.ok(Math.abs(typography.middleLine-(compact?15:18.75))<.1);
        assert.ok(Math.abs(typography.bottomLine-(compact?15:17.5))<.1);
        assert.ok(Math.abs(typography.middleGap-1)<=1 && Math.abs(typography.captureGap-1)<=1,
          'compact EXIF row gaps '+JSON.stringify(typography));
        report.compactExifChecks++;
      }
      if (host) {
        assert.equal(during.open, true);
        assert.equal(during.root, 'hidden');
        assert.equal(during.body, 'hidden');
        assert.ok(during.gutter <= 1);
        if (type === 'hero') {
          assert.equal(messages.filter(msg => msg.type === 'photoOpening').length, 1);
          assert.equal(messages.filter(msg => msg.type === 'lgOpening').length, 0);
          assert.ok(Math.abs(started.height - s.height) <= 1, 'viewport established before lgBeforeOpen');
          assert.ok(Math.abs(messages[0].y - before.y) <= 1, 'snapshot taken at original host scroll');
        }
      }
      if (host && type === 'hero' && !single) {
        await s.page.screenshot({path:path.join(root,'screenshots',`guide-after-${host}-${width}.png`)});
        if (rotate) {
          await s.page.setViewportSize({ width:844, height:390 });
          await s.frame.waitForFunction(() => innerHeight === 390);
          await s.frame.waitForTimeout(400);
          fits(await geometry(s));
          await s.page.setViewportSize({ width, height:s.height });
          await s.frame.waitForFunction(height => innerHeight === height, s.height);
        }
        await s.page.keyboard.press('ArrowRight');
        await s.frame.waitForFunction(src => document.querySelector('.lg-current img.lg-object')?.src !== src, url);
        await s.frame.waitForTimeout(450);
        const next = await geometry(s);
        fits(next);
        assert.ok(initial.ratio < 1 && next.ratio > 1, 'portrait and landscape slides');
        if (width === 1280) {
          await s.frame.locator('.lg-zoom-in').click();
          await s.frame.locator('.lg-outer.lg-zoomed').waitFor();
          await s.frame.locator('.lg-actual-size').click();
        } else if (rotate) {
          const beforeSwipe = await s.frame.locator('.lg-current img.lg-object').getAttribute('src');
          await swipe(s);
          await s.frame.waitForFunction(src => document.querySelector('.lg-current img.lg-object')?.src !== src, beforeSwipe);
          await s.frame.waitForTimeout(450);
          fits(await geometry(s));
        }
      }
      await close(s, type === 'tile' && width === 1280);
      const after = await hostState(s);
      assert.equal(after.open, false);
      assert.equal(after.root, before.root);
      assert.equal(after.body, before.body);
      if (host) {
        const restoration = type === 'hero' ? before.y : messages.find(msg => msg.type === 'lgOpening')?.y;
        assert.ok(Number.isFinite(restoration) && Math.abs(after.y - restoration) <= 1,
          'host scroll restored '+JSON.stringify({before, after, messages}));
      }
      if (type === 'hero') {
        assert.equal(await s.frame.locator('#tab-guide').getAttribute('aria-selected'), 'true');
        await s.frame.waitForFunction(() => document.activeElement === document.querySelector('.guide-photo-hero'));
        await s.page.waitForTimeout(350);
        assert.equal((await hostState(s)).y, after.y, 'restoring focus does not cause a delayed jump');
      }
      report.cases.push({width, host, type, single, rotate, initial, started, before, during, after});
      await s.context.close();
    }

    async function withFallback(host, fault) {
      const s = await setup({ width:390, host, fault });
      const trigger = await select(s, 'hero');
      const url = await trigger.getAttribute('href');
      const before = await position(s, trigger);
      if (fault) {
        await trigger.evaluate(a => { a.click(); a.click(); });
        const opening = await s.page.waitForFunction(() => window.embedEvidence.messages.find(m => m.type === 'photoOpening'));
        const { id } = await opening.jsonValue();
        if (fault === 'timeout') {
          // Valid origin with a stale ID, and the right ID from the wrong window.
          await s.page.evaluate(target => document.querySelector('iframe').contentWindow.postMessage(
            {type:'photoOpeningAck', id:'stale', ok:true}, target), CH);
          await s.frame.evaluate(id => window.postMessage({type:'photoOpeningAck', id, ok:true}, location.origin), id);
          await s.frame.waitForTimeout(100);
          assert.equal(await s.frame.locator('.lg-show').count(), 0);
        }
        await s.page.waitForFunction(id => window.embedEvidence.messages.some(m => m.type === 'photoOpeningCancel' && m.id === id), id);
        assert.equal(await s.page.evaluate(() => window.embedEvidence.messages.filter(m => m.type === 'photoOpening').length), 1);
      }
      const [popup] = await Promise.all([s.page.waitForEvent('popup'), trigger.click()]);
      await popup.waitForURL(url);
      assert.equal(await s.frame.locator('.lg-show').count(), 0);
      const after = await hostState(s);
      assert.equal(after.open, false);
      assert.equal(after.root, before.root);
      assert.equal(after.y, before.y);
      assert.equal(await s.frame.locator('#tab-guide').getAttribute('aria-selected'), 'true');
      report.cases.push({ case:'native fallback', host, fault, before, after });
      await s.context.close();
    }

    async function delayedApproval() {
      const s = await setup({ width:390, host:'root', fault:'delay' });
      const trigger = await select(s, 'hero');
      const before = await position(s, trigger);
      await trigger.evaluate(a => { a.click(); a.click(); });
      await s.page.waitForFunction(() => !!document.querySelector('[data-kinoko-lightbox]:popover-open'));
      assert.equal(await s.frame.locator('.lg-show').count(), 0, 'LightGallery waits for the matched ACK');
      await opened(s);
      fits(await geometry(s));
      await close(s, true);
      assert.equal((await hostState(s)).y, before.y);
      assert.equal(await s.page.evaluate(() => window.embedEvidence.messages.filter(m => m.type === 'photoOpening').length), 1);
      report.cases.push({ case:'delayed ACK and rapid double click' });
      const reopen = await position(s, trigger);
      await trigger.evaluate(a => a.click());
      await s.frame.locator('#tab-gallery').evaluate(a => a.click());
      await s.page.waitForFunction(() => window.embedEvidence.messages.some(m => m.type === 'photoOpeningCancel'));
      assert.equal(await s.frame.locator('.lg-show').count(), 0);
      await s.page.waitForFunction(() => !document.querySelector('[data-kinoko-lightbox]:popover-open'));
      assert.equal((await hostState(s)).y, reopen.y);
      report.cases.push({ case:'tab change during delayed ACK cancels the opening' });
      await s.context.close();
    }

    async function verifyResearch() {
      const s = await setup({ width:390, host:'root', research:true });
      const trigger = s.frame.locator('.research-photo').nth(4);
      const before = await position(s, trigger);
      await trigger.click();
      const dialog = s.frame.locator('.best-shot-dialog[open]');
      await dialog.waitFor();
      assert.equal(await dialog.locator('img').getAttribute('src'), await trigger.getAttribute('href'));
      assert.equal((await hostState(s)).open, true);
      await dialog.locator('.shot-close').click();
      await s.page.waitForFunction(() => !document.querySelector('[data-kinoko-lightbox]:popover-open'));
      assert.equal((await hostState(s)).y, before.y);
      report.cases.push({ case:'research observer retains embedded open and scroll restoration' });
      await s.context.close();
    }

    if (probe) {
      for (const width of [1280, 390]) for (const host of ['root', 'local']) {
        for (const type of ['hero', 'tile']) await verifyCase(width, host, type);
      }
      return;
    }

    for (const width of [1280, 390]) for (const host of [null, 'root', 'body']) {
      for (const type of ['hero', 'tile']) await verifyCase(width, host, type, {rotate:width === 390 && host === 'body'});
    }
    await verifyCase(390, 'root', 'hero', {single:true});
    await delayedApproval();
    await withFallback('local', null);
    await withFallback('root', 'reject');
    await withFallback('root', 'timeout');
    await verifyResearch();
    assert.ok(report.compactExifChecks > 0, 'at least one real four-line EXIF caption measured');
    assert.deepEqual(report.errors, []);
  } finally {
    await browser.close();
  }
}

run().catch(error => {
  console.error(error);
  report.failure = String(error);
  process.exitCode = 1;
}).finally(() => {
  fs.writeFileSync(path.join(root, probe ? 'guide-baseline.json' : 'guide-result.json'), JSON.stringify(report,null,2));
  console.log(`${report.cases.length} guide cases recorded.`);
});
