"""Capture one viewport of every packaged page per width. No external transport."""
from widths import *
import csv
from urllib.parse import unquote
folder=P('catalog')
folder.mkdir(exist_ok=True)
files=sorted(P('preview').glob('*.html'))
with sync_playwright() as pw:
 b=browser(pw)
 for w,h in [(390,895),(1366,940)]:
  if len(sys.argv)>1 and str(w) not in sys.argv:continue
  p=start(b);p.set_viewport_size(dict(width=w,height=h))
  p.set_default_timeout(10000)
  with (folder/f'{w}.csv').open('w',encoding='utf-8-sig') as f:
   out=csv.writer(f);out.writerow(['No.','page','width','broken','nav','errors'])
   for i,file in enumerate(files,1):
    target=folder/f'{w}-{i:03}.jpg'
    n=len(errors)
    try:
     p.goto(file.resolve().as_uri(),wait_until='load',timeout=15000)
     p.evaluate("""async()=>{await document.fonts.ready;await Promise.all([...document.images].filter(i=>i.offsetWidth&&i.getBoundingClientRect().top<innerHeight).map(i=>i.decode().catch(()=>null)));await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))}""")
     a=p.evaluate("""()=>[document.documentElement.scrollWidth,[...document.images].filter(i=>i.offsetWidth&&i.complete&&!i.naturalWidth).length,document.querySelectorAll('.k-nav a').length]""")
     p.screenshot(path=str(target),quality=78,animations='disabled')
     out.writerow([i,file.name,*a,len(errors)-n])
     if a!=[w,0,4] or n!=len(errors):print('inspect',w,i,file.name,a,errors[n:],flush=True)
    except Exception as e:
     print('error',w,i,str(e)[:180],flush=True);out.writerow([i,file.name,'','','','error'])
    if i%25==0:f.flush();print(w,i,flush=True)
  p.close()
 b.close()
print('external',len(external),'errors',len(errors))
