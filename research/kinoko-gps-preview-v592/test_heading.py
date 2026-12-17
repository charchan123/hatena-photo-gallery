"""Heading-up tests. No real GPS, sensors or external map connection."""
from pathlib import Path
src=Path(__file__).with_name('test_preview5921.py')
exec(src.read_text().split('with sync_playwright() as pw:')[0],globals())
def settle(a=None):
    if a is not None:t.evaluate('(a)=>{heading=a;headingStamp=live?Date.now()/1000:lastSample;requestTurn();draw()}',a)
    t.wait_for_function("()=>!turnFrame&&Math.abs(shortTurn(angle,targetAngle()))<0.02",timeout=7000)
def orientation(a):
    settle(a)
    ck("(()=>{const [x,y]=rotateXY(Math.sin(angle*rad),-Math.cos(angle*rad));return Math.abs(x)<1e-7&&Math.abs(y+1)<1e-7})()")
    ck("(()=>{const a=projection(47,-93),b=unproject(...a);return Math.hypot(b[0]-47,b[1]+93)<1e-7})()")
def walk(seconds):t.evaluate('(n)=>advance(n)',seconds)
def pin():
    tap('pinAdd');t.fill('#mushroom','まつたけ');tap('writePin');tap('pinDetail [data-close]')
def tapPin():
    xy=t.evaluate("()=>{let r=route.getBoundingClientRect();return [r.left+markers[0].x,r.top+markers[0].y]}")
    t.touchscreen.tap(*xy);ck('pinDetail.open');tap('pinDetail [data-close]')
failure=False
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    print('Chromium',b.version)
    for w,h in [(320,568),(390,844),(768,1024),(1280,800),(844,390),(568,320)]:
        t=page(w,h);t.context.set_offline(True)
        ck('!headUp&&angle===0&&heading===null')
        tap('north');ck("headUp&&northMode.textContent==='取得待ち'&&angle===0")
        tap('north');ck('!headUp')
        t.evaluate('clearInterval(timer);begin();advance(460)')
        ck('heading!==null')
        layout()
        ck("north.getBoundingClientRect().top>=heights.getBoundingClientRect().bottom")
        if w==390:
            pin();walk(30);tap('fit');shot('390-north-up');old=t.evaluate('[metres,elapsed,pins[0].p.x,pins[0].p.y,vector(fix,start).name]')
        tap('north');settle();ck('headUp&&view==="follow"')
        layout()
        if w==390:
            shot('390-heading-up');tap('fit');settle();tapPin()
            for a in (90,180,270,359,0):
                orientation(a)
                ck("Math.abs(shortTurn(Number(document.getElementById('arrow').style.transform.match(/rotate[(]([-.0-9]+)deg[)]/)[1])+angle,vector(fix,start).deg))<.002")
                if a==90:shot('390-heading-90')
            settle(359);t.evaluate("window.angles=[];const oldDraw=draw;draw=()=>{angles.push(angle);oldDraw()}")
            settle(1);ck("angles.every(a=>a>=358.8||a<=1.2)")
            assert t.evaluate('[metres,elapsed,pins[0].p.x,pins[0].p.y,vector(fix,start).name]')==old
            settle(90);tap('fit');tapPin()
            ck("(()=>{const q=unproject(114,290);zoom(1.45,114,290);const v=projection(...q);return Math.hypot(v[0]-114,v[1]-290)<1e-7})()")
            t.evaluate("window.dragPoint=unproject(W*.5,H*.55)")
            box=t.locator('#route').bounding_box();x=box['x']+box['width']*.5;y=box['y']+box['height']*.55
            t.mouse.move(x,y);t.mouse.down();t.mouse.move(x+35,y-24,steps=3);t.mouse.up()
            ck("(()=>{const v=projection(...dragPoint);return Math.hypot(v[0]-(W*.5+35),v[1]-(H*.55-24))<2})()")
            t.evaluate("window.oldZoom=cam.z")
            client=t.context.new_cdp_session(t)
            x=round(box['x']+box['width']*.5);y=round(box['y']+box['height']*.57)
            client.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x-35,'y':y,'id':0},{'x':x+35,'y':y,'id':1}]})
            client.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x-60,'y':y-8,'id':0},{'x':x+60,'y':y-8,'id':1}]})
            client.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
            ck('cam.z>oldZoom*1.3 && touches.size===0')
            tap('fit');tap('review');shot('390-heading-return');tap('dismiss');tap('heights');shot('390-heading-graph');tap('dismiss')
            t.evaluate("mode='normal';headingAnchor=null");walk(35);settle()
            before=t.evaluate('heading')
            t.evaluate("mode='still'");walk(40);ck(f'heading==={before} && heldDirection()')
            t.evaluate("mode='bad'");walk(10);ck(f'heading==={before} && heldDirection()')
            t.evaluate("mode='jump'");walk(1);ck(f'heading==={before}')
            t.evaluate("mode='normal'");walk(80);settle();ck(f'Math.abs(shortTurn({before},heading))>5')
            tap('toggle');hold=t.evaluate('heading');walk(50);ck(f'heading==={hold} && heldDirection()')
            tap('toggle');walk(20)
            tap('end');tap('ok');tap('journal');tap('archive')
            t.reload();tap('journal');tap('pastTab');t.locator('.mini').first.click()
            ck('phase==="done"&&pins.length===1&&!headUp')
            tap('north');settle();tap('fit');shot('390-heading-history');tapPin()
        else:
            settle(90)
            if w in (1280,844,568):shot(str(w)+'-heading-90')
        tap('north');settle();ck('!headUp&&angle===0')
        t.close()
    assert not requests
    print('PASS 6 layouts, offline simulation, 90/180/270 and wrap, touch/pinch, pin hit, history, detail sheets')
    t=page(stub=True)
    choice();tap('north');begin()
    t.evaluate("""window.clockFake=Date.now();Date.now=()=>clockFake;
      window.move=(x,y,dt=4,a=4,h=null,s=null)=>{
       clockFake+=dt*1000;
       watches.at(-1).a({timestamp:clockFake,coords:{latitude:35.68+y/111195,longitude:139.76+x/90320,accuracy:a,altitude:800,altitudeAccuracy:3,heading:h,speed:s}})
      }""")
    t.evaluate('move(0,0,1)');ck('heading===null&&angle===0')
    t.evaluate('move(8,0,6,4,90,1.3)');settle()
    ck('headingKind.includes("heading") && Math.abs(angle-90)<2')
    shot('390-relative-90')
    t.evaluate('move(9,0,8,4,270,0)');ck('Math.abs(heading-90)<2')
    t.evaluate('move(10,1,8,4,null,null)');ck('Math.abs(heading-90)<2 && heldDirection()')
    t.evaluate('move(11,0,2,90,270,1)');ck('Math.abs(heading-90)<2 && problem==="精度低下"')
    t.evaluate('move(1000,0,1,4,270,1)');ck('Math.abs(heading-90)<2&&problem==="位置飛び"')
    t.evaluate('move(10,1,5,4,null,null);move(10,10,8,4,null,null)')
    ck('headingKind.includes("測位点")');settle()
    assert not requests
    tap('sim');t.check('#allowMap');tap('apply');settle(90);t.wait_for_timeout(850)
    ck("bitmaps.size>0 && chosenLayer==='std'")
    def corners():
      ck("""(()=>{for(const [x,y] of [[1,1],[W-1,1],[1,H-1],[W-1,H-1],[W/2,H/2]]){
       const [a,b]=inverseXY(x-W/2,y-H/2),u=a+W/2,v=b+H/2;
       if(!visibleTiles.some(t=>u>=t.x-1e-6&&u<=t.x+t.side+1e-6&&v>=t.y-1e-6&&v<=t.y+t.side+1e-6&&bitmaps.has(t.key)))return false;
      }return true})()""")
      ck("""(()=>{const [x,y]=projection(fix.x,fix.y),[a,b]=inverseXY(x-W/2,y-H/2),u=a+W/2,v=b+H/2;
       const t=visibleTiles.find(t=>u>=t.x&&u<t.x+t.side&&v>=t.y&&v<t.y+t.side);
       if(!t)return false;
       const [,z,x0,y0]=t.key.split('/'),n=2**Number(z),[mx,my]=merc(fix.lat,fix.lon);
       return Math.abs(Number(x0)+(u-t.x)/t.side-mx*n)<1e-6&&Math.abs(parseInt(y0)+(v-t.y)/t.side-my*n)<1e-6})()""")
    for a in (90,45,180,270):
        settle(a);t.wait_for_timeout(900);corners()
        if a==90:shot('390-standard-90-TEST-TILES')
    tap('sim');t.select_option('#layer','pale');tap('apply');settle(90);t.wait_for_timeout(950);corners();shot('390-pale-90-TEST-TILES')
    tap('sim');tap('stopMap');tap('close');n=len(requests);settle(180);t.wait_for_timeout(300);tap('fit');ck('!bitmaps.size&&!chosenLayer')
    assert len(requests)==n and set(requests)=={'std','pale'}
    tap('end');tap('ok');ck('watchId===null&&localStorage.length===0&&sessionStorage.length===0')
    t.close()
    assert not faults,faults
    print('PASS heading API/fallback, stationary/poor/jump, relative map, rotated XYZ/four corners, permission revocation, no storage or JS errors')
