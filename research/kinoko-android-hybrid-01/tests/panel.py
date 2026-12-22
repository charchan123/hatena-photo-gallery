"""Chromium component test. Only public map center fixtures, never device locations."""
import sys,pathlib,os,json,struct,hashlib,math
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[1]/'app/src/main/assets'
out=pathlib.Path(os.getenv('SCREEN_DIR','build/panels'))
out.mkdir(parents=True,exist_ok=True)
origin='https://hybrid.invalid/'
bad=[]; errors=[]; pack=None
def route(r):
    name=r.request.url.removeprefix(origin)
    if name in ('index.html','map.js','panel.js'):
        return r.fulfill(path=root/name,content_type='text/html; charset=utf-8' if name.endswith('html') else 'application/javascript; charset=utf-8')
    if name=='area.kmap' and pack:
        return r.fulfill(body=pack,content_type='application/octet-stream')
    bad.append(name);r.abort()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    w=browser.new_page(viewport={'width':390,'height':690},device_scale_factor=2,locale='ja-JP')
    w.route('**/*',route)
    w.on('pageerror',lambda e:errors.append(str(e)))
    w.goto(origin+'index.html')
    def snap(name):
        w.wait_for_timeout(150)
        w.screenshot(path=out/(name+'.png'))
    def push(d):
        assert w.evaluate('d=>receive(d)',d)
    points=[]
    for t in range(0,681,5):
        if t%600 in range(90,105) or t%600 in range(180,190): continue
        a=t/160
        points.append([(145*(1-math.cos(a))+24*math.sin(2*a))/111195,190*math.sin(a)/111195,6,780+32*math.sin(a*1.8),1760000000000+1000*t,1+(t>=105)+(t>=190),t*1000])
    d=dict(v=1,real=False,mode='run',ms=680000,status='測位中',valid=True,distance=664,home=269,angle=141,
           points=points,marks=[15,68,105],more=False)
    d['from']=0
    push(d)
    snap('01-trail')
    assert w.evaluate('track.length')==len(points)
    w.reload();assert w.evaluate('track.length')==0
    push(d)
    assert w.evaluate('marks.length')==3
    assert not w.evaluate('d=>receive({...d,from:17})',d)
    for width,height in [(320,480),(360,590),(412,732),(720,285)]:
        w.set_viewport_size(dict(width=width,height=height))
        assert w.evaluate('document.body.scrollWidth<=innerWidth')
    w.set_viewport_size(dict(width=360,height=590))
    push(dict(d,valid=False,status='信号消失'))
    snap('02-gap')
    push(dict(d,mode='history',status='終了',valid=False))
    w.eval_on_selector('#seek','e=>{e.value=75;e.dispatchEvent(new Event("input"))}')
    assert w.locator('#clock').inner_text()!='00:11:20'
    snap('03-review')
    print('PASS synthetic, reload/resync, bad cursor, 5 sizes, gap, history seek')
    for i,filename in enumerate(sys.argv[1:]):
        raw=pathlib.Path(filename).read_bytes()
        n=struct.unpack('<I',raw[8:12])[0];h=json.loads(raw[12:12+n])
        pack=raw[:-1]+bytes([raw[-1]^1])
        w.reload()
        w.evaluate('loadArea()')
        assert w.evaluate('area===null')
        pack=raw
        w.evaluate('loadArea()')
        assert w.evaluate('area.index.size')==len(h['tiles'])
        if '掛川' in h['title']:assert len(h['tiles'])==152
        lat,lon=w.evaluate('latlon(...(area.planCenter||area.demoAnchor||[(area.bounds[0]+area.bounds[2])/2,(area.bounds[1]+area.bounds[3])/2]))')
        # Exercise the volatile rendering channel with artificial coordinates from the map header.
        push(dict(d,real=True,points=[[lat,lon,10,None,1760000000000,1,0]],marks=[],distance=0,angle=0,home=0,ms=0))
        w.wait_for_function('document.getElementById("source").textContent.includes("・ z")')
        z=w.evaluate('z')
        w.click('#minus');w.wait_for_timeout(300)
        assert w.evaluate('z')==z-1
        snap('0'+str(4+i)+'-map-fixture')
        w.click('#plus');w.wait_for_timeout(300)
        assert w.evaluate('z')==z
        assert w.evaluate('tiles.size>0')
        push(d);w.wait_for_timeout(200)
        assert '実地図は非表示' in w.locator('#source').inner_text()
        print('PASS',h['title'],len(h['tiles']),'tiles, digest+decode, corruption rejected, zoom, center fixture, isolation')
    print('external requests',len(bad),'errors',errors)
    assert not errors and not bad
    browser.close()
