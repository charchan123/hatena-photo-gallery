"""Android-like UA, viewport and touch only. Not Android OS or WebAPK emulation."""
from pathlib import Path
import os,subprocess,tempfile,time,urllib.request
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
SHOTS=Path(os.getenv('SCREEN_DIR',str(ROOT/'screens')));SHOTS.mkdir(exist_ok=True,parents=True)
URL='http://127.0.0.1:8641/kinoko-pwa/'
chrome=os.environ.get('CHROMIUM') or None
server=None
def start():
 global server
 server=subprocess.Popen(['node','serve-pwa.mjs'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 for i in range(50):
  try:
   urllib.request.urlopen(URL,timeout=.2).close();return
  except OSError:time.sleep(.1)
 raise AssertionError('server')
def stop():
 global server
 if server:server.terminate();server.wait(timeout=5);server=None
def wait_ready(page):
 for _ in range(120):
  if page.evaluate("document.querySelector('#pwaBadge')?.dataset.ready==='true'"):return
  page.wait_for_timeout(150)
 raise AssertionError('offline readiness timed out')
try:
 with sync_playwright() as p,tempfile.TemporaryDirectory() as d:
  for osversion,tag,w,h,browser in [('11','AQUOS-like',360,800,'Chrome'),('16','OPPO-like',390,844,'Edge')]:
   ua=f'Mozilla/5.0 (Linux; Android {osversion}; Test Device) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Mobile Safari/537.36'+(' EdgA/151.0.0.0' if browser=='Edge' else '')
   profile=Path(d)/osversion
   def launch():
    c=p.chromium.launch_persistent_context(str(profile),executable_path=chrome,headless=True,args=['--no-sandbox','--disable-background-networking'],user_agent=ua,is_mobile=True,has_touch=True,device_scale_factor=2,viewport={'width':w,'height':h},locale='ja-JP')
    c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(URL) else r.abort())
    # Real device location API is explicitly replaced by a rejecting stub.
    c.add_init_script("Object.defineProperty(navigator,'geolocation',{value:{watchPosition(){throw Error('disabled in tests')},clearWatch(){}}})")
    return c
   start();c=launch();t=c.pages[0];t.goto(URL);wait_ready(t)
   for width,height in [(w,h),(h,w)]:
    t.set_viewport_size({'width':width,'height':height});t.wait_for_timeout(120)
    assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert t.evaluate('heights.getBoundingClientRect().right<review.getBoundingClientRect().left')
   t.set_viewport_size({'width':w,'height':h});t.on('dialog',lambda d:d.accept())
   t.locator('#mapManagerOpen').tap();t.locator('#mPlanTab').tap()
   t.select_option('#mSource','file');t.set_input_files('#mFile',str(ROOT/'fuji-terrain-demo.kmap'))
   for _ in range(100):
    if '富士山' in t.locator('#mSourceInfo').inner_text():break
    t.wait_for_timeout(100)
   t.check('#mRights')
   t.evaluate("mRadius.value=300;mRadius.dispatchEvent(new Event('input'))")
   t.select_option('#mMin','15');t.select_option('#mMax','16')
   for _ in range(80):
    if not t.locator('#mSave').is_disabled():break
    t.wait_for_timeout(150)
   t.locator('#mSave').tap()
   for _ in range(100):
    if t.evaluate("MapStore.list().then(r=>r[0]?.active?.status==='complete')"):break
    t.wait_for_timeout(150)
   t.get_by_role('button',name='探索で使う',exact=True).tap()
   for _ in range(100):
    if t.evaluate("!mapManager.open && MapRender.stats().decoded>0"):break
    t.wait_for_timeout(100)
   assert t.evaluate("MapStore.pref('selected').then(v=>!!v)") and t.evaluate("MapRender.stats().decoded>0"),t.evaluate("[mapStatus.textContent,MapRender.stats(),cam]")
   c.close();stop();c=launch();c.set_offline(True);t=c.pages[0];t.goto(URL);wait_ready(t)
   for _ in range(100):
    if t.evaluate("MapRender.stats().decoded>0"):break
    t.wait_for_timeout(100)
   assert t.evaluate("MapRender.stats().decoded>0"),t.evaluate("[mapStatus.textContent,MapRender.stats(),cam]")
   t.locator('#toggle').tap();assert t.evaluate("phase==='running'&&!live")
   t.locator('#north').tap();assert t.evaluate("headUp&&MapRender.stats().decoded<=24")
   t.screenshot(path=SHOTS/f'gps59421-{tag}.jpg',quality=85)
   c.close()
   print(f'PASS Android {osversion} {browser}-like UA/touch/portrait/landscape / offline real terrain + fresh Chromium context (not Android OS/browser)')
finally:stop()
