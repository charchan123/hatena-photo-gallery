"""Offline Chromium checks. All coordinates are emulated. All tile requests intercepted."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
import io,os,math
url=next(Path(__file__).parent.glob('kinoko-gps-preview-v5921.html')).resolve().as_uri()
shots=Path('screens');shots.mkdir(exist_ok=True)
faults=[];requests=[]
def fixture(r):
    u=r.request.url
    if u==url or u.startswith('http://127.0.0.1:8592/'):
        return r.continue_()
    if not u.startswith('https://cyberjapandata.gsi.go.jp/xyz/'):
        faults.append('unexpected network');return r.abort()
    assert 'referer' not in r.request.headers
    layer=u.split('/')[4]
    assert layer in ['std','pale'] and '?' not in u
    requests.append(layer)
    if failure:return r.fulfill(status=404,headers={'Access-Control-Allow-Origin':'*'},body='')
    tile=Image.new('RGB',(256,256),'#eff3f4' if layer=='pale' else '#e2ecda')
    draw=ImageDraw.Draw(tile)
    draw.rectangle((0,0,255,255),outline='#bec9bf')
    for y in (32,112,192):
        draw.text((52,y),'TEST TILE  /  '+layer+'  /  SIMULATED',fill='#627769')
    raw=io.BytesIO();tile.save(raw,format='PNG')
    r.fulfill(content_type='image/png',headers={'Access-Control-Allow-Origin':'*'},body=raw.getvalue())
def page(w=390,h=844,stub=False,deny=False):
    t=b.new_page(viewport={'width':w,'height':h},locale='ja-JP',has_touch=True,
        geolocation={'latitude':35.68,'longitude':139.76,'accuracy':7},
        permissions=[] if deny else ['geolocation'])
    t.route('**/*',fixture);t.set_default_timeout(3500)
    t.on('pageerror',lambda e:faults.append(type(e).__name__))
    if stub:t.add_init_script("""window.watches=[];window.clears=[];
      Object.defineProperty(navigator,'geolocation',{value:{
       watchPosition(a,b){watches.push({a,b});return watches.length-1},
       clearWatch(i){clears.push(i)}
      }});
      window.emit=(dx=0,dy=0,a=6,h=803)=>watches.at(-1).a({timestamp:Date.now(),
        coords:{latitude:35.68+dy/111195,longitude:139.76+dx/90320,accuracy:a,altitude:h,altitudeAccuracy:4}})""")
    t.goto(url);return t
def shot(name):
    t.screenshot(path=shots/(name+'.jpg'),quality=86)
def ck(expr):
    assert t.evaluate(expr),expr
def tap(id):
    t.locator('#'+id).tap()
def choice(v='live',maps=False):
    tap('sim');t.select_option('#choice',v)
    if maps:t.check('#allowMap')
    tap('apply')
def begin():
    tap('toggle');tap('ok')
def fake(args=''):
    t.wait_for_timeout(10);t.evaluate('emit('+args+')')
def layout():
    ck('document.documentElement.scrollWidth<=innerWidth && document.body.scrollHeight<=innerHeight')
    ck('heights.getBoundingClientRect().right<review.getBoundingClientRect().left')
    ck("Array.from(document.querySelectorAll('main button')).filter(b=>b.offsetWidth).every(b=>b.offsetHeight>=44&&b.offsetWidth>=44)")
def exerciseExtras():
    global t
    t=page()
    t.evaluate('clearInterval(timer);reset();begin();advance(485);window.tick=()=>{}')
    tap('pinAdd');t.fill('#mushroom','まつたけ');t.fill('#memo','木の根元（架空）')
    shot('390-pin-editor');tap('writePin')
    ck("pins[0].guideId==='matutake'")
    link=t.locator('#related a')
    assert link.get_attribute('href').endswith('.html#guide-view') and '?' not in link.get_attribute('href') and link.get_attribute('rel')=='noopener noreferrer'
    shot('390-pin-detail');tap('pinDetail [data-close]')
    xy=t.evaluate("()=>{let r=route.getBoundingClientRect();return [r.left+markers[0].x,r.top+markers[0].y]}")
    t.touchscreen.tap(*xy)
    ck('pinDetail.open')
    tap('pinDetail [data-close]');tap('pinAdd');tap('writePin')
    ck("pins.length===2 && !pins[1].guideId && markers.length===1")
    tap('editPin');t.select_option('#category','キノコ');t.fill('#mushroom','タマゴタケ');tap('writePin')
    ck('!!pins[1].guideId')
    tap('dropPin');tap('ok');ck('pins.length===1')
    t.evaluate('advance(80)');shot('390-map-pin')
    tap('journal');tap('article');ck('story.open');tap('story [data-close]');tap('book [data-close]')
    tap('end');tap('ok')
    print('PASS pin tap, two species, unknown, edit, delete, safe guide link and mock article')
    tap('journal');tap('archive')
    ck('readHistory().length===1 && !localStorage.getItem(historyKey).includes("lat")')
    before=t.evaluate('localStorage.getItem(historyKey)')
    t.reload();tap('journal');tap('pastTab');shot('390-history')
    t.locator('.mini').first.click()
    ck('phase==="done"&&pins.length===1 && metres>550 && !!start && elevations.length>480')
    shot('390-reopened');tap('heights');ck('detail.open');tap('dismiss')
    tap('journal');tap('entries button');ck('pinTitle.innerText==="マツタケ"');tap('pinDetail [data-close]');tap('book [data-close]')
    t.close()
    t=page(stub=True)
    t.evaluate('(s)=>localStorage.setItem(historyKey,s)',before)
    choice();begin();fake();tap('pinAdd');t.fill('#mushroom','不明');tap('writePin')
    ck('pins.length===1 && !pins[0].synthetic && !related.querySelector("a")')
    tap('pinDetail [data-close]');tap('end');tap('ok');tap('journal')
    ck('pastTab.hidden&&archive.hidden')
    ck('(()=>{try{makeRecord();return false}catch{return true}})()')
    t.evaluate('archive.click()')
    assert t.evaluate('localStorage.getItem(historyKey)')==before
    tap('book [data-close]');choice('demo');tap('ok')
    ck('!origin&&!fix.utc&&!pins.length && !deviceInfo.innerText && !pinMemo.textContent')
    tap('journal');tap('pastTab');t.locator('.delete').click();tap('ok')
    ck('readHistory().length===0')
    print('PASS demo history save/reload/delete, track, pins, altitude, real session storage isolated')
    t.close()

failure=False
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    print('Chromium',b.version)
    for w,h in [(390,844),(320,568),(768,1024),(1280,800),(844,390),(568,320)]:
        t=page(w,h)
        t.context.set_offline(True)
        ck('!live&&!start&&watchId===null')
        tap('toggle');t.wait_for_timeout(360);ck('metres>0')
        t.evaluate('clearInterval(timer);reset();begin();advance(485)')
        ck('Math.round(vector(fix,start).d)===375 && Math.round(vector(fix,start).deg)===219')
        layout();shot(str(w)+'-demo')
        if w==390:
            tap('heights');shot('390-graph');tap('dismiss')
            tap('review');shot('390-reverse');tap('dismiss')
        t.evaluate('reset()')
        choice();ck('live&&!fix&&watchId===null')
        tap('toggle');ck('watchId===null');tap('ok');t.context.set_geolocation({'latitude':35.68,'longitude':139.76,'accuracy':7});t.wait_for_timeout(260)
        ck('!!start && !problem && fix.alt===null && !chosenLayer')
        layout()
        if w in (390,844):shot(str(w)+'-emulated-no-map')
        if w==390:
            for i in range(1,6):
                t.wait_for_timeout(65)
                t.context.set_geolocation({'latitude':35.68+i*.000062,'longitude':139.76+i*.00004,'accuracy':6})
                t.wait_for_timeout(70)
            # Chromium 151 can report POSITION_UNAVAILABLE between location overrides.
            ck("vector(start,fix).d>35 && !problem && metres<=vector(start,fix).d+0.1")
            ck("segments.length===1 ? metres>35 : segments.length>1 && metres<35")
            print("Browser emulation segments after five overrides", t.evaluate("segments.length"))
            shot('390-emulated-updates')
        tap('toggle');ck('phase==="paused"&&watchId===null')
        t.close()
    assert not requests
    print('PASS offline file, six sizes, native browser geolocation emulation, no network')
    t=page(stub=True)
    choice();begin();fake()
    for i in range(1,35):
        fake(f'{i*5},{int(50*math.sin(i*.11))},5,{780+i}')
    ck('metres>175 && segments.length===1 && !problem && elevations.length===35')
    shot('390-emulated-walk');tap('heights');shot('390-device-heights');tap('dismiss')
    tap('end');tap('ok');t.close()
    t=page(deny=True)
    choice();begin();t.wait_for_timeout(300);ck("!start && problem==='許可拒否' && watchId===null");t.close()
    t=page(stub=True)
    choice();ck('watches.length===0');begin()
    fake('0,0,90');ck('!start && poor===90')
    t.evaluate('watches.at(-1).b({code:3})');ck("problem==='時間切れ'&&!start")
    fake();ck('!!start')
    for i in range(5):fake(str(i%3))
    ck('metres===0')
    fake('9,0,6,null');ck("metres>8 && document.getElementById('alt').innerText==='未取得'")
    m=t.evaluate('metres')
    fake('1000');ck("problem==='位置飛び'")
    fake('11');ck('segments.length===2')
    t.evaluate('watches.at(-1).b({code:2})');ck("problem==='測位不能'")
    fake('1000');ck("problem==='位置飛び'&&segments.length===2")
    fake('23');ck('segments.length===3')
    tap('toggle');ck('clears.includes(0)')
    fake('50');ck('segments.length===3')
    begin();fake('80');ck('segments.length===4')
    assert m==t.evaluate('metres')
    t.evaluate("window.watches[0].b({code:1})");ck("phase==='running'")
    t.evaluate("window.dispatchEvent(new Event('freeze'))")
    ck("phase==='paused'&&watchId===null")
    begin();fake('87,0,6,0');ck("fix.alt===0&&document.getElementById('alt').innerText.startsWith('0')")
    fake('91')
    tap('heights');ck("!document.getElementById('note').innerText.includes('Invalid')");tap('dismiss')
    assert not requests
    tap('sim');t.check('#allowMap');shot('390-communication');tap('apply')
    t.wait_for_timeout(660)
    ck("bitmaps.size>0 && chosenLayer==='std'")
    assert set(requests)=={'std'}
    # Compare the absolute tile coordinate with the independently calculated slippy map pixel.
    x,y,key,px,py,d=t.evaluate('''()=>{let [x,y]=projection(fix.x,fix.y),tile=visibleTiles.find(a=>a.x<=x&&a.y<=y&&a.x+a.side>x&&a.y+a.side>y);return [x,y,tile.key,tile.x,tile.y,tile.side]}''')
    _,z,a,c=key.split('/')
    n=2**int(z)
    assert abs(int(a)+(x-px)/d-(139.76+91/90320+180)/360*n)<1e-6
    assert abs(int(c[:-4])+(y-py)/d-(1-math.asinh(math.tan(math.radians(35.68)))/math.pi)/2*n)<1e-6
    shot('390-std-TEST-TILES')
    old=t.evaluate('[cam.z,metres,segments.length]')
    tap('sim');t.select_option('#layer','pale');tap('apply');t.wait_for_timeout(580)
    assert 'pale' in requests and old==t.evaluate('[cam.z,metres,segments.length]')
    shot('390-pale-TEST-TILES')
    t.evaluate("window.oldBeforeOffline=metres");t.context.set_offline(True);t.wait_for_timeout(150);fake('97');ck("metres>oldBeforeOffline && !navigator.onLine")
    t.context.set_offline(False);t.wait_for_timeout(150)
    tap('sim');tap('stopMap');tap('close');count=len(requests)
    tap('in');tap('out');tap('center');tap('fit');t.wait_for_timeout(450)
    assert count==len(requests)
    ck("!chosenLayer && !bitmaps.size")
    failure=True;choice(maps=True);t.wait_for_timeout(550)
    ck('failedTiles.size>0 && !!start');shot('390-tiles-failed')
    tap('sim');tap('stopMap');tap('close')
    fake('97,0,99');shot('390-poor-fix')
    tap('end');tap('ok');ck("phase==='done' && watchId===null")
    ck("localStorage.length===0 && sessionStorage.length===0")
    choice('demo');tap('ok');ck("!live&&!start&&!origin&&!segments.length")
    t.close()
    print('PASS refusal, timeout, poor accuracy, jump, gaps, pause, stale callback, freeze, XYZ alignment, offline, revocation, no storage')
    exerciseExtras()
    t=page()
    t.evaluate("Object.defineProperty(window,'localStorage',{get(){throw new Error()}})")
    tap('journal');tap('pastTab');ck("storageInfo.textContent.includes('利用できません')");tap('book [data-close]')
    tap('toggle');ck('!!start');t.close()
    print('PASS storage blocked, browser-emulated walk, zero altitude and anomaly after dropout')
    assert not faults,faults
    print('PASS no uncaught JS exceptions or unexpected requests')
