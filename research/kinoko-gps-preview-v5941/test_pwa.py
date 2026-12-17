"""Desktop Chromium only; all positions are fictional/mock, never device GPS.
Run: python test_pwa.py [CHROMIUM env optional]. Requires playwright and Chromium.
No external network is needed. Tests dedicated loopback port 8641.
"""
import os, json, tempfile, shutil, subprocess, time, urllib.request, urllib.error, pathlib, threading, http.server
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent
URL='http://127.0.0.1:8641/kinoko-pwa/'
SHOTS=ROOT/'screens'
SHOTS.mkdir(exist_ok=True)
BROWSER=os.environ.get('CHROMIUM') or None
errors=[]
external=[]
server=None
def call(*args, cwd=ROOT):
    subprocess.run(args,cwd=cwd,check=True,stdout=subprocess.DEVNULL)
def start(folder=ROOT):
    global server
    server=subprocess.Popen(['node','serve-pwa.mjs'],cwd=folder,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for _ in range(60):
        if server.poll() is not None: raise AssertionError('server start failed')
        try:
            with urllib.request.urlopen(URL,timeout=.25) as x:
                if x.status==200:return
        except OSError:time.sleep(.1)
    raise AssertionError('server did not respond')
def stop():
    global server
    if server:
        server.terminate();server.wait(timeout=4);server=None
def fail_server():
    # Serve deliberately corrupt one asset while retaining valid test-update SW.
    old=ROOT
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_GET(self):
            name=self.path.removeprefix('/kinoko-pwa/')
            if not name:name='index.html'
            if name not in {'index.html','pwa.css','pwa.js','manifest.webmanifest','icon-192.png','icon-512.png','icon-maskable.png','sw.js'}:
                self.send_error(404);return
            data=b'broken' if name=='pwa.css' else (variant/name).read_bytes()
            self.send_response(200);self.send_header('Content-Type','text/javascript' if name.endswith('.js') else 'application/octet-stream')
            self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',8641),Handler)
    thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
    return srv
def context(p,profile):
    c=p.chromium.launch_persistent_context(str(profile),headless=True,executable_path=BROWSER,
        args=['--no-sandbox','--disable-background-networking'],viewport={'width':390,'height':844},has_touch=True,locale='ja-JP')
    c.add_init_script("""window.watches=[];window.clears=[];
    Object.defineProperty(navigator,'geolocation',{value:{
      watchPosition(a,b){watches.push({a,b});return watches.length-1},clearWatch(i){clears.push(i)}}});
    window.emit=(dx=0,dy=0,a=6,h=803)=>watches.at(-1).a({timestamp:Date.now(),
       coords:{latitude:0.25+dy/111195,longitude:0.25+dx/111195,accuracy:a,altitude:h,altitudeAccuracy:4}});""")
    c.on('request',lambda r: external.append('unexpected external request') if not r.url.startswith(URL) else None)
    c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(URL) else r.abort())
    def watch(q):q.on('pageerror',lambda e:errors.append(str(e)))
    for q in c.pages:watch(q)
    c.on('page',watch)
    return c
def wait(t,expr,timeout=10000):
    deadline=time.monotonic()+timeout/1000
    while time.monotonic()<deadline:
        if t.evaluate(expr):return
        t.wait_for_timeout(150)
    raise AssertionError('timeout: '+expr+'; '+t.locator('#pwaBadge').inner_text()+'; '+t.locator('#pwaMessage').inner_text()+'; '+t.locator('#pwaUpdateText').inner_text())
def assert_true(t,expr):assert t.evaluate(expr),expr
def ready(t):
    wait(t,"document.querySelector('#pwaBadge')?.dataset.ready==='true'",timeout=20000)
    assert_true(t,'!!navigator.serviceWorker.controller')
def tap(t,id):t.locator('#'+id).click()
def pwa(t):tap(t,'pwaOpen');t.wait_for_timeout(500)
def reset(t):tap(t,'sim');tap(t,'reset');tap(t,'ok')
def screenshot(t,name):t.screenshot(path=SHOTS/(name+'.jpg'),quality=87)
def layout(t):
    assert_true(t,'document.documentElement.scrollWidth<=innerWidth')
    assert_true(t,'heights.getBoundingClientRect().right<review.getBoundingClientRect().left')
    assert_true(t,"Array.from(document.querySelectorAll('main button')).filter(b=>b.offsetWidth).every(b=>b.offsetHeight>=44&&b.offsetWidth>=44)")
def updatecheck(t):tap(t,'pwaUpdate');wait(t,"!document.querySelector('#pwaUpdate').disabled",timeout=20000)
try:
  with tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
    tmp=pathlib.Path(temp);profile=tmp/'profile';variant=tmp/'variant';shutil.copytree(ROOT,variant,ignore=shutil.ignore_patterns('screens','*.zip','__pycache__'))
    start();c=context(p,profile);t=c.pages[0];t.goto(URL);ready(t)
    assert_true(t,"location.origin==='http://127.0.0.1:8641' && isSecureContext")
    manifest=json.loads((ROOT/'manifest.webmanifest').read_text())
    assert manifest['display']=='standalone' and manifest['scope']=='/kinoko-pwa/' and manifest['start_url']==manifest['id']
    try:
      session=c.new_cdp_session(t);m=session.send('Page.getAppManifest');print('MANIFEST',m.get('url'),len(m.get('errors',[])))
      assert not m.get('errors')
      print('INSTALLABILITY (desktop CDP):',session.send('Page.getInstallabilityErrors'))
    except Exception as e: print('CDP availability:',type(e).__name__)
    assert_true(t,"caches.keys().then(keys=>keys.filter(k=>k.startsWith('kinoko-p5941-shell-')).length===1)")
    assert_true(t,"caches.open('unrelated-test-cache').then(()=>true)")
    for w,h in [(320,568),(390,844),(768,1024),(1280,800),(844,390),(568,320)]:
      t.set_viewport_size({'width':w,'height':h});t.wait_for_timeout(150);layout(t)
      if w in (390,1280,844):screenshot(t,{390:'gps5941-mobile',1280:'gps5941-pc',844:'gps5941-landscape'}[w])
    t.set_viewport_size({'width':390,'height':844});pwa(t);screenshot(t,'gps5941-offline-ready');tap(t,'pwaClose')
    # Server genuinely stopped, browser contexts restarted using same profile.
    stop()
    try: urllib.request.urlopen(URL,timeout=.5);raise AssertionError('server still running')
    except OSError:pass
    c.set_offline(True);t.reload();ready(t)
    tap(t,'toggle');t.wait_for_timeout(350);assert_true(t,"phase==='running' && watches.length===0 && segments.length>0")
    pwa(t);assert_true(t,"pwaUpdate.disabled");tap(t,'pwaClose')
    tap(t,'toggle');assert_true(t,"phase==='paused'");pwa(t);assert_true(t,'pwaUpdate.disabled');tap(t,'pwaClose')
    tap(t,'toggle');tap(t,'end');tap(t,'ok');assert_true(t,"phase==='done'")
    pwa(t);assert_true(t,'pwaUpdate.disabled');tap(t,'pwaClose')
    c.close()
    c=context(p,profile);c.set_offline(True);t=c.pages[0];t.goto(URL);ready(t)
    print('PASS server stopped / offline reload / full Chromium context restart / app shell integrity')
    # Offline demo controls, heading, pin, graph, return and synthetic history.
    t.evaluate('clearInterval(timer);reset();begin();advance(485)')
    tap(t,'north');assert_true(t,'headUp');tap(t,'pinAdd');t.fill('#mushroom','まつたけ');t.fill('#memo','合成のみ');tap(t,'writePin');assert_true(t,'pins.length===1');tap(t,'pinDetail [data-close]')
    tap(t,'heights');assert_true(t,'detail.open');tap(t,'dismiss');tap(t,'review');assert_true(t,'detail.open');tap(t,'dismiss')
    tap(t,'end');tap(t,'ok');tap(t,'journal');tap(t,'archive');assert_true(t,'readHistory().length===1');tap(t,'book [data-close]');reset(t)
    # Simulated real GPS is inert before explicit consent; choose map but hard-stop requests.
    before_storage=t.evaluate('JSON.stringify(localStorage)');tap(t,'sim');t.select_option('#choice','live');t.check('#allowMap');tap(t,'apply');assert_true(t,'watches.length===0')
    tap(t,'toggle');assert_true(t,'watches.length===0');tap(t,'ok');assert_true(t,'watches.length===1')
    t.evaluate('emit()');t.wait_for_timeout(20);t.evaluate('emit(4,5)');assert_true(t,'live&&fix&&fix.alt===803&&start&&visibleTiles.length===0&&!permitted()')
    tap(t,'toggle');assert_true(t,'clears.length===1');tap(t,'toggle');tap(t,'ok');assert_true(t,'watches.length===2')
    t.evaluate('emit(6,7)');tap(t,'end');tap(t,'ok');tap(t,'journal');assert_true(t,'archive.hidden')
    assert t.evaluate('JSON.stringify(localStorage)')==before_storage
    tap(t,'book [data-close]');reset(t)
    print('PASS synthetic regression / mock explicit GPS permission / pause-resume / no real persistence or external tile')
    # Cache deletion and offline fail-closed recovery; same release repairs.
    assert_true(t,"caches.keys().then(async ks=>{let k=ks.find(v=>v.startsWith('kinoko-p5941-shell-'));return (await caches.open(k)).delete(location.origin+'/kinoko-pwa/pwa.css')})")
    t.reload();assert '起動準備不足' in t.title()
    start();c.set_offline(False);t.reload();ready(t)
    print('PASS missing file: offline recovery page, exact-release online repair')
    # Corrupt update is rejected, old shell stays (fresh update fixture; no GitHub effects).
    call('node','build-release.mjs','TEST UPDATE BAD','模擬更新不良',cwd=variant)
    stop();srv=fail_server();pwa(t);updatecheck(t);t.wait_for_timeout(1000)
    assert_true(t,"navigator.serviceWorker.getRegistration().then(r=>!r.waiting)")
    assert_true(t,"document.querySelector('#pwaBadge').dataset.ready==='true'")
    srv.shutdown();srv.server_close()
    print('PASS corrupted update rejected; old shell still valid')
    # Valid update, two windows guard, then explicit switch and restart.
    call('node','build-release.mjs','TEST UPDATE GOOD','模擬更新成功',cwd=variant)
    start(variant);updatecheck(t)
    wait(t,"navigator.serviceWorker.getRegistration().then(r=>!!r.waiting)",timeout=20000)
    wait(t,"!pwaApply.hidden&&!pwaApply.disabled")
    second=c.new_page();second.goto(URL);ready(second)
    tap(t,'pwaApply');wait(t,"pwaUpdateText.textContent.includes('ほかのアプリ画面')")
    second.close();tap(t,'pwaApply')
    wait(t,"!pwaReload.hidden&&!pwaReload.disabled",timeout=20000)
    assert_true(t,"phase==='ready' && pwaDialog.open")
    screenshot(t,'gps5941-update-ready')
    tap(t,'pwaReload');ready(t)
    assert_true(t,"caches.keys().then(keys=>keys.includes('unrelated-test-cache')&&keys.filter(k=>k.startsWith('kinoko-p5941-shell-')).length===1)")
    assert_true(t,"readHistory().length===1")
    stop();c.set_offline(True);t.reload();ready(t);c.close()
    print('PASS explicit update / other window protected / no forced reload / old cache cleanup / history preserved')
    assert not external,external
    assert not errors,errors
    print('PASS no unexpected network requests / JS errors / 6 layouts')
finally:stop()
