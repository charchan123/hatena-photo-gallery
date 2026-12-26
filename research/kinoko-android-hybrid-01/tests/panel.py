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
    if os.getenv("SYNTHETIC_FIXTURE"):
        cases=[json.loads(v) for v in pathlib.Path(os.environ['SYNTHETIC_FIXTURE']).read_text().splitlines()]
        for data in cases:
            w.reload()
            for n in range(0,len(data['points']),300):
                q=data.copy()
                q.update(points=data['points'][n:n+300],marks=[m for m in data['marks'] if n<=m<n+300],more=n+300<len(data['points']))
                q['from']=n
                push(q)
            assert w.evaluate('track')==data['points'] and w.evaluate('marks')==data['marks']
            assert w.locator('#distance').inner_text()==str(round(data['distance']))+' m'
            assert w.locator('#count').inner_text()==str(len(data['marks']))+' 件'
            assert str(data['accepted'])+'点' in w.locator('#fixes').inner_text()
            ms=w.evaluate("""()=>{const start=performance.now();for(let i=0;i<12;i++){lastRender='';render()}return (performance.now()-start)/12}""")
            tick=dict(data,points=[],marks=[],ms=data['ms']+1000)
            tick['from']=len(data['points'])
            draws=w.evaluate("drawCount")
            push(tick);assert w.evaluate("drawCount")==draws
            print("PASS native -> browser",data['ms']//1000,'s',data['accepted'],'points',data['segments'],'segments',len(data['marks']),'marks',round(ms,2),'ms/redraw (12 calls), idle redraws 0')
            if data['ms']==60000:
                snap("01-trail")
                assert w.evaluate("""()=>{const c=canvas,d=c.width/c.clientWidth,g=c.getContext('2d'),p=g.getImageData(c.width/2+8*d,c.height/2-2,5*d,4).data;for(let i=0;i<p.length;i+=4)if(p[i+2]>p[i]+100)return true;return false}""")
                assert w.evaluate("""()=>{const c=canvas,g=c.getContext('2d'),p=g.getImageData(0,0,c.width,c.height).data;let n=0;for(let i=0;i<p.length;i+=4)if(p[i]===16&&p[i+1]===113&&p[i+2]===89)n++;return n>80}""")
                box=w.locator('#map').bounding_box()
                x,y=box['width']/2,box['y']+box['height']/2
                w.mouse.move(x,y);w.mouse.down();w.mouse.move(x+55,y+40,steps=3);w.mouse.up()
                assert w.evaluate("view==='free'")
                w.click('#follow')
                cdp=w.context.new_cdp_session(w)
                cdp.send("Emulation.setTouchEmulationEnabled",{"enabled":True,"maxTouchPoints":2})
                def fingers(kind,r):
                    samples=[dict(x=x+dx,y=y,id=i+1) for i,dx in enumerate([-r,r])] if r else []
                    cdp.send("Input.dispatchTouchEvent",dict(type=kind,touchPoints=samples))
                for start,end,expected in [(75,32,17),(32,75,18)]:
                    fingers("touchStart",start);fingers("touchMove",end);fingers("touchEnd",0)
                    w.wait_for_timeout(140)
                    assert w.evaluate('z')==expected,w.evaluate('z')
                w.click('#follow')
                assert w.evaluate("view==='follow'&&center[0]===merc(...track.at(-1))[0]")
                for width,height in [(320,480),(360,590),(390,690),(412,732)]:
                    w.set_viewport_size(dict(width=width,height=height))
                    w.evaluate("document.body.style.fontSize='20px'")
                    assert w.evaluate("document.body.scrollWidth<=innerWidth&&document.querySelector('footer').getBoundingClientRect().bottom<=innerHeight+1")
                w.set_viewport_size(dict(width=390,height=690))
                print('PASS route/accuracy pixels, pan, two-touch pinch both ways, follow, 4 widths with 20px body')
            if data['ms']==45000:snap('02-gap')
            if data['ms']==180000:
                w.click('#all');snap('06-segments')
            if data['ms']==600000:
                w.click('#all');snap('07-overview')
                push(dict(data,mode='history',status='終了',valid=False))
                w.eval_on_selector('#seek','e=>{e.value=75;e.dispatchEvent(new Event("input"))}')
                snap('03-review')
        faults=cases[-1]
        assert w.evaluate("d=>receive({...d,ackCount:true})",faults)==faults['accepted']
        assert w.evaluate("d=>receive({...d,ackCount:true,accepted:999})",faults)==False
        assert w.evaluate("d=>receive({...d,ackCount:true})",faults)==26
        assert w.evaluate("""()=>{let moves=0,lines=0; const g={beginPath(){},stroke(){},moveTo(){moves++},lineTo(){lines++}};
            line(g,track,p=>[p[6],p[3]],'green',3);return moves===5&&lines===21}""")
        print('PASS numeric WebView acknowledgement, mismatch refusal, gap graph path 5 starts / 21 line segments')
        demo=cases[2]
        w.set_viewport_size(dict(width=390,height=720))
        w.reload()
        assert w.locator('header').inner_text().find("LAB 2")>=0
        push(dict(demo,marks=[3,3,3,66]))
        w.click('#all')
        assert w.evaluate("""()=>{const r=[];clusters(track,p=>[p[6],0],(x,y,n)=>r.push(n));return r[0]==='×3'&&r[1]===4&&marks.length===4}""")
        snap('08-phone')
        w.set_viewport_size(dict(width=1280,height=768))
        w.click('#all')
        snap('09-desktop')
        push(dict(demo,real=True,valid=False,status="信号消失"))
        assert w.locator('#alt').inner_text()=='— m' and '最終' in w.locator('#accuracy').inner_text()
        assert w.evaluate("""()=>{const old=dot;let calls=0;dot=(...args)=>{if(args[4]==='#1075bf'||args[4]==='#778682')calls++};lastRender='';render();dot=old;return calls===0}""")
        print('PASS repeated discoveries retain 4 ids, cluster x3, stale real-mode fixture has no live dot or altitude')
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
        w.locator("#source").filter(has_text="・ z").wait_for(state="visible")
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
