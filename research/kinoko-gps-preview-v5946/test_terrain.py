"""Real public DEM-derived map + mock/synthetic GPS only. No outside requests.
Requires Chromium, Node, Playwright, Pillow; optional --dem validates source samples.
"""
import argparse, hashlib, io, json, math, os, pathlib, struct, subprocess, tempfile, time, urllib.request
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent;URL='http://127.0.0.1:8641/kinoko-pwa/'
SHOTS=pathlib.Path(os.getenv('SCREEN_DIR',str(ROOT/'screens')));SHOTS.mkdir(parents=True,exist_ok=True)
pack=ROOT/'fuji-terrain-demo.kmap'
raw=pack.read_bytes();n=struct.unpack_from('<I',raw,8)[0];h=json.loads(raw[12:12+n])
assert h['kind']=='local' and h['demoRadius']==1000 and len(h['tiles'])==119
lat,lon=h['demoAnchor'];u=(lon+180)/360;v=(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2
for tile in h['tiles']:
    b=raw[12+n+tile['offset']:12+n+tile['offset']+tile['length']]
    assert hashlib.sha256(b).hexdigest()==tile['sha256']
    with Image.open(io.BytesIO(b)) as im:
        im.load();assert im.size==(256,256) and im.format=='JPEG'
        assert len(im.getcolors(66000))>30
for z in range(14,18):assert any(e['z']==z and e['x']==int(u*2**z) and e['y']==int(v*2**z) for e in h['tiles'])
print('PASS public DEM package: 119 JPEG decode + SHA256 + center tile at z14–17',flush=True)
ap=argparse.ArgumentParser();ap.add_argument('--dem');a=ap.parse_args()
if a.dem:
    import importlib.util, numpy as np
    spec=importlib.util.spec_from_file_location('build_terrain',ROOT/'build-terrain.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    d=m.DEM(a.dem);s=float(d.sample(np.array(lat),np.array(lon)))
    assert 3600<s<3800, s
    i,j=np.unravel_index(np.nanargmax(d.a),d.a.shape);peak=(d.north-(i+.5)*d.dy,d.west+(j+.5)*d.dx)
    assert abs(peak[0]-lat)<.01 and abs(peak[1]-lon)<.01 and 3700<d.a[i,j]<3800
    print('PASS real DEM georeferencing / summit location and sampled elevation plausibility (not field survey)',flush=True)

errors=[];external=[];server=None
def start():
    global server
    server=subprocess.Popen(['node','serve-pwa.mjs'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for _ in range(80):
        if server.poll()!=None:raise AssertionError('server')
        try:
            with urllib.request.urlopen(URL,timeout=.2) as r:
                if r.status==200:return
        except OSError:time.sleep(.1)
    raise AssertionError('server')
def stop():
    global server
    if server:server.terminate();server.wait(timeout=5);server=None
def ctx(p,profile):
    c=p.chromium.launch_persistent_context(str(profile),headless=True,executable_path=os.getenv('CHROMIUM') or None,args=['--no-sandbox','--disable-background-networking'],viewport={'width':390,'height':844},has_touch=True,locale='ja-JP')
    c.add_init_script("""window.watches=[];window.clears=[];
    Object.defineProperty(navigator,'geolocation',{value:{watchPosition(a,b){watches.push({a,b});return watches.length-1},clearWatch(i){clears.push(i)}}});
    window.emit=(lat,lon)=>watches.at(-1).a({timestamp:Date.now(),coords:{latitude:lat,longitude:lon,accuracy:6,altitude:803,altitudeAccuracy:4,heading:90,speed:1.4}});""")
    c.on('request',lambda r:external.append('outside request') if not r.url.startswith(URL) else None)
    c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(URL) else r.abort())
    def init(t):
      t.on('pageerror',lambda e:errors.append(str(e)));t.on('dialog',lambda d:d.accept())
    for t in c.pages:init(t)
    c.on('page',init)
    return c
def wait(t,e,ms=20000):
    end=time.monotonic()+ms/1000
    while time.monotonic()<end:
        if t.evaluate(e):return
        t.wait_for_timeout(100)
    raise AssertionError("timeout: "+e+" : "+str(t.evaluate("[pwaBadge.textContent,mNotice.textContent,mapStatus.textContent,phase]")))
def check(t,e):assert t.evaluate(e),e
def tap(t,id):
 if id=='journal' and t.locator('#journal').is_hidden():
  if t.locator('#graphClose').is_visible():t.locator('#graphClose').click()
  else:t.locator('#handle').click()
 t.locator('#'+id).click(timeout=7000)
 if id=='sim' and t.locator('#drawer').is_visible():t.locator('#settingsOpen').click()
def shot(t,n):t.screenshot(path=SHOTS/(n+'.jpg'),quality=90)
def ready(t):wait(t,"pwaBadge.dataset.ready==='true'");check(t,"!!navigator.serviceWorker.controller && watches.length===0")
def manager(t):tap(t,'mapManagerOpen')
def button(t,n):t.locator('.m-region').first.get_by_role('button',name=n,exact=True).click()
try:
 with tempfile.TemporaryDirectory() as tmp,sync_playwright() as p:
    start();c=ctx(p,tmp);t=c.pages[0];t.goto(URL);ready(t)
    stop();c.set_offline(True);manager(t);tap(t,'mPlanTab');t.select_option('#mSource','file');t.set_input_files('#mFile',str(pack))
    wait(t,"mSourceInfo.textContent.includes('富士山')");check(t,'mSave.disabled')
    t.check('#mRights');wait(t,'!mSave.disabled');assert '119枚' in t.locator('#mEstimate').inner_text()
    shot(t,'gps59421-prepare');t.locator('#mSave').scroll_into_view_if_needed();shot(t,'gps59421-estimate');tap(t,'mSave')
    wait(t,"MapStore.list().then(r=>r.length===1&&r[0].active?.status==='complete'&&!r[0].job)",60000)
    wait(t,'!kinokoMapBusy');shot(t,'gps59421-saved');button(t,'整合性確認');wait(t,'!kinokoMapBusy')
    button(t,'探索で使う');wait(t,"MapRender.stats().decoded>0 && mapStatus.textContent.includes('実地形＋合成GPS')")
    o=t.evaluate('MapRender.demoOrigin()');assert abs(o['u']-u)<1e-13 and abs(o['v']-v)<1e-13
    for dx,dy in [(0,0),(100,-80),(-120,90)]:
        actual=t.evaluate('([x,y])=>MapRender.normalPoint(false,{x,y})',[dx,dy]);scale=2*math.pi*6371008.8*math.cos(math.radians(lat))
        assert abs(actual[0]-(u+dx/scale))<1e-13 and abs(actual[1]-(v+dy/scale))<1e-13
    t.evaluate('clearInterval(timer);begin();advance(485)');tap(t,'pinAdd');t.fill('#mushroom','まつたけ');t.fill('#memo','合成テストのみ');tap(t,'writePin');tap(t,'pinDetail [data-close]')
    tap(t,'fit');wait(t,'MapRender.stats().decoded>0');shot(t,'gps59421-mobile-north')
    tap(t,'north');t.wait_for_timeout(900);check(t,'headUp&&pins.length===1&&segments[0].length>1');wait(t,'MapRender.stats().decoded>0');shot(t,'gps59421-mobile-heading')
    # Independent map-origin + route coordinate transform under rotation, plus actual drawing resources.
    check(t,"(()=>{const p=fix,o=MapRender.demoOrigin(),[u,v]=MapRender.normalPoint(false,p);const x=(u-o.u)*o.size,y=(v-o.v)*o.size;const [a,b]=projection(x,y),[c,d]=projection(p.x,p.y);return Math.hypot(a-c,b-d)<.001})()")
    tap(t,'in');tap(t,'out');tap(t,'center');wait(t,'MapRender.stats().decoded>0')
    for w,hh,name in [(1280,800,'pc'),(844,390,'landscape'),(320,568,'small')]:
      t.set_viewport_size({'width':w,'height':hh});t.wait_for_timeout(250);tap(t,'fit');wait(t,'MapRender.stats().decoded>0')
      check(t,'document.documentElement.scrollWidth<=innerWidth&&MapRender.stats().decoded<=24&&MapRender.stats().pending<=3');shot(t,'gps59421-'+name)
    t.set_viewport_size({'width':390,'height':844});tap(t,'heights');check(t,'sheet.dataset.level==="2"');tap(t,'handle');tap(t,'review');check(t,'detail.open');tap(t,'dismiss')
    t.evaluate('fix={...fix,x:5500,y:5500};render()');wait(t,"mapStatus.textContent.includes('保存範囲外')")
    shot(t,'gps59421-outside');tap(t,'end');tap(t,'ok');tap(t,'sim');tap(t,'reset');tap(t,'ok')
    saved=t.evaluate('MapStore.list()');c.close()
    c=ctx(p,tmp);c.set_offline(True);t=c.pages[0];t.goto(URL);ready(t);wait(t,'MapRender.stats().decoded>0')
    assert t.evaluate('MapStore.list()')==saved;shot(t,'gps59421-restart')
    print('PASS real terrain import while server OFF, storage/credit, synthetic geometry/route/pin, rotation, zoom, 4 layouts, bounds, graph/return, full offline restart',flush=True)
    # Only stub coordinates: same map in real-mode path. No device permission or actual GPS API.
    before=t.evaluate('JSON.stringify(localStorage)');tap(t,'sim');t.select_option('#choice','live');tap(t,'apply');check(t,'watches.length===0')
    tap(t,'toggle');check(t,'watches.length===0');tap(t,'ok');check(t,'watches.length===1')
    t.evaluate('([lat,lon])=>emit(lat,lon)',[lat,lon]);wait(t,'live&&fix&&start&&MapRender.stats().decoded>0')
    assert t.evaluate('Math.abs(origin.u-'+str(u)+')<1e-12&&Math.abs(origin.v-'+str(v)+')<1e-12')
    # offset in independent lat/lon; map marker shares projected origin
    t.wait_for_timeout(300);t.evaluate('([lat,lon])=>emit(lat,lon)',[lat+0.00002,lon+0.00002])
    check(t,"(()=>{const [u,v]=MapStore.merc(fix.lat,fix.lon);return Math.hypot((u-origin.u)*origin.size-fix.x,(v-origin.v)*origin.size-fix.y)<.001})()")
    tap(t,'end');tap(t,'ok');tap(t,'journal');check(t,'archive.hidden');tap(t,'book [data-close]');tap(t,'sim');tap(t,'reset');tap(t,'ok')
    assert t.evaluate('MapStore.list()')==saved and t.evaluate('JSON.stringify(localStorage)')==before
    print('PASS same real terrain / mocked Geolocation coordinate alignment, explicit consent, zero real-history persistence',flush=True)
    c.close();assert not errors,errors;assert not external,external
    print('PASS no JS errors or external network requests',flush=True)
finally:stop()
