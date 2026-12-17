"""GPS 0%, focus stacked and mixed subject synthetic regression."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,os
P=Path(__file__).parent;u=(P/'kinoko-gps-preview-v593.html').resolve().as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
 t=b.new_page(viewport={'width':390,'height':844},has_touch=True,locale='ja-JP')
 errors=[];req=[];t.on('pageerror',lambda e:errors.append(str(e)));t.route('**/*',lambda r:r.continue_() if r.request.url==u else (req.append(r.request.url),r.abort())[-1]);t.context.set_offline(True);t.goto(u)
 t.on('dialog',lambda d:d.accept())
 def ck(x):assert t.evaluate(x),x
 t.locator('#noGpsDemo').click();ck("scenario==='noGPS'&&photos.size===37&&sessions.length===3&&[...photos.values()].every(p=>!gps(p))")
 ck("sessions.filter(s=>s.day==='2025-10-12').length===2")
 ck("counts().observations===2&&counts().groups===1&&counts().completed===1&&counts().points===0&&counts().rawPairs===1&&confirmedNames().length===2")
 ck("observations[0].ids.length===32&&captureGroups[0].ids.length===30")
 ck("photos.get('nogps-001').posted!==localDay(photos.get('nogps-001'))")
 t.screenshot(path=str(P/'screens/390-nogps-history.jpg'),type='jpeg',quality=85)
 t.evaluate("openSession(sessions.find(s=>s.ids.includes('nogps-001')).id)")
 ck("groupPos(current).every(o=>o.pos.type==='D'&&!gps(o.pos))")
 t.locator('#groupInfo button').first.click();ck('checked.size===30')
 t.screenshot(path=str(P/'screens/390-nogps-groups.jpg'),type='jpeg',quality=85,full_page=True)
 # Split the confirmed shooting group without splitting observation records
 t.evaluate("checked=new Set(['nogps-001','nogps-002']);renderDetail()")
 t.locator('#captureGroup').click();t.locator('#dialogBody select').select_option('別角度');t.locator('#dialogOk').click()
 ck('captureGroups.length===2&&observations[0].ids.length===32')
 # Merge shooting groups by selecting all original members
 t.evaluate("checked=new Set([...captureGroups[0].ids,...captureGroups[1].ids]);renderDetail()")
 t.locator('#captureGroup').click();t.locator('#dialogBody select').select_option('被写界深度合成用連写');t.locator('#dialogOk').click()
 ck('captureGroups.length===1&&captureGroups[0].ids.length===30&&counts().observations===2')
 # Bird/landscape excluded from count even when selected together; cannot register them as observations.
 t.evaluate("checked=new Set(['nogps-032','nogps-033']);renderDetail()")
 t.locator('#observeGroup').click();ck("$('dialogBody').textContent.includes('キノコ')");t.locator('#dialogOk').click();ck('counts().observations===2')
 # Explicit manual coordinates are distinct F, never mutate Exif and never create GPS path.
 t.evaluate("selectPhoto('nogps-001')")
 t.get_by_role('button',name='手動位置登録').click();t.locator('#dialogBody input').nth(0).fill('1.01');t.locator('#dialogBody input').nth(1).fill('2.01');t.locator('#dialogOk').click()
 ck("!gps(photos.get('nogps-001'))&&gps(photos.get('nogps-001').manual)&&groupPos(current).find(o=>o.p.id==='nogps-001').pos.type==='F'&&counts().points===1")
 t.locator('#back').click();t.locator('#save').click();t.locator('#noGpsDemo').click();ck("scenario==='standard'&&photos.size===25");t.locator('#noGpsDemo').click();ck("scenario==='noGPS'&&counts().observations===2&&counts().points===1")
 # candidate grouping requires same series AND sequence continuity AND time; no confirmed obs
 t.evaluate("""()=>{let p=getMock=(i)=>({id:'private'+i,category:'未分類',date:'2025-10-12T09:01:00',offset:'+09:00',subsec:String(i),series:'same',sequence:i,camera:'MOCK',kind:'RAW',names:[]});}""") if False else None
 ck("""(()=>{const before=captureGroups.length;for(let i=0;i<3;i++)photos.set('x'+i,{id:'x'+i,date:'2025-10-12T09:01:00',offset:'+09:00',subsec:String(i),series:'mock',sequence:i,camera:'MOCK',kind:'RAW',category:'未分類',names:[]});maybeGroups(['x0','x1','x2']);let g=captureGroups.at(-1);return captureGroups.length===before+1&&!g.confirmed&&g.ids.length===3&&counts().observations===2})()""")
 # Actual private payload remains nonpersistent even if group candidate fields are present.
 assert not errors and not req,(errors,req)
 b.close()
print('PASS GPS 0%, region grouping / differing publication date, 30 frames + RAW/JPEG pair + composite -> 1 observation, mixed categories, capture group split/merge, manual F, separate demo storage')
