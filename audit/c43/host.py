from pathlib import Path as P
from playwright.sync_api import sync_playwright
from urllib.parse import unquote,urlparse
import sys,re,os
from design43.hatena import candidate
from design43 import BLOG,PAGES,DIARY
after='after' in sys.argv
root=P('fresh' if after else 'base')
host=candidate(root) if after else ''
def intercept(r):
 u=unquote(r.request.url)
 if r.request.method!='GET':return r.abort()
 path=urlparse(u).path
 file={BLOG+'/':'live.html',BLOG+'/entry/2026/11/22/222401':'articles/14729835035342508157.html',DIARY:'archive.html'}.get(u)
 if file:
  raw=P(file).read_text().replace('<div id="top-editarea">','<div id="top-editarea">'+host)
  return r.fulfill(body=raw,content_type='text/html;charset=utf-8')
 if u.startswith(PAGES):
  f=root/(path.split('/hatena-photo-gallery/')[-1] or 'index.html')
  if f.is_file() and f.suffix!='.json':return r.fulfill(path=f)
 if 'usercss.blog.st-hatena.com' in u:return r.fulfill(path='hat.css')
 if 'cdn.blog.st-hatena.com/css/blog.css' in u:return r.fulfill(path='system.css')
 if 'cdn.jsdelivr.net/npm/lightgallery' in u:return r.fulfill(path='base/lightgallery/'+path.split('/')[-1])
 if 'imagesloaded@' in u:return r.fulfill(path='imagesloaded.js')
 if path.endswith('20251103232602.jpg'):return r.fulfill(path='banner.jpg')
 if 'cdn-ak.f.st-hatena.com/images/fotolife/' in u:
  f=P('photos')/(P(path).stem+'.webp')
  if f.exists():return r.fulfill(path=f)
 if u.startswith('https://s.hatena.ne.jp/js/') and P(path).name in ('star.js','HatenaStar.js'):return r.fulfill(path=P(path).name)
 return r.abort()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv("CHROME","/tmp/chromium"),args=['--no-sandbox'])
 p=b.new_page(locale='ja-JP')
 p.route('**/*',intercept)
 for name,url in [('home',BLOG+'/'),('article',BLOG+'/entry/2026/11/22/222401'),('archive',DIARY)]+([] if after else [(n,PAGES+n+'.html') for n in ['new-top','index','best-shots-2025','research','ハナイグチ','か行','season','features','favorite','records']]):
  p.set_viewport_size({'width':1366,'height':970})
  p.goto(url,wait_until='domcontentloaded',timeout=60000)
  if name=='home':p.wait_for_timeout(1500)
  for w in ([1366,320,360,390,412,768,1024,1920] if after else [1366,390]):
   p.set_viewport_size({'width':w,'height':970});p.wait_for_timeout(550)
   print(name,w,p.evaluate("[document.documentElement.scrollWidth,document.body.className,Array.from(document.images).filter(e=>e.naturalWidth).length,document.querySelector('#photoGallery')?.height]"),flush=True)
   if w in (1366,390):p.screenshot(path=f'screens/{"host" if after else "before"}-{name}-{w}.jpg',quality=87)
 if after:
  p.set_viewport_size({'width':412,'height':915})
  p.goto(BLOG+'/',wait_until='domcontentloaded')
  p.wait_for_selector('body.kinoko-home-active',timeout=15000)
  for i,u in ((None,'new-top.html'),(1,'index.html'),(2,'best-shots.html'),(3,'research.html')):
   frame=p.frame_locator('#photoGallery')
   if i:frame.locator('.k-nav a').nth(i).click()
   p.wait_for_function('(u)=>document.querySelector("#photoGallery").clientHeight>650',arg=u)
   p.wait_for_timeout(1300)
   child=p.locator('#photoGallery').element_handle().content_frame()
   print('frame URL',child.url,flush=True)
   assert child.url.split('?')[0].split('#')[0]==PAGES+u,child.url
   height=child.locator('main').evaluate("m=>m.getBoundingClientRect().bottom+scrollY")
   outer=p.locator('#photoGallery').evaluate('f=>f.clientHeight')
   print(u,'iframe',outer,'main',height,flush=True)
   assert outer+6>=height,(u,outer,height)
   if not i:
    assert child.locator('[data-hatena-star-variant="profile-icon"]').count()==3
    assert child.locator('.record-stars-total').evaluate_all("a=>a.every((x,i)=>x.href===document.querySelectorAll('.record-star-permalink')[i].href)")
    assert child.locator('.k-search form').get_attribute('action')==BLOG+'/search'
 b.close()
