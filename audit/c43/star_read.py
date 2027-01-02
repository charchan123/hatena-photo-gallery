"""Read-only replay. Only the public GET is allowed. No accounts or submissions."""
from widths import *
from urllib.parse import unquote,urlparse
import subprocess
from lxml import html
urls=html.fromstring(P('fresh/new-top.html').read_text()).xpath('//a[contains(@class,"record-star-permalink")]/@href')
assert len(urls)==3 and all(u.startswith('https://exsudoporus-ruber.hatenablog.jp/entry/') for u in urls)
cmd=['curl','-fsS','--max-time','20','--retry','1','-G','https://s.hatena.ne.jp/entry.json']
for url in urls:cmd+=['--data-urlencode','uri='+url]
payload=json.loads(subprocess.check_output(cmd))
entries={e['uri']:e for e in payload['entries']}
assert set(entries)==set(urls)
def count(e):return sum(s.get('count',1) for c in [e]+e.get('colored_stars',[]) for s in c['stars'])
stats={'totals':[count(entries[u]) for u in urls]}
print(stats,flush=True)
with sync_playwright() as pw:
 b=browser(pw);p=start(b)
 def replay(r):
  u=urlparse(r.request.url);x=unquote(u.path)
  if u.hostname=="s.hatena.ne.jp" and x=="/js/widget/add_star_iframe.html":return r.fulfill(path="widget.html")
  if u.hostname=="s.hatena.ne.jp" and x.startswith("/js/widget/add_star.") and x.endswith((".js",".css")) and P(P(x).name).exists():return r.fulfill(path=P(x).name)
  if u.hostname=="s.hatena.ne.jp":print(r.request.method,x,flush=True)
  if r.request.method!='GET':return r.abort()
  if u.hostname=='s.hatena.ne.jp' and x in ('/entry.json','/entries.json'):
   return r.fulfill(json={'entries':list(entries.values())},headers={'Access-Control-Allow-Origin':'https://charchan123.github.io','Access-Control-Allow-Credentials':'true'})
  if u.hostname=='s.hatena.ne.jp' and x=='/js/HatenaStar.js':return r.fulfill(path='HatenaStar.js')
  if u.hostname=='s.hatena.ne.jp' and x=='/js/widget/star.js':return r.fulfill(path='star.js')
  if u.hostname=='charchan123.github.io' and x.startswith('/hatena-photo-gallery/'):
   f=P('fresh')/x.split('/hatena-photo-gallery/')[1]
   if f.is_file():return r.fulfill(path=f)
  if u.hostname=='cdn-ak.f.st-hatena.com':
   f=P('photos')/(P(x).stem+'.webp')
   if f.exists():return r.fulfill(path=f)
  return r.abort()
 p.route('**/*',replay)
 p.goto('https://charchan123.github.io/hatena-photo-gallery/new-top.html')
 for w in [1366,390,320,360,412,768,1024,1920]:
  p.set_viewport_size(dict(width=w,height=945));p.wait_for_timeout(1300)
  stats[w]=p.eval_on_selector_all('.record-preview-row',"""a=>a.map(e=>{let s=e.querySelector('.record-stars');return [s.dataset.total||null,s.querySelector('.record-stars-native').hasAttribute('data-ready'),Math.abs(s.getBoundingClientRect().bottom-e.querySelector('.record-preview-thumb').getBoundingClientRect().bottom),e.scrollWidth-e.clientWidth,document.documentElement.scrollWidth-innerWidth]})""")
 b.close()
print(stats,errors)
P('star.json').write_text(json.dumps(stats,indent=1))
