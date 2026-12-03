const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

const base = process.argv[2];
const images = process.argv[3];
const browserPath = process.env.CHROMIUM_BIN;
const publishedWarning = '公的・専門資料には毒性の記載があります';
const cases = ['ヒトクチタケ','ヤグラタケ','チシオタケ','バライロウラベニイロガワリ','ベニヒガサ','ドクツルタケ','マクキヌガサタケ','ホコリタケ','ツチグリ','アミガサタケ'];

async function run() {
  const browser = await chromium.launch({executablePath:browserPath, args:['--no-sandbox']});
  const page = await browser.newPage({viewport:{width:1440,height:980},offline:true});
  const errors=[];
  page.on('pageerror', e => errors.push(e.message));
  const load = filename => page.goto(pathToFileURL(path.join(base,filename)).href);
  const choose = name => page.selectOption('#species',{label:name});
  const image = page.locator('#main-photo');

  try {
    await load('guide-preview.html');
    assert.equal(await page.locator('h1').textContent(), 'ヒトクチタケ');
    const snapshot = JSON.parse(await page.locator('#dataset').textContent());
    for (const width of [320,360,390,412,768,1280,1440]) {
      await page.setViewportSize({width,height:980});
      for (const [i,name] of cases.entries()) {
        await choose(name);
        const expected = snapshot.entries[i];
        assert.equal(await page.locator('h1').textContent(), name);
        assert(await page.locator('.fact').count() >= 1);
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
        assert(overflow <= 0, width + ' x ' + name + ': ' + overflow);
        for (const [j,photo] of expected.photos.entries()) {
          if (j) await page.locator('.thumb').nth(j).click();
          await image.evaluate(img=>img.decode());
          assert.equal(await image.getAttribute('data-observation-id'), photo.id);
          const size = await image.evaluate(i=>[i.naturalWidth,i.naturalHeight,getComputedStyle(i).objectFit]);
          assert.deepEqual(size,[photo.width,photo.height,'contain']);
        }
        const topics = await page.locator('.topic').count();
        assert.equal(topics, name==='チシオタケ'?2:name==='アミガサタケ'?0:1);
        if (name==='アミガサタケ') assert.equal(await page.locator('.notes').count(),0);
        if (name==='ドクツルタケ') {
          assert(await page.locator('.warning').isVisible());
          assert((await page.locator('.warning').innerText()).includes(publishedWarning));
          assert.equal(await page.locator('.warning a[href]').count(),2);
          assert.equal(await page.locator('details .warning').count(),0);
        }
        assert.equal(await page.locator('details[open]').count(),0);
      }
      console.log('PASS',width,'px / 10 subjects / photo IDs, ratios, state, no horizontal scroll');
    }
    await choose('ヒトクチタケ');
    const summary = page.locator('summary');
    await summary.focus(); await page.keyboard.press('Enter');
    assert.equal(await page.locator('details[open]').count(),1);
    const links=await page.locator('details a[href]').evaluateAll(as=>as.map(a=>a.href));
    assert(links.length>=2&&links.every(h=>h.startsWith('https://')));
    await page.keyboard.press('Enter');
    assert.equal(await page.locator('details[open]').count(),0);
    await page.locator('.photo-open').focus();await page.keyboard.press('Enter');
    assert(await page.locator('dialog').isVisible());
    await page.keyboard.press('ArrowRight');
    assert.equal(await page.locator('#photo-position').textContent(),'2 / 2');
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('dialog[open]').count(),0);
    assert(await page.locator('.photo-open').evaluate(x=>x===document.activeElement));
    await choose('チシオタケ');
    assert.equal(await page.locator('details[open]').count(),0);
    await page.setViewportSize({width:768,height:980});
    await page.evaluate(()=>{document.body.style.zoom='200%';});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await page.evaluate(()=>{document.body.style.zoom='';});
    console.log('PASS keyboard details, citations, zoom 200%, photo dialog arrows, Escape, focus restore');
    const mobile = await browser.newPage({viewport:{width:390,height:840},isMobile:true,hasTouch:true,offline:true,deviceScaleFactor:1});
    await mobile.goto(pathToFileURL(path.join(base,'guide-preview.html')).href);
    await mobile.locator('#next').tap(); assert.equal(await mobile.locator('h1').textContent(),'ヤグラタケ');
    await mobile.locator('.photo-open').tap(); assert(await mobile.locator('dialog').isVisible());
    await mobile.locator('#close-photo').tap(); assert.equal(await mobile.locator('dialog[open]').count(),0);
    await mobile.locator('summary').tap(); assert.equal(await mobile.locator('details[open]').count(),1);
    await mobile.close();
    console.log('PASS emulated touch next/photo/dialog close/details');

    if (images) {
      fs.mkdirSync(images,{recursive:true});
      for (const [name,width,slug,opened] of [
        ['ヒトクチタケ',1440,'prototype-hitokuchi-desktop',false],
        ['ヒトクチタケ',390,'prototype-hitokuchi-mobile',false],
        ['ドクツルタケ',390,'prototype-doku-warning',false],
        ['アミガサタケ',1440,'prototype-morel-no-note',false],
        ['チシオタケ',390,'prototype-chishio-two-notes',false],
        ['ヒトクチタケ',1440,'prototype-research-open',true]
      ]) {
        await page.setViewportSize({width,height:920});
        await choose(name);
        await image.evaluate(img=>img.decode());
        if(opened) await page.locator('summary').click();
        await page.evaluate(()=>scrollTo(0,0));
        await page.screenshot({path:path.join(images,slug+'.png'),fullPage:true,animations:'disabled'});
        if (opened) await page.locator('summary').click();
      }
    }
    await load('reader-preview.html');
    const reader = await page.content();
    assert(!reader.includes('山火事の跡で見つかった古い炭素'));
    for (const name of cases) {
      await choose(name);
      assert.equal(await page.locator('.notes').count(),0);
    }
    assert(!reader.includes('小さな穴から胞子が空へ'));
    await load('fixtures/mock-approval.html');
    assert.equal(await page.locator('.topic').count(),3);
    assert(!(await page.content()).includes('非表示フィクスチャ本文'));
    assert.deepEqual(errors,[]);
    console.log('PASS offline reader payload rejects pending/hold, separate fixture renders three notes');
  } finally {
    await browser.close();
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
