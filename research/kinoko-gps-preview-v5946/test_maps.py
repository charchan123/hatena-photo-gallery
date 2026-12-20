"""Offline map regression: all tiles, positions and observations are synthetic.
Run: python test_maps.py [--baseline 4.3_DIRECTORY] ; requires Node, Playwright, Pillow, Chromium.
CHROMIUM may specify browser executable; SCREEN_DIR may specify image output.
No user location, map provider, photos or position logs are accessed.
"""
import argparse, hashlib, io, json, os, pathlib, shutil, sqlite3, struct, subprocess, tempfile, time, urllib.request
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent
URL='http://127.0.0.1:8641/kinoko-pwa/'
SHOTS=pathlib.Path(os.getenv('SCREEN_DIR',str(ROOT/'screens')))
SHOTS.mkdir(exist_ok=True,parents=True)
args=argparse.ArgumentParser();args.add_argument('--baseline',type=pathlib.Path);args=args.parse_args()
server=None;external=[];errors=[]
def start(folder=ROOT):
    global server
    server=subprocess.Popen(['node','serve-pwa.mjs'],cwd=folder,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for _ in range(80):
        if server.poll() is not None:raise AssertionError('server start failed')
        try:
            with urllib.request.urlopen(URL,timeout=.25) as r:
                if r.status==200:return
        except OSError:time.sleep(.1)
    raise AssertionError('server start timeout')
def stop():
    global server
    if server:server.terminate();server.wait(timeout=5);server=None
def ctx(p,profile):
    c=p.chromium.launch_persistent_context(str(profile),headless=True,executable_path=os.getenv('CHROMIUM') or None,
        args=['--no-sandbox','--disable-background-networking'],viewport={'width':390,'height':844},has_touch=True,locale='ja-JP')
    c.add_init_script("""window.watches=[];window.clears=[];
      Object.defineProperty(navigator,'geolocation',{value:{watchPosition(a,b){watches.push({a,b});return watches.length-1},clearWatch(i){clears.push(i)}}});
      window.emit=(dx=0,dy=0,a=6,h=803)=>watches.at(-1).a({timestamp:Date.now(),coords:{latitude:0.25+dy/111195,longitude:0.25+dx/111195,accuracy:a,altitude:h,altitudeAccuracy:4,heading:90,speed:1.4}});""")
    c.on('request',lambda r:external.append('unexpected external request') if not r.url.startswith(URL) else None)
    c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(URL) else r.abort())
    def watch(t):
        t.on('pageerror',lambda e:errors.append(str(e)))
        t.on('dialog',lambda d:d.accept('試験地域・改名') if d.type=='prompt' else d.accept())
    for t in c.pages:watch(t)
    c.on('page',watch)
    return c
def wait(t,expr,timeout=15000):
    end=time.monotonic()+timeout/1000
    while time.monotonic()<end:
        if t.evaluate(expr):return
        t.wait_for_timeout(100)
    raise AssertionError('timeout: '+expr+'; '+str(t.evaluate("[pwaBadge.textContent,pwaUpdateText.textContent,pwaMessage.textContent,document.getElementById('mNotice')?.textContent,phase,window.kinokoPwaUpdateLock]")))
def check(t,expr):assert t.evaluate(expr),expr
def ready(t):wait(t,"pwaBadge.dataset.ready==='true'",25000);check(t,'!!navigator.serviceWorker.controller')
def tap(t,id):
 if id=='journal' and t.locator('#journal').is_hidden():
  if t.locator('#graphClose').is_visible():t.locator('#graphClose').click()
  else:t.locator('#handle').click()
 t.locator('#'+id).click(timeout=7000)
 if id=='sim' and t.locator('#drawer').is_visible():t.locator('#settingsOpen').click()
def shot(t,name):t.screenshot(path=SHOTS/(name+'.jpg'),quality=86)
def manager(t,plan=False):
    if not t.evaluate('mapManager.open'):tap(t,'mapManagerOpen')
    if plan:tap(t,'mPlanTab')
def btn(t,name,i=0):t.locator('.m-region').nth(i).get_by_role('button',name=name,exact=True).click()
def range_(t,id,v):t.evaluate('([id,v])=>{const e=document.getElementById(id);e.value=v;e.dispatchEvent(new Event("input"))}',[id,v])
def save_ready(t):wait(t,'!mSave.disabled')
def done(t):wait(t,'!kinokoMapBusy',40000)
def count(t):return t.evaluate('MapStore.inventory().then(v=>v.entries.size)')
def rows(t):return t.evaluate('MapStore.list()')
def reset(t):tap(t,'sim');tap(t,'reset');tap(t,'ok')
def status(t):return t.locator('#mapStatus').inner_text()
def update(t):
    tap(t,'pwaOpen');tap(t,'pwaUpdate')
    wait(t,'!pwaApply.hidden&&!pwaApply.disabled',30000);tap(t,'pwaApply')
    # Old 4.1 page may ask STATUS while the worker is activating; explicitly recheck once active.
    wait(t,"navigator.serviceWorker.getRegistration().then(r=>r.active?.state==='activated'&&!r.waiting)",25000)
    for _ in range(3):
      if t.evaluate('!pwaReload.hidden&&!pwaReload.disabled'):break
      t.wait_for_timeout(7000)
      if t.evaluate('!pwaCheck.disabled'):tap(t,'pwaCheck')
    wait(t,'!pwaReload.hidden&&!pwaReload.disabled',15000);check(t,"phase==='ready' && pwaDialog.open")
    tap(t,'pwaReload');ready(t)
def fake_pack(tmp):
    """Non-geographic PNG tiles, declared local solely to exercise mock real-mode import path."""
    f=tmp/'mock.mbtiles';out=tmp/'mock.kmap';conn=sqlite3.connect(f)
    conn.execute('CREATE TABLE tiles(zoom_level INTEGER,tile_column INTEGER,tile_row INTEGER,tile_data BLOB)')
    import math
    for z in (15,16,17):
        n=2**z;x0=int((.25+180)/360*n);y0=int((1-math.asinh(math.tan(math.radians(.25)))/math.pi)/2*n)
        for x in range(x0-2,x0+3):
            for y in range(y0-2,y0+3):
                im=Image.new('RGB',(256,256),'#e5edd8');d=ImageDraw.Draw(im)
                for i in range(0,256,28):d.line((0,i,256,i+24),fill='#b8966c',width=1)
                d.text((18,18),'FICTIONAL TEST',fill='#254735');d.line((0,160,256,120),fill='#80b4c2',width=4)
                buf=io.BytesIO();im.save(buf,'PNG');conn.execute('INSERT INTO tiles VALUES(?,?,?,?)',(z,x,n-1-y,buf.getvalue()))
    conn.commit();conn.close()
    import importlib.util
    spec=importlib.util.spec_from_file_location('converter',ROOT/'convert-map.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    h=hashlib.sha256(f.read_bytes()).hexdigest();m.convert(f,out,'模擬ローカルラスター','合成試験専用・実地図ではない','試験1','topo')
    assert hashlib.sha256(f.read_bytes()).hexdigest()==h
    raw=out.read_bytes();size=struct.unpack_from('<I',raw,8)[0];header=json.loads(raw[12:12+size]);assert len(header['tiles'])==75
    for e in header['tiles']:assert hashlib.sha256(raw[12+size+e['offset']:12+size+e['offset']+e['length']]).hexdigest()==e['sha256']
    bad=tmp/'bad.kmap';b=bytearray(raw)
    for e in header['tiles']:b[12+size+e['offset']+e['length']-10]^=1
    bad.write_bytes(b);return out,bad
try:
  with tempfile.TemporaryDirectory() as tmpname,sync_playwright() as p:
    tmp=pathlib.Path(tmpname);profile=tmp/'profile';pack,bad=fake_pack(tmp);print('PASS MBTiles conversion / TMS inversion / 75 SHA / original unchanged',flush=True)
    if args.baseline:
      start(args.baseline);c=ctx(p,profile);t=c.pages[0];t.goto(URL);ready(t);assert '4.3' in t.locator('#pwaBadge').inner_text()
      stop();start();update(t);assert '4.5' in t.locator('#pwaBadge').inner_text()
      print('PASS real 4.3 baseline -> 4.5.1 shell update at same origin',flush=True)
    else:start();c=ctx(p,profile);t=c.pages[0];t.goto(URL);ready(t)
    check(t,"isSecureContext&&watches.length===0")
    for w,h in [(320,568),(390,844),(768,1024),(1280,800),(844,390),(568,320)]:
      t.set_viewport_size({'width':w,'height':h});t.wait_for_timeout(170)
      check(t,'document.documentElement.scrollWidth<=innerWidth&&heights.getBoundingClientRect().right<review.getBoundingClientRect().left')
      manager(t,True);t.wait_for_timeout(200)
      check(t,'mapManager.scrollWidth<=mapManager.clientWidth+2');tap(t,'mClose')
    print('PASS 6 layout widths/orientations (desktop Chromium)',flush=True)
    t.set_viewport_size({'width':390,'height':844});manager(t,True);save_ready(t);shot(t,'gps5942-planner');t.locator('#mSave').scroll_into_view_if_needed();shot(t,'gps5942-estimate')
    # Tile caps, actual desired range selection and simulated quota shortage.
    range_(t,'mRadius',5000);t.select_option('#mMax','18');wait(t,"mEstimate.textContent.includes('上限超過')");check(t,'mSave.disabled')
    range_(t,'mRadius',1000);t.select_option('#mMax','17');save_ready(t)
    t.evaluate("window.origEstimate=navigator.storage.estimate.bind(navigator.storage);Object.defineProperty(navigator.storage,'estimate',{value:async()=>({quota:1000,usage:900}),configurable:true})")
    range_(t,'mRadius',900);wait(t,"mEstimateHint.textContent.includes('容量不足')");check(t,'mSave.disabled')
    t.evaluate("Object.defineProperty(navigator.storage,'estimate',{value:origEstimate,configurable:true})")
    range_(t,'mRadius',1000);save_ready(t)
    # Interrupted and resumed save while offline and actual loopback server stopped.
    tap(t,'mSave');wait(t,'kinokoMapBusy && mBar.value>0');tap(t,'mPause');done(t)
    r=rows(t)[0];assert r['job']['status']=='paused' and r['job']['done']>0
    stop();c.set_offline(True);btn(t,'再開・再試行');done(t)
    r=rows(t)[0];assert r['active']['status']=='complete' and r['job'] is None
    n=count(t);assert n==88;shot(t,'gps5942-saved')
    print('PASS region limits / simulated quota shortage / pause / offline resume after server stop / 88 tiles',flush=True)
    # Same source & area saved twice: tile reference sharing; rename/delete.
    tap(t,'mPlanTab');t.fill('#mName','合成・第2地域');save_ready(t);tap(t,'mSave');done(t)
    assert len(rows(t))==2 and count(t)==n
    btn(t,'名称変更',1);wait(t,"document.querySelectorAll('.m-region')[1].textContent.includes('改名')")
    btn(t,'削除',1);wait(t,'MapStore.list().then(r=>r.length===1)');assert count(t)==n
    # Staged update interrupted; old region remains intact; cancel, then retry pale update.
    btn(t,'更新');t.select_option('#mSource','pale');save_ready(t);tap(t,'mSave');wait(t,'kinokoMapBusy&&mBar.value>0');tap(t,'mPause');done(t)
    r=rows(t)[0];assert r['active']['source']['style']=='topo' and r['job']['source']['style']=='pale'
    btn(t,'途中データを破棄');wait(t,'MapStore.list().then(r=>r[0].job===null)');assert count(t)==n
    btn(t,'更新');t.select_option('#mSource','pale');save_ready(t);tap(t,'mSave');done(t)
    assert rows(t)[0]['active']['source']['style']=='pale' and count(t)==n
    print('PASS multiple regions / dedup / rename / shared deletion / cancel staged update / atomic replacement',flush=True)
    # Inject one missing tile and one corrupted tile; audit and repair through UI.
    t.evaluate("""async()=>{const r=(await MapStore.list())[0],a=r.active.items;await new Promise((ok,no)=>{const q=indexedDB.open(MapStore.DB);q.onsuccess=()=>{const t=q.result.transaction('tiles','readwrite'),s=t.objectStore('tiles');s.delete(a[0].key);const g=s.get(a[1].key);g.onsuccess=()=>{const v=g.result;v.blob=new Blob([new Uint8Array(v.bytes)],{type:'image/png'});s.put(v)};t.oncomplete=()=>{q.result.close();ok()};t.onabort=no}})}""")
    btn(t,'整合性確認');done(t);assert rows(t)[0]['active']['failed']==2
    btn(t,'不足データ再取得');wait(t,"MapStore.list().then(r=>r[0].active.status==='complete'&&!r[0].job)",40000);done(t);assert count(t)==n
    btn(t,'探索で使う');wait(t,'MapRender.stats().decoded>0');assert 'オフライン地図' in status(t)
    t.evaluate('clearInterval(timer);begin();advance(485)');tap(t,'north');t.wait_for_timeout(600);check(t,'headUp&&fix&&segments.length>0')
    tap(t,'pinAdd');t.fill('#mushroom','まつたけ');t.fill('#memo','合成のみ');tap(t,'writePin');check(t,'pins.length===1');tap(t,'pinDetail [data-close]')
    tap(t,'fit');wait(t,'MapRender.stats().decoded>0');shot(t,'gps5942-mobile-heading')
    tap(t,'north');t.wait_for_timeout(700);shot(t,'gps5942-mobile-north')
    tap(t,'heights');check(t,'sheet.dataset.level==="2"');tap(t,'handle');tap(t,'review');check(t,'detail.open');tap(t,'dismiss')
    # Rotation / zoom / drag / multi-touch.
    tap(t,'in');tap(t,'out');t.evaluate('window.oldCam=JSON.stringify(cam)');box=t.locator('#route').bounding_box()
    x=box['x']+box['width']/2;y=box['y']+box['height']*.63
    t.mouse.move(x,y);t.mouse.down();t.mouse.move(x+55,y+25,steps=5);t.mouse.up();check(t,"view==='manual'&&JSON.stringify(cam)!==oldCam")
    sess=c.new_cdp_session(t);before=t.evaluate('cam.z')
    sess.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x-30,'y':y,'id':1},{'x':x+30,'y':y,'id':2}]})
    sess.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x-75,'y':y,'id':1},{'x':x+75,'y':y,'id':2}]})
    sess.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});assert t.evaluate('cam.z')!=before
    tap(t,'center');check(t,"view==='follow'");check(t,'MapRender.stats().decoded<=24&&MapRender.stats().pending<=3')
    t.set_viewport_size({'width':1280,'height':800});t.wait_for_timeout(350);tap(t,'fit');shot(t,'gps5942-pc')
    t.set_viewport_size({'width':844,'height':390});t.wait_for_timeout(350);shot(t,'gps5942-landscape')
    t.set_viewport_size({'width':390,'height':844});t.evaluate('fix={...fix,x:2500,y:2500};render()');wait(t,"mapStatus.textContent.includes('保存範囲外')");shot(t,'gps5942-outside')
    t.evaluate('finishDemo();render()');tap(t,'journal');tap(t,'archive');wait(t,'!kinokoVaultBusy&&!vaultForm.hidden');t.locator('#vaultPass').fill('map-test-only-long-password');t.locator('#vaultRepeat').fill('map-test-only-long-password');tap(t,'vaultSubmit');wait(t,'!kinokoVaultBusy');check(t,"phase==='done'&&vaultError.textContent.includes('合成探索')");tap(t,'vaultClose');reset(t)
    print('PASS corrupt/missing tile audit & repair / local offline rendering / heading / observation pin / graph / return / pan / pinch / bounds / forged synthetic point rejected',flush=True)
    # Local-file import gate, rejected payload hash, resume with original file.
    manager(t,True);t.select_option('#mSource','file');t.set_input_files('#mFile',str(bad))
    wait(t,"mSourceInfo.textContent.includes('模擬ローカル')");range_(t,'mRadius',100);t.select_option('#mMin','17');t.select_option('#mMax','17')
    wait(t,"mEstimate.textContent.includes('枚')");check(t,'mSave.disabled');t.check('#mRights');save_ready(t);tap(t,'mSave');done(t)
    r=next(r for r in rows(t) if r['job']);assert r['job']['status']=='failed' and r['job']['error']=='HASH'
    tap(t,'mPlanTab');t.set_input_files('#mFile',str(pack));wait(t,"mSourceInfo.textContent.includes('模擬ローカル')");t.check('#mRights');tap(t,'mListTab')
    idx=next(i for i,r in enumerate(rows(t)) if r['job']);btn(t,'再開・再試行',idx);wait(t,"MapStore.list().then(r=>r.every(x=>!x.job))",30000);done(t)
    r=next(r for r in rows(t) if r['active']['source']['kind']=='local');assert r['active']['status']=='complete'
    idx=next(i for i,row in enumerate(rows(t)) if row['id']==r['id']);btn(t,'探索で使う',idx)
    before_storage=t.evaluate('JSON.stringify(localStorage)');before_rows=rows(t);before_count=count(t)
    tap(t,'sim');t.select_option('#choice','live');tap(t,'apply');check(t,'watches.length===0')
    tap(t,'toggle');check(t,'watches.length===0');tap(t,'ok');check(t,'watches.length===1')
    t.evaluate('emit()');t.wait_for_timeout(120);t.evaluate('emit(4,5)');wait(t,'live&&fix&&fix.alt===803&&start&&MapRender.stats().decoded>0')
    tap(t,'toggle');check(t,'clears.length===1');tap(t,'toggle');tap(t,'ok');check(t,'watches.length===2')
    t.evaluate('emit(6,7)');tap(t,'end');tap(t,'ok');tap(t,'journal');check(t,'archive.hidden');tap(t,'book [data-close]');reset(t)
    assert rows(t)==before_rows and count(t)==before_count and t.evaluate('JSON.stringify(localStorage)')==before_storage
    print('PASS mock imported raster / consent / corrupt-file retry / mock GPS overlay / no real-data persistence',flush=True)
    # Select synthetic, restart whole Chromium process entirely offline (server remains stopped).
    tap(t,'sim');t.select_option('#choice','demo');tap(t,'apply')
    manager(t);idx=next(i for i,r in enumerate(rows(t)) if r['active']['source']['kind']=='sample');btn(t,'探索で使う',idx)
    saved=rows(t)
    tap(t,'toggle');t.evaluate('advance(25)');tap(t,'end');tap(t,'ok');tap(t,'journal');tap(t,'archive');wait(t,'!kinokoVaultBusy&&!vaultForm.hidden')
    t.locator('#vaultPass').fill('map-test-only-long-password');t.locator('#vaultRepeat').fill('map-test-only-long-password');tap(t,'vaultSubmit');wait(t,'!kinokoVaultBusy');check(t,"phase==='ready'")
    c.close();c=ctx(p,profile);c.set_offline(True);t=c.pages[0];t.goto(URL);ready(t);wait(t,'MapRender.stats().decoded>0');assert rows(t)==saved
    print('PASS persistent map after full Chromium process restart / offline / no PC server',flush=True)
    # A new app version changes shell only; preserved map DB.
    variant=tmp/'variant';shutil.copytree(ROOT,variant,ignore=shutil.ignore_patterns('screens','*.zip','__pycache__'))
    subprocess.run(['node','build-release.mjs','TEST UPDATE 4.4','合成更新試験'],cwd=variant,check=True,stdout=subprocess.DEVNULL)
    start(variant);c.set_offline(False);update(t);assert rows(t)==saved;wait(t,'MapRender.stats().decoded>0')
    tap(t,'journal');tap(t,'pastTab');wait(t,'!kinokoVaultBusy&&!vaultForm.hidden');t.locator('#vaultPass').fill('map-test-only-long-password');tap(t,'vaultSubmit');wait(t,'!kinokoVaultBusy');t.locator('.history-open').first.click();wait(t,'!kinokoVaultBusy');check(t,"!!restoredRecord&&phase==='done'");t.evaluate('KinokoVault.lock()')
    # Switch to real package cannot be used in synthetic; delete all maps without harming shell.
    manager(t)
    while rows(t):
      btn(t,'削除',0);t.wait_for_timeout(300)
    wait(t,'MapStore.inventory().then(v=>v.entries.size===0)');tap(t,'mClose')
    stop();c.set_offline(True);t.reload();ready(t);check(t,'!MapRender.selected()')
    tap(t,'journal');tap(t,'pastTab');wait(t,'!kinokoVaultBusy&&!vaultForm.hidden');t.locator('#vaultPass').fill('map-test-only-long-password');tap(t,'vaultSubmit');wait(t,'!kinokoVaultBusy');t.locator('.history-open').first.click();wait(t,'!kinokoVaultBusy');check(t,"!!restoredRecord");t.evaluate('KinokoVault.lock()');tap(t,'toggle');check(t,"phase==='running'&&watches.length===0")
    c.close()
    assert not errors,errors;assert not external,external
    print('PASS shell update preserves maps AND encrypted record / all map deletion / offline app + vault still start / zero JS errors and external requests',flush=True)
finally:stop()
