"""4.6.2 viewport regression. Synthetic only. No OS/phone claims.
Mobile emulation, standalone-sized surface and explicit visual viewport mismatch.
"""
from test_preview46 import *
import math
# (w,h, visible-height deduction, safe top/bottom/left/right, text adjustment)
CASES=[
 ('oppo-bars',393,852,78,(0,0,0,0),100),
 ('oppo-safe-text',393,852,78,(6,24,0,0),135),
 ('aquos',360,640,48,(0,16,0,0),120),
 ('narrow',320,568,0,(0,16,0,0),130),
 ('keyboard-sized',390,680,330,(0,12,0,0),125),
 ('landscape',844,390,0,(0,12,24,24),120),
 ('short-landscape',568,320,24,(0,12,0,0),125),
 ('tablet',768,1024,0,(10,12,0,0),100),
 ('desktop',1280,800,0,(0,0,0,0),100),
]
def mobile(p,path):
 c=p.chromium.launch_persistent_context(str(path),headless=True,executable_path=os.getenv('CHROMIUM') or None,
  args=['--no-sandbox','--disable-background-networking'],viewport={'width':393,'height':852},
  is_mobile=True,has_touch=True,device_scale_factor=1.75,locale='ja-JP',user_agent=UA16)
 c.add_init_script("""Object.defineProperty(navigator,'geolocation',{value:{watchPosition(){throw Error('actual GPS prohibited')},clearWatch(){}}});
  window.testInset=0;const h=Object.getOwnPropertyDescriptor(VisualViewport.prototype,'height').get;
  Object.defineProperty(visualViewport,'height',{configurable:true,get(){return h.call(this)-testInset}});
  """)
 for t in c.pages:
  t.on('pageerror',lambda e:errors.append(str(e)))
  t.on('dialog',lambda d:d.accept())
 c.on('request',lambda r:external.append('unexpected request') if not r.url.startswith(URL) else None)
 c.route('**/*',lambda route:route.continue_() if route.request.url.startswith(URL) else route.abort())
 return c
def case(t,cdp,c):
 name,w,h,delta,insets,textsize=c
 t.set_viewport_size({'width':w,'height':h})
 cdp.send('Emulation.setSafeAreaInsetsOverride',{'insets':dict(zip(['top','bottom','left','right'],insets))})
 t.evaluate("""([delta,scale])=>{testInset=delta;document.documentElement.style.webkitTextSizeAdjust=scale+'%';visualViewport.dispatchEvent(new Event('resize'))}""",[delta,textsize])
 t.wait_for_timeout(180)
def geom(t,id):
 return t.evaluate("""id=>{
  const e=document.getElementById(id),q=e.getBoundingClientRect(),v=visualViewport;
  const points=[[q.left+4,q.top+4],[q.right-4,q.top+4],[q.left+4,q.bottom-4],[q.right-4,q.bottom-4],[q.left+q.width/2,q.top+q.height/2]];
  const visible=!!e.getClientRects().length&&q.width>=32&&q.height>=32&&q.top>=v.offsetTop-.5&&q.left>=v.offsetLeft-.5&&q.bottom<=v.offsetTop+v.height+.5&&q.right<=v.offsetLeft+v.width+.5;
  const hits=points.map(([x,y])=>{const hit=document.elementFromPoint(x,y);return hit===e||e.contains(hit)});
  return {visible,hits,rect:[q.left,q.top,q.right,q.bottom],visual:[v.width,v.height],enabled:!e.disabled,scroll:document.scrollingElement.scrollTop};
 }""",id)
def bounded(t,*ids):
 for id in ids:
  r=geom(t,id)
  assert r['visible'] and all(r['hits']) and r['enabled'] and r['scroll']==0,(id,r,t.evaluate('[phase,sheet.dataset.level]'))
def press(t,id):
 bounded(t,id)
 r=geom(t,id)['rect'];t.touchscreen.tap((r[0]+r[2])/2,(r[1]+r[3])/2)
 t.wait_for_timeout(70)
 if id=='toggle' and t.locator('#rescue').is_visible():tap(t,'rescueSkip')
def screenshot(t,name):
 # Crop to the visual viewport when the OS-inset discrepancy is injected.
 t.screenshot(path=SHOTS/(name+'.png'),clip={'x':0,'y':0,'width':t.viewport_size['width'],'height':int(t.evaluate('visualViewport.height'))},scale='css')
def level(t,l):
 t.evaluate('FieldUI.show('+str(l)+')');t.wait_for_timeout(90)
def fix_tests(p,tmp,base):
 start(base);c=mobile(p,tmp/'base');t=c.pages[0];cdp=c.new_cdp_session(t)
 t.goto(URL);ready(t);case(t,cdp,CASES[0])
 r=geom(t,'toggle');assert r['visible'],r
 screenshot(t,'00-461-ready')
 print('PASS 4.6.1 baseline visible under simulated visual-height mismatch',r,flush=True)
 c.close();stop()
 start();c=mobile(p,tmp/'fix');t=c.pages[0];cdp=c.new_cdp_session(t);t.goto(URL);ready(t)
 # The shell layout is display-mode independent. Chrome headless does not
 # install Android web apps; the emulated no-toolbar mobile surface, real
 # safe-area env overrides and mismatched visual viewport exercise the risk.
 print('Browser display mode:',t.evaluate("matchMedia('(display-mode: standalone)').matches?'standalone':'browser (standalone geometry simulated)'"),flush=True)
 for k,cse in enumerate(CASES):
  case(t,cdp,cse)
  for l in [0,1,2]:
   level(t,l);bounded(t,'toggle','historyMain')
  level(t,0)
  if k==0:screenshot(t,'01-oppo-ready')
  press(t,'toggle');check(t,"phase==='running'")
  t.evaluate('clearInterval(timer);advance(120)')
  keys=('toggle','pinAdd','end')
  for l in [0,1,2]:
   level(t,l);bounded(t,*keys)
  if k==0:screenshot(t,'02-oppo-running-graph')
  if k in [1,2,3,4,5,6]:screenshot(t,cse[0]+'-running')
  press(t,'pinAdd');check(t,'editor.open')
  t.fill('#mushroom','シイタケ');t.fill('#memo','合成試験のみ')
  tap(t,'writePin');tap(t,'pinDetail [data-close]');check(t,'pins.length===1')
  press(t,'toggle');check(t,"phase==='paused'")
  for l in [0,1,2]:
   level(t,l);bounded(t,*keys)
  if k==0:screenshot(t,'03-oppo-paused')
  # Paused discovery opens guidance; no invented position or auto-resume.
  press(t,'pinAdd');check(t,"phase==='paused'&&!editor.open&&pins.length===1")
  press(t,'toggle');check(t,"phase==='running'")
  t.evaluate('advance(40)')
  press(t,'end');check(t,'document.getElementById("confirm").open')
  tap(t,'ok');check(t,"phase==='done'")
  for l in [0,1,2]:
   level(t,l);bounded(t,'toggle','saveMain','historyMain')
  # Save one disposable record and check replay below; later state cycles reset.
  if k==0:
   level(t,0);direct_save(t,new=True);check(t,"phase==='ready'")
  else:reset(t)
  report(cse[0]+' start/running/paused/ended × 3 levels, real taps and observation')
 # Reopen stored record at ordinary size, then resize without closing it.
 case(t,cdp,CASES[0]);unlock(t);select(t)
 for k,cse in enumerate(CASES):
  case(t,cdp,cse)
  for l in [0,1,2]:
   level(t,l);bounded(t,'replayPlay','replayFirst','replayLast','replaySeek','replaySpeed','backExplore','replayHistory','replayLock')
  press(t,'replayFirst');check(t,'elapsed===0')
  press(t,'replayPlay');t.wait_for_timeout(260);check(t,"elapsed>0")
  press(t,'replayPlay')
  r=geom(t,'replaySeek')['rect'];t.touchscreen.tap(r[0]+(r[2]-r[0])*.6,(r[1]+r[3])/2);t.wait_for_timeout(80)
  check(t,'elapsed>0&&elapsed<restoredRecord.elapsed')
  press(t,'replayLast');check(t,'elapsed===restoredRecord.elapsed')
  press(t,'replayFirst')
  if k in [0,3,5,6]:screenshot(t,cse[0]+'-replay')
  report(cse[0]+' replay × 3 levels, play/pause/seek/first/last')
 # Browser panel expansion via touch and header menu width.
 case(t,cdp,CASES[0]);tap(t,'replayLock');check(t,'!restoredRecord')
 press(t,'handle');check(t,"sheet.dataset.level==='1'");bounded(t,'toggle')
 press(t,'handle');check(t,"sheet.dataset.level==='0'");bounded(t,'toggle')
 t.evaluate("testInset=0;visualViewport.dispatchEvent(new Event('resize'))");t.wait_for_timeout(100);bounded(t,'toggle')
 t.evaluate("testInset=78;visualViewport.dispatchEvent(new Event('resize'))");t.wait_for_timeout(100);bounded(t,'toggle')
 assert not errors and not external,(errors,external)
 c.close();stop()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--baseline',type=pathlib.Path,required=True);args=a.parse_args()
 try:
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:fix_tests(p,pathlib.Path(d),args.baseline.resolve())
 finally:stop()
