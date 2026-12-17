"""Chromium synthetic/offline regression. No actual photo, GPS, maps or sensor use."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, os, time
P=Path(__file__).parent
URL=(P/'kinoko-gps-preview-v593.html').resolve().as_uri()
shots=P/'screens';shots.mkdir(exist_ok=True)
def ck(t,expr):assert t.evaluate(expr),expr
def page(b,w,h):
    t=b.new_page(viewport={'width':w,'height':h},has_touch=True,locale='ja-JP',device_scale_factor=1)
    errs=[];requests=[]
    t.on('pageerror',lambda e:errs.append(str(e)))
    t.route('**/*',lambda r:r.continue_() if r.request.url==URL else (requests.append(r.request.url),r.abort())[-1])
    t.context.set_offline(True);t.goto(URL);t.wait_for_selector('#cards .card')
    return t,errs,requests
def no_overflow(t):ck(t,'document.documentElement.scrollWidth<=innerWidth+1')
def shot(t,name):t.screenshot(path=str(shots/(name+'.jpg')),type='jpeg',quality=85,full_page=False)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    print('Chromium',b.version)
    for w,h in [(320,568),(390,844),(768,1024),(1280,800),(844,390),(568,320)]:
        t,errs,req=page(b,w,h)
        no_overflow(t);ck(t,'sessions.length===6&&photos.size===25')
        ck(t,"sessions.filter(s=>s.day==='2025-10-12').length===2")
        ck(t,"sessions.some(s=>s.day==='日時不明')")
        if w in (390,1280,844):shot(t,f'{w}-history')
        t.locator('#navHistory').click()
        t.evaluate("openSession(sessions.find(s=>s.kind==='photo'&&s.ids.includes('syn-001')).id)")
        no_overflow(t);ck(t,"groupPos(current).some(o=>o.pos.type==='B')&&groupPos(current).some(o=>o.pos.type==='D')")
        ck(t,"document.getElementById('trackNotice').textContent.includes('不明')")
        t.locator('#showCandidates').click()
        t.evaluate("selectPhoto('syn-001')")
        ck(t,"document.querySelector('.photo-row.selected')!==null")
        if w==390:shot(t,'390-photo-selected')
        t.evaluate('window.scrollTo(0,0)')
        if w in (390,1280,844):shot(t,f'{w}-detail')
        # tap Canvas pin using the actual on-screen position
        t.evaluate("selected=null;renderDetail()")
        xy=t.evaluate("()=>{let b=mapModels.get($('map')).hit.find(b=>b.items.some(o=>o.p.id==='syn-001')),r=$('map').getBoundingClientRect();return [r.left+b.x,r.top+b.y]}")
        t.locator('#map').scroll_into_view_if_needed()
        xy=t.evaluate("()=>{let b=mapModels.get($('map')).hit.find(b=>b.items.some(o=>o.p.id==='syn-001')),r=$('map').getBoundingClientRect();return [r.left+b.x,r.top+b.y]}")
        t.touchscreen.tap(*xy);ck(t,'selected!==null')
        t.locator('#navSpecies').click();no_overflow(t)
        t.locator('#speciesSelect').select_option('タマゴタケ');ck(t,"$('speciesInfo').textContent.includes('位置')")
        if w in (390,1280):shot(t,f'{w}-species')
        t.locator('#navImport').click();no_overflow(t)
        if w==390:shot(t,'390-import')
        assert not errs and not req,(errs,req)
        t.close()
    t,errs,req=page(b,390,844)
    ck(t,"sessions.some(s=>groupPos(s).some(o=>o.pos.type==='C'))")
    ck(t,"(()=>{let p=photos.get('syn-003'),log=clone(D.track);if(!trackCandidate(p,log))return false;log[1].paused=true;if(trackCandidate(p,log))return false;log[1].paused=false;log[1].segment=2;if(trackCandidate(p,log))return false;log[1].segment=1;log[1].accuracy=80;return !trackCandidate(p,log)})()")
    ck(t,"sessions.some(s=>groupPos(s).some(o=>o.pos.type==='E'))")
    ck(t,"groupPos(sessions.find(s=>s.ids.includes('syn-002'))).find(o=>o.p.id==='syn-002').p.alt===null")
    # reimport and filters
    t.locator('#reimport').click();ck(t,'sessions.length===6&&photos.size===25')
    t.locator('#year').select_option('2024');ck(t,"$('cards').children.length===1");t.locator('#year').select_option('')
    t.evaluate("openSession(sessions.find(s=>s.ids.includes('syn-001')).id)")
    t.locator('#editSession').click();t.locator('#dialogBody input').nth(0).fill('編集済み探索');t.locator('#dialogBody textarea').fill('合成メモ');t.locator('#dialogOk').click();ck(t,"current.name==='編集済み探索'&&current.memo==='合成メモ'")
    t.locator('#photoList input').first.check();t.locator('#split').click();ck(t,'sessions.length===7')
    t.locator('#merge').click();t.evaluate("document.querySelector('#dialogBody select').value=sessions.find(s=>s.name.includes('（分割）')).id");t.locator('#dialogOk').click();ck(t,'sessions.length===6')
    t.on('dialog',lambda d:d.accept())
    t.locator('#photoList input').first.check();t.locator('#exclude').click();ck(t,'excluded.size===1')
    t.locator('#photoAdd').click();t.locator('#dialogBody input').first.check();t.locator('#dialogOk').click();ck(t,'excluded.size===0')
    t.locator('#detailFav').click();t.locator('#back').click();t.locator('#save').click();t.reload();ck(t,"sessions.some(s=>s.name==='編集済み探索'&&s.favorite)")
    ck(t,'photos.size===25&&new Set(sessions.flatMap(s=>s.ids)).size===25')
    t.locator('#navImport').click();t.locator('#clockOffset').fill('30');t.locator('#rebuild').click();ck(t,'Object.values(corrections).includes(30)')
    # Known-timezone mismatch/clock gap: no C candidate; D has no coords.
    ck(t,"(()=>{let p={id:'x',date:'2025-10-12T09:00:00',offset:null,camera:'x',region:'架空地域'},q={id:'y',lat:1,lon:2,date:p.date,offset:null,camera:'y'};let v=calcPosition(p,[q]);return v.type==='D'&&!gps(v)})()")
    # private manifest simulated, malicious fields stripped; no localStorage mutation
    t.locator('#navImport').click();t.locator('#confirmPrivate').check();before=t.evaluate('localStorage.getItem(key)')
    private=dict(schema='kinoko-photo-review-v1',synthetic=False,photos=[dict(id='a'*64,date='2025-10-12T09:00:00',offset='+09:00',lat=1.2,lon=2.3,alt=None,camera='MOCK',kind='RAW',names=['untrusted'],thumb='https://example.invalid/image',region='untrusted'),dict(id='b'*64,date=None,lat=None,lon=None,kind='JPEG')])
    def upload():t.locator('#privateFile').set_input_files({'name':'PRIVATE-review.json','mimeType':'application/json','buffer':json.dumps(private).encode()})
    upload();t.wait_for_function("()=>mode==='private'");ck(t,"photos.size===2&&sessions.length===2&&$('save').disabled&&!photos.get('"+'a'*64+"').names.length")
    ck(t,"!save()")
    t.locator('#navImport').click();upload();t.wait_for_function("()=>activePage==='history'");ck(t,'photos.size===2&&sessions.length===2')
    assert t.evaluate('localStorage.getItem(key)')==before
    t.locator('#navImport').click();t.locator('#discardPrivate').click();ck(t,"mode==='demo'&&photos.size===25")
    assert not errs and not req,(errs,req)
    t.close()
    # Large data (20k synthetic records, no images) grouping/paging and filter/resume memory boundary
    t,errs,req=page(b,1280,800)
    result=t.evaluate("""()=>{let start=performance.now();mode='private';photos=new Map();sessions=[];excluded.clear();corrections={};for(let i=0;i<20000;i++){let day=String(i%28+1).padStart(2,'0'),p={id:i.toString(16).padStart(64,'0'),date:'2025-10-'+day+'T09:00:00',offset:'+09:00',lat:i%3===0?1:null,lon:i%3===0?2:null,alt:null,camera:'MOCK',names:[]};photos.set(p.id,p)}sessions=groupIds([...photos.keys()]);show('history');return {ms:Math.round(performance.now()-start),groups:sessions.length,cards:$('cards').children.length}}""")
    assert result['groups']==28 and result['cards']==12,result
    print('20,000 metadata records grouped/rendered:',result)
    assert not errs and not req
    b.close()
print('PASS six layouts, offline, grouping, provenance, pin tap, filters, edit, split/merge, exclusion/add, demo save/restore, private no persistence, 20k metadata')
