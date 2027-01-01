from playwright.sync_api import sync_playwright
from pathlib import Path as P
import json,os,sys
pages={'home':'new-top','diary':'diary','article':'post-14729835035342508157','guide':'index','kana':'か行','gallery':'ハナイグチ.html#gallery-view','species':'ベニテングタケ','slide':'ハナイグチ','season':'season','features':'features','best':'best-shots','annual':'best-shots-2025','lab':'research','case':'research.html#comments-research-1897f747ee31385c','note':'favorite','records':'records','search':'index.html?q=タケ','empty':'index.html?q=ZZZNOTFOUND','year':'best-shots-2026','month':'diary.html?month=2026-10','unknown':'不明'}
def browser(pw):
 return pw.chromium.launch(executable_path=os.getenv('CHROME','/tmp/chromium'),args=['--no-sandbox'])
def start(b):
 p=b.new_page(locale='ja-JP',reduced_motion='reduce');p.set_default_timeout(13000)
 p.on('pageerror',lambda e:errors.append([p.url.split('/')[-1],str(e)[:250]]))
 p.route('https://**',lambda r:(external.append(r.request.url[:100]),r.abort())[-1])
 return p
def go(p,file):
 if "#" in file:p.goto("about:blank")
 p.goto((P('preview').resolve().as_uri()+'/')+file+('' if '.html' in file else '.html'),wait_until='domcontentloaded')
def shot(p,name,w):
 p.screenshot(path=f'screens/{name}-{w}.jpg',quality=89,animations='disabled',timeout=20000)
errors=[];external=[];report=[]
if __name__=='__main__':
 P('screens').mkdir(exist_ok=True)
 with sync_playwright() as pw:
  b=browser(pw)
  p=start(b)
  for name,file in pages.items():
   if len(sys.argv)>1 and name not in sys.argv[1:]:continue
   if not (P('preview')/(file.split('.html')[0]+'.html')).exists():print('missing',name);continue
   p.set_viewport_size({'width':1366,'height':1030})
   go(p,file)
   if name=='case':p.wait_for_selector('.k-expanded .comment-form')
   if name=='gallery':p.wait_for_selector('.detail-mosaic-column')
   p.wait_for_timeout(370)
   for w in (1366,390,320,360,412,768,1024,1920):
    p.set_viewport_size({'width':w,'height':1030 if w>=768 else 931})
    p.wait_for_timeout(500 if name in ('gallery','unknown') else 66)
    if name=='case':p.locator('.k-expanded').first.evaluate("e=>e.scrollIntoView({block:'start'})")
    if name in ('gallery','unknown'):
     p.wait_for_function('''()=>{let g=document.querySelector(".detail-mosaic");return !g||g.scrollWidth<=g.clientWidth+2}''')
    info=p.evaluate("""()=>{const a=[...document.querySelectorAll('main a,main button,main input,main img,main h1,main h2,main h3,main p,main dd,main .mushroom-card-name')].filter(e=>e.offsetWidth&& !e.closest('.guide-thumb-row,.record-stars-native,.lg-container,[hidden]'));
    const out=a.filter(e=>e.getBoundingClientRect().right>innerWidth+2||e.getBoundingClientRect().left < -2||(!e.matches('input,img,.record-preview-excerpt')&&e.scrollWidth>e.clientWidth+3&&e.clientWidth>1)).map(e=>e.tagName+'.'+e.className+':'+e.clientWidth+'/'+e.scrollWidth);
    return {width:document.documentElement.scrollWidth,out:[...new Set(out)].slice(0,10),broken:a.filter(e=>e.tagName=='IMG'&&e.complete&&!e.naturalWidth).map(e=>e.src.split('/').pop()).slice(0,4),links:document.querySelectorAll('.k-nav a').length}}""")
    report.append(dict(page=name,w=w,**info))
    if info['width']>w or info['out'] or info['broken']: print(name,w,info,flush=True)
    if w in (1366,390):p.wait_for_timeout(270);shot(p,name,w)
   print('done',name,errors[-1:] if errors else '',flush=True)
   P('widths.json').write_text(json.dumps(dict(report=report,errors=errors,external=external),ensure_ascii=False,indent=1))
  b.close()
