"""Run using Python 3 + Playwright. No machine data or network."""
import os, tempfile, hashlib, json, time, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).parent).resolve()
SHOTS=Path(os.environ.get("SHOTS","shots")); SHOTS.mkdir(exist_ok=True)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with sync_playwright() as w, tempfile.TemporaryDirectory() as temp:
 b=w.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,args=['--no-sandbox','--disable-background-networking'])
 c=b.new_context(viewport={'width':1440,'height':950},locale='ja-JP',offline=True)
 p=c.new_page(); p.set_default_timeout(3500)
 errors=[];outside=[];messages=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('console',lambda m:print('Startup diagnostic',m.text,flush=True) if m.text.startswith('Startup failed:') else None)
 p.on('request',lambda r:outside.append(r.url.split(':')[0]) if not r.url.startswith(('file:','data:','blob:')) else None)
 p.on('dialog',lambda d:(messages.append(d.type),d.accept()))
 p.add_init_script("""Object.defineProperty(navigator,'geolocation',{get(){throw Error('GPS prohibited')}})""")
 def shot(n):
  p.wait_for_timeout(150);p.screenshot(path=str(SHOTS/(n+'.png')))
 def click(a,v=None):
  s='[data-a="'+a+'"]'+('' if v==None else '[data-v="'+str(v)+'"]')
  p.locator(s).first.click()
 E=p.evaluate
 def until(expr):
  for i in range(70):
   if E(expr):return
   p.wait_for_timeout(75)
  raise AssertionError([expr,E("[rows.length,job,refs.length,db.duplicates,thumbs.size]"),messages,errors])
 def wait():
  try:p.wait_for_selector('.card',timeout=15000)
  except Exception:
   print('Startup diagnostics',E('[document.getElementById("status").textContent,typeof db,typeof state,typeof storageBlocked,typeof bootStage==="undefined"?"not loaded":bootStage,pics.length,document.querySelectorAll(".card").length]'),errors,flush=True);raise
 ts=time.monotonic();p.goto((ROOT/'index.html').as_uri());wait()
 print('Startup ms',round((time.monotonic()-ts)*1000),'Chromium',b.version,flush=True)
 assert E("[rows.length,db.groups.length,db.duplicates,db.pairCount,db.groups.filter(dateAlert).reduce((s,g)=>s+g.items.length,0),rows.filter(p=>p.offset).length,...['DC-G9M2','EOS Kiss X5','EOS Kiss X2'].map(c=>rows.filter(p=>p.camera===c).length)]")==[5144,3231,2,1913,128,4534,4534,539,71]
 assert E("[PUBLIC.length,GUIDE.size,new Set(PUBLIC.map(b=>b.caseId).filter(Boolean)).size]")==[938,141,67]
 shot('01-days')
 for width in (1100,1280,1440,1920):
  p.set_viewport_size({'width':width,'height':900})
  assert E("[...document.querySelectorAll('aside,main,section,body')].every(x=>x.scrollWidth<=x.clientWidth+1)"),width
 p.set_viewport_size({'width':1440,'height':950})
 click('area','day');p.locator('#areaMap').click(position={'x':190,'y':110});p.fill('#placeName','合成の森');shot('02-map');click('newPlace')
 assert E("dayGroups().every(g=>place(g).name==='合成の森')")
 click('time','pm');assert E('visible().length>0&&visible().every(g=>g.time>="12:00")&&checks.size===0');p.locator('#all').click();click('area','selection');click('assign',1);click('resetView')
 assert E("new Set(dayGroups().map(placeId)).size") ==2
 click('area','one');click('assign',0)
 assert E("placeId(group(selected))===0&&placeId(dayGroups()[1])===3")
 click('match');shot('03-compare');assert E("candidates[0].grade")== '完全一致'
 click('reject');assert E('candidates.length===0');click('resetDeny');click('approve');assert E('!!state.links[selected]')
 click('observe','one');p.fill('#count','3');p.fill('#note','合成 <img src=x>');shot('04-observe');click('saveObs')
 assert E("db.obs.get(selected).name==='ベニテングタケ'&&db.obs.get(selected).count===3")
 click('view','連写');click('burst');assert E('checks.size')==7
 click('observe','selection');p.fill('#species','ムラサキシメジ');click('saveObs')
 assert E("db.obs.get(selected).ids.length===7")
 click('tab',1);p.fill('#oreg','合成 <');assert p.locator('.result').count()==1
 shot('05-observations');click('resetObs');click('tab',2);shot('06-places');click('seePlace',3);assert p.locator('.result').count()>=1
 click('tab',3);shot('07-review');click('tab',0);click('view','すべて')
 key=E('localStorage.getItem(KEY)');p.reload();wait();assert E("localStorage.getItem(KEY)")==key
 assert E("placeId(dayGroups()[0])===0&&db.obs.get(dayGroups()[12].id).ids.length===7")
 print('PASS scale, 4 PC widths, bulk/slot/single areas, favorites, reject/reinstate/approve, burst + stack one observation, count, search, reload',flush=True)
 click('files');click('unpair');assert E('db.pairCount===1912')
 p.locator('.card input').nth(4).click();click('exclude');click('view','除外');assert p.locator('.card').count()==1
 p.locator('.card input').first.click();click('exclude');click('view','すべて')
 old=E('current');p.locator('.card input').nth(5).click();click('move');p.check('#separate');click('applyDay');assert E("dayGroups().length===1")
 click('editDay');p.select_option('#dest',old);click('applyDay');assert E('current')==old
 click('filter','日時注意');p.locator('.day').first.click();origin=E("group(selected).date||group(selected).p.date")
 click('editDay');p.fill('#newDay','2024-03-09');p.check('#correct');click('applyDay');assert E("group(selected).p.date")==origin and E('current')=='2024-03-09'
 print('PASS unpair, exclude/restore, split/merge, date correction retains original',flush=True)
 print('GPS',E("""() => {const t={date:'2025-01-01T01:00:00',offset:'+09:00'},a={...t,lat:1,lon:1,segment:1,accuracy:8},b={...a,date:'2025-01-01T01:01:00',lat:1.001};let v=[b,{...b,paused:true},{...b,segment:2},{...b,date:'2025-01-01T01:05:00'},{...b,accuracy:90}].map(x=>!!trackCandidate(t,[a,x]));if(String(v)!=='true,false,false,false,false')throw Error();return v}"""),flush=True)
 results=E("""async()=>{let results={};for(let test of ['same','resize','crop','color','different','burst']){let n=0,fp=0;for(let i=0;i<16;i++){
 let src=new Image();src.src=pics[test==='different'?(i+1)%16:i];await src.decode();let c=canvas(210,140),x=c.getContext('2d'),r=test==='crop'?.10:0;
 if(test==='color')x.filter='brightness(1.15) contrast(1.05) saturate(1.3)';
 x.drawImage(src,src.width*r,src.height*r,src.width*(1-2*r),src.height*(1-2*r),0,0,210,140);if(test==='burst'){x.fillStyle='white';x.fillRect(50,40,7,7)}
 let ref=test==='same'?demoFP[i]:await fingerprint(await new Promise(r=>c.toBlob(r,'image/jpeg',.74)));
 let m=compare(demoFP[i],ref);n+=m.grade!=='不一致';fp+=m.grade==='完全一致';
 }results[test]=[n,fp]}return results}""")
 print("Match",results,flush=True)
 assert results['same']==[16,16] and results['different']==[0,0]
 assert all(results[k]==[16,0] for k in ('resize','color','crop','burst'))
 assert E("""() => {
  const bad=['{}','{"total_photos":5144}','[{"SourceFile":"readme.txt"}]'];return bad.every(x=>{try{manifest(x);return false}catch{return true}})&&
   !parseDate("2025:02:30 09:01:02").date && validOffset("bogus")===null
 }""")
 print("PASS malformed metadata, summary-only rejection",flush=True)

 mem=c.new_cdp_session(p);mem.send('Performance.enable')
 print('LARGE',E("""async()=>{const t=performance.now();const a=Array.from({length:51440},(_,i)=>({...rows[i%5144],id:'k'+i,path:Math.floor(i/5144)+'/'+rows[i%5144].file,sha:null}));const z=organize(a,init());let dt=performance.now()-t;if(z.groups.length!==32310)throw Error('scale');
 let k=performance.now();isDemo=false;rows=a;state=init();rebuild();goDay(db.days[0]);await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return [Math.round(dt),Math.round(performance.now()-k),document.querySelectorAll('.card').length]}"""),flush=True)
 print('JS heap snapshot MiB',round(mem.send('Runtime.getHeapUsage')['usedSize']/1048576,2),flush=True)
 p.reload();wait()
 snapshot=E('localStorage.getItem(KEY)')
 p.locator('#read').click();shot('08-import');click('close')
 # Schema matches Preview 3 photo_scan.open_db. No real database or photo is used.
 import sqlite3
 dbfile=Path(temp)/'private.sqlite3'
 conn=sqlite3.connect(dbfile)
 conn.execute('CREATE TABLE IF NOT EXISTS photos(path TEXT PRIMARY KEY, stem TEXT NOT NULL,kind TEXT NOT NULL,size INTEGER,mtime INTEGER,seen INTEGER,status TEXT,sha TEXT,lat REAL,lon REAL,alt REAL,date TEXT,offset TEXT,model TEXT,format TEXT,exif INTEGER,warning INTEGER)')
 conn.execute('ALTER TABLE photos ADD COLUMN subsec TEXT')
 conn.execute('ALTER TABLE photos ADD COLUMN hints TEXT')
 for r in E("demo()"):
  conn.execute('insert into photos values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(r['file'],r['file'].split('.')[0],r['kind'],200,2,1900000000000000000,'ok',hashlib.sha256(r['sha'].encode()).hexdigest(),1.2,2.3,4.5,r['date'],r['offset'],r['camera'],'',1,0,'00','{}'))
 conn.commit();conn.close()
 dbhash=digest(dbfile)
 p.set_input_files('#datafile',dbfile);until('!isDemo&&!job&&rows.length===5144')
 assert E("rows.every(x=>!('lat' in x)&&!('lon' in x)&&!('alt' in x))&&db.pairCount===1913&&db.duplicates===2")
 assert digest(dbfile)==dbhash and E("localStorage.getItem(KEY)")==snapshot
 print('PASS Preview 3 SQLite 5144 rows, location fields discarded, original DB unchanged',flush=True)
 p.reload();wait()
 # Check a malformed SQLite header without allowing an unsupported schema.
 assert E("() => {try{preview3(new ArrayBuffer(512));return false}catch{return true}}")
 sample=ROOT/'sample.csv';before=digest(sample);p.set_input_files('#datafile',sample);until('!job&&!isDemo')
 assert E("[rows.length,db.groups.length,db.pairCount]")==[6,5,1]
 click('match');assert E("candidates.length>0&&candidates.every(b=>b.grade==='日付のみ')");shot('09-date-only');click('close')
 assert not E('Object.keys(state.links).length')
 assert E("""() => {let a=manifest(JSON.stringify({schema:'kinoko-photo-review-v1',synthetic:true,photos:[{id:'a'.repeat(64),camera:'demo',date:'2020-01-01T11:00:00',kind:'RAW',lat:1,lon:1,alt:1}]}));return a.length===1&&!('lat' in a[0])&&!('alt' in a[0])}""")
 import base64
 jpg=base64.b64decode(E("pics[0].split(',')[1]")); src=Path(temp)/'sample';src.mkdir();(src/'P1010001.JPG').write_bytes(jpg);(src/'test.jpg').write_bytes(jpg)
 pub=Path(temp)/'catalog';pub.mkdir();(pub/E("PUBLIC[0].url.split('/').pop()")).write_bytes(jpg)
 original={x:digest(x) for x in Path(temp).rglob('*') if x.is_file()}
 p.set_input_files('#directory',src);until("!job&&rows.length===7")
 p.set_input_files('#published',pub);until('!job&&refs.length===1')
 p.locator('#read').click();click('scan');until("!job&&db.duplicates===1")
 E("goDay('2026-08-01')");until("thumbs.size>0")
 click('match');assert E("candidates[0].grade==='完全一致'");shot('10-local-compare');click('approve');click('area','day');click('assign',2)
 assert E("localStorage.getItem(KEY)")==snapshot
 assert all(digest(x)==h for x,h in original.items()) and digest(sample)==before
 assert E("document.querySelectorAll('img[src^=http]').length===0&&document.querySelectorAll('a[href]').length===0")
 p.reload();wait();assert E('isDemo&&rows.length===5144') and E('localStorage.getItem(KEY)')==snapshot
 assert not errors and not outside and 'alert' not in messages,(errors,outside,messages)
 print('PASS offline CSV, Preview3 JSON stripping GPS, folder attachment, exact SHA pair, thumbnail, immutable inputs, temporary actions did not change demo storage, no external requests, no page errors',flush=True)
 b.close()

 profile=Path(temp)/'profile'
 def fresh():
  context=w.chromium.launch_persistent_context(str(profile),executable_path=os.getenv('CHROMIUM') or None,offline=True,args=['--no-sandbox'])
  t=context.pages[0];t.goto((ROOT/'index.html').as_uri());t.wait_for_selector('.card',timeout=8000);return context,t
 ctx,t=fresh();t.locator('[data-a=area][data-v=day]').click();t.locator('[data-a=assign][data-v="0"]').click();ctx.close()
 ctx,t=fresh();assert t.evaluate("placeId(dayGroups()[0])===0");ctx.close()
 print('PASS cold Chromium process restart with same file path/profile (synthetic location assignment)')
