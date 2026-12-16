// Standalone regression test for the extracted file:// package. No site or network access.
const {chromium}=require(process.env.PLAYWRIGHT_MODULE_PATH||'playwright');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const url=require('node:url').pathToFileURL(path.resolve(process.env.PREVIEW||path.join(__dirname,'preview'),'index.html')).href;
const out=path.resolve(process.env.SCREENS||path.join(__dirname,'screens'));
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||undefined});
 try{
 const page=await browser.newPage({offline:true,locale:'ja-JP'});
 page.setDefaultTimeout(3000);
 const errors=[],metrics=[],external=new Set();
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('request',r=>{if(!r.url().startsWith('file:')&&!r.url().startsWith('data:image/webp;base64,'))errors.push(r.url())});
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 const click=async s=>page.locator(s).first().click();
 const inspect=async label=>{
  await page.locator('main').waitFor();
  const v=await page.evaluate(async()=>{
   await document.fonts.ready;
   await Promise.all([...document.images].map(i=>i.decode()));
   return {overflow:document.documentElement.scrollWidth-innerWidth,height:document.body.scrollHeight,
    urls:[...document.links].filter(a=>a.protocol==='https:').map(a=>[a.href,a.target,a.textContent]),
    images:document.images.length,
    unnamed:[...document.querySelectorAll('a,button')].filter(b=>!b.textContent.trim()&&!b.getAttribute('aria-label')).length};
  });
  assert.ok(v.overflow<=0,label+': overflow '+v.overflow);
  assert.equal(v.unnamed,0,label);
  for(const [u,t,name] of v.urls){assert.equal(t,'_blank');assert(name.includes('公開版'));external.add(u)}
  metrics.push([label,v.height,v.images]);
 };
 const shot=async(name,fullPage=false)=>page.screenshot({type:'jpeg',quality:89,path:path.join(out,name+'.jpg'),fullPage});
 for(const variant of (process.argv[2]||'a')){
  for(const [width,height] of [[390,844],[1280,880],[320,680],[768,1024],[1440,960],[844,390]]){
   const key=variant+'-'+width;
   await page.setViewportSize({width,height});
   await page.goto(url);
   await inspect('index-'+width);
   await click('a[href="#'+variant+'/"]');
   await page.waitForSelector('.brand');
   await page.mouse.move(0,0);await inspect(key);
   await shot(key+'-full',true);
   if([390,1280].includes(width))await shot(key);
   if(variant==='c'){
    await page.fill('form input','富士山');await click('form button');
    await page.waitForSelector('.records a');
    assert.equal(await page.inputValue('input'),'富士山');
    await inspect(key+'-quick-search');await click('header .brand');await page.waitForSelector('.mag');
   }
   if(variant==='b'){
    for(const k of ['white','amber','morel','orange','cover']){
     await click('.controls button:last-child');
     await page.waitForSelector('.b-photo [data-zoom='+k+']');
     await inspect(key+'-'+k);
    }
    await click('.film [data-pick=white]');await click('.controls button:first-child');
   }
   await click('[data-zoom=cover]');
   await page.waitForSelector('#light[open]');
   await inspect(key+'-light');
   if(width===844)await shot(key+'-light');
   await page.keyboard.press('Escape');
   await click('[data-menu]');await page.waitForSelector('#menu[open]');await page.keyboard.press('Escape');
   const go=async target=>{
    await click('header a[href="#'+variant+'/'+target+'"], main a[href="#'+variant+'/'+target+'"]');
    await page.waitForURL(url+'#'+variant+'/'+target);
    await page.waitForSelector('.sub');await inspect(key+'-'+target);
   };
   const back=async()=>{await click('header .brand');await page.waitForSelector('body:not(.sub) .brand')};
   await go('guide');
   await click('[data-row="5"]');
   await page.fill('input','べにてんぐたけ');await go('beni');
   if(width===390)await shot(key+'-detail',true);
   await go('lab');await back();
   for(const target of ['best','lab','log','story/0','find']){
    await go(target);
    if(target==='find'){
     await page.fill('input','富士山');assert(await page.locator('.records a').count()>1);
     await page.fill('input','ベニテングタケ');assert(await page.locator('#results a[href$="/beni"]').count());
     await page.fill('input','');await page.selectOption('#month','2026/11');assert.equal(await page.locator('.records a').count(),1);
     await page.selectOption('#cat','ヒラタケ');assert.equal(await page.locator('.records a').count(),1);
    }
    if(width===1280&&target==='best')await shot(key+'-best',true);
    await back();
   }
  }
 }
 assert.deepEqual(errors,[]);console.log('PASS',metrics.length,'checks',external.size,'public targets',browser.version());
 console.log(metrics.filter(m=>/^[a-c]-\d+$/.test(m[0])));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
