from widths import *
from urllib.parse import unquote,urlparse
import traceback
results={}
with sync_playwright() as pw:
 b=browser(pw);p=start(b);p.set_default_timeout(7500)
 mode=os.getenv('MODE','file')
 def route(r):
  f=P('preview')/unquote(urlparse(r.request.url).path).lstrip('/')
  if f.is_file() and r.request.method=='GET':return r.fulfill(path=f)
  return r.abort()
 if mode=='http':p.route('https://local.test/**',route)
 def openpage(file):
  if mode=='http':p.goto('https://local.test/'+file+('' if '.html' in file else '.html'),wait_until='domcontentloaded')
  else:go(p,file)
 def test(f):
  if len(sys.argv)>1 and f.__name__ not in sys.argv[1:]:return
  try:
   p.goto('about:blank');p.set_viewport_size({'width':412,'height':915});f()
   results[f.__name__]='PASS'
  except Exception as e:results[f.__name__]=traceback.format_exc()[-750:]
  print(f.__name__,results[f.__name__],flush=True)
 click=lambda s:p.locator(s).first.click()
 def snap(n):
  if mode=='file':shot(p,n,412)
 @test
 def nav():
  openpage('new-top')
  assert p.locator('.k-nav a').count()==4
  click('.k-menu summary');assert p.locator('.k-menu nav').is_visible()
  p.keyboard.press('Escape');assert not p.locator('.k-menu nav').is_visible()
  click('.k-search summary');p.fill('[name=q]','富士山');p.keyboard.press('Enter')
  p.wait_for_selector('.local-row');assert '富士山' in p.locator('#local-list h1').inner_text()
  openpage('new-top');click('.k-read');p.wait_for_selector('.local-body img')
  for i,url in enumerate(['diary.html','index.html','best-shots.html','research.html']):
   openpage('new-top');p.locator('.k-nav a').nth(i).click()
   p.wait_for_url('**/'+url)
 @test
 def diary():
  openpage('diary');a=p.locator('.local-row h2').first.inner_text()
  click('.local-sort a:nth-child(2)');p.wait_for_url('**/*popular=1');p.wait_for_selector('.local-row')
  assert p.locator('.local-row h2').first.inner_text()!=a
  click('#local-list nav:last-child a');p.wait_for_url('**/*page=2')
  click('.local-aside a');p.wait_for_url('**/*month=*')
  click('.local-row h2 a');p.wait_for_selector('.local-body');assert p.locator('.local-body img').count()
 @test
 def names():
  openpage('index');p.fill('.index-search-input','べにてんぐ');p.wait_for_selector('.search-result-item')
  a=p.locator('.search-result-item').all_inner_texts()
  p.fill('.index-search-input','ベニテング');assert a==p.locator('.search-result-item').all_inner_texts()
  p.fill('.index-search-input','タケ');click('[data-move="1"]');assert 'page=2' in p.url
  p.fill('.index-search-input','NO_MATCH_X');p.wait_for_selector('.search-empty')
  click('a.aiuo-link[href="か行.html"]');p.wait_for_load_state('load');click('button[data-kana="キ"]');p.wait_for_selector('button.active[data-kana="キ"]')
  p.fill('.search-input','き');assert 0<p.locator('.mushroom-card:visible').count()<p.locator('.mushroom-card').count()
 @test
 def facets():
  openpage('season');click('#tab-autumn')
  click('#season-autumn .k-months button:nth-child(2)')
  assert 0<p.locator('#season-autumn .mushroom-card:visible').count()<p.locator('#season-autumn .mushroom-card').count()
  snap('capture-month')
  openpage('features');click('.feature-filter')
  assert 0<p.locator('.feature-card:visible').count()<p.locator('.feature-card').count()
  click('.feature-clear');assert not p.locator('.feature-card[style*="none"]').count()
 @test
 def guide():
  openpage('ハナイグチ');p.wait_for_selector('.guide-photo-hero img')
  assert p.locator('#tab-guide').get_attribute('aria-selected')=='true'
  click('.guide-play');click('.guide-thumb-btn');p.wait_for_timeout(300)
  img=p.locator('.guide-photo-hero img').last.get_attribute('src')
  click('[data-step="1"]');p.wait_for_function('s=>document.querySelector(".guide-photo-hero img:last-of-type").getAttribute("src")!==s',arg=img)
  click('[data-step="-1"]');click('details.research summary');assert p.locator('details.research a').count()
  p.locator('.guide-safety').scroll_into_view_if_needed();snap('safety')
  click('#tab-gallery');p.wait_for_selector('.detail-mosaic-column')
  sizes=p.evaluate("""()=>{const g=document.querySelector('.detail-mosaic');return [getComputedStyle(g).borderRadius,...[...g.querySelectorAll('.gallery-item img')].map(i=>Math.abs(i.width/i.height-i.naturalWidth/i.naturalHeight))]}""")
  assert sizes[0]=='9px' and max(sizes[1:])<.04,sizes
  p.reload();p.wait_for_selector('#gallery-view:visible')
 @test
 def favorite():
  openpage('ハナイグチ.html#gallery-view');p.wait_for_selector('.detail-mosaic-column')
  click('.thumb-fav');p.wait_for_selector('.thumb-fav.is-fav')
  openpage('favorite');p.wait_for_selector('.favorite-gallery .gallery-item');snap('saved')
 @test
 def zoom():
  openpage('ハナイグチ');p.wait_for_selector('.guide-photo-hero img');click('.guide-photo-hero')
  p.wait_for_selector('.lg-outer.lg-visible');p.wait_for_timeout(530);snap('zoom');p.keyboard.press('Escape')
 @test
 def exhibit():
  openpage('best-shots');click('.k-years a[href="best-shots-2025.html"]')
  p.wait_for_selector('.annual-best');assert p.locator('.best-shot-month').count()>1
  click('.annual-best .best-shot-photo');p.wait_for_selector('.lg-outer.lg-visible,dialog[open]')
 @test
 def lab():
  openpage('research');p.wait_for_selector('#research-case-order')
  p.select_option('#research-case-order','capture');click('.k-more');p.wait_for_selector('.comment-form')
  p.fill('.comment-form textarea','合成テスト');click('.comment-form button[type="submit"]')
  p.get_by_text('人間確認を試す（模擬）',exact=True).click();p.wait_for_selector('.comment-body')
  assert p.locator('.comment-body').first.inner_text()=='合成テスト'
  p.once('dialog',lambda d:d.accept());p.get_by_text('自分のコメントを削除',exact=True).click()
  p.get_by_text('投稿者によって削除されました。',exact=True).wait_for()
  click('.k-expanded .k-more');assert not p.locator('.k-expanded').count()
 @test
 def notification():
  p.add_init_script("""if(location.pathname.endsWith('research.html'))addEventListener('DOMContentLoaded',()=>{}, {once:true})""")
  openpage('research')
  p.evaluate("""async()=>{for(let i=0;i<24;i++)await fetch('https://preview.invalid/v1/cases/research-1897f747ee31385c/comments',{body:JSON.stringify({nickname:'合成',body:'確認用'+i})})}""")
  click('.k-more');p.wait_for_selector('.comment');assert p.locator('.comment').count()==10
  p.get_by_text('続きのコメントを読む').click();p.wait_for_function("document.querySelectorAll('.comment').length===20")
  p.get_by_text('コメント一覧を更新').click();p.wait_for_function("document.querySelectorAll('.comment').length===10")
  openpage('research.html#comments-research-1897f747ee31385c/12/00000000-0000-4000-8000-000000000012')
  p.wait_for_selector('#comments-research-1897f747ee31385c[open] .comment-form')
 @test
 def long_title():
  openpage('new-top')
  for w in [320,412,1366]:
   p.set_viewport_size({'width':w,'height':915})
   p.evaluate("""()=>{for(const e of document.querySelectorAll('.record-preview-title'))e.textContent='合成試験・とても長いタイトルです'.repeat(6)+'A'.repeat(55)}""")
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
   if w==412:snap('long-title')
 @test
 def missing():
  openpage('new-top');p.eval_on_selector('.record-preview-thumb img',"e=>e.src='missing-photo.webp'");p.wait_for_selector('img.k-failed')
  snap('missing');assert p.locator('.k-read').is_visible()
 b.close()
print(errors,external)
P('actions-'+mode+'.json').write_text(json.dumps(dict(results=results,errors=errors,external=external),ensure_ascii=False,indent=2))
