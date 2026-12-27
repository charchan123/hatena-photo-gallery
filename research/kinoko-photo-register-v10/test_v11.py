"""Run on disposable Chromium, generated fixtures only. Screenshots also document the workflow."""
import os,sys,hashlib,json,time
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).parent.resolve()
SHOTS=Path(os.environ.get('SHOTS','shots11'));SHOTS.mkdir(parents=True,exist_ok=True)
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,args=['--no-sandbox','--disable-background-networking'])
 c=b.new_context(viewport={'width':1440,'height':950},offline=True,locale='ja-JP')
 p=c.new_page();p.set_default_timeout(6000);errors=[];outside=[];dialogs=[]
 p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:outside.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
 p.on('dialog',lambda d:(dialogs.append(d.type),d.accept()))
 E=p.evaluate
 def click(a,v=None,root=''):
  p.locator(root+' [data-a="'+a+'"]'+('' if v is None else '[data-v="'+str(v)+'"]')).first.click()
 def shot(n):p.screenshot(path=str(SHOTS/(n+'.png')))
 def check(expr,label):
  assert E(expr),label;print('PASS',label,flush=True)
 def allsel():p.locator('#all').click()
 p.goto((ROOT/'index.html').as_uri());p.wait_for_selector('.card')
 check('rows.length===5144&&db.groups.length===3231&&db.pairCount===1913','fixture scale')
 for width in (1100,1280,1440,1920):
  p.set_viewport_size({'width':width,'height':950});check("[...document.querySelectorAll('header,aside,main,section,body')].every(x=>x.scrollWidth<=x.clientWidth+1)",f'layout {width}')
 p.set_viewport_size({'width':1440,'height':950});shot('01-explore')
 # known all-unregistered fixture; enforce existing observations empty on target
 check('dayGroups().every(g=>placeId(g)===null&&!db.obs.has(g.id))','initial unregistered day')
 allsel();check('checks.size===32&&selectionIds().length===32','all pages')
 click('page',1,'#topPager');check('page===1&&checks.size===32','top pager cross-page selection')
 click('page',1,'#bottomPager');check('page===2&&checks.size===32','bottom pager')
 click('slot');p.fill('#timeFrom','07:00');p.fill('#timeTo','09:00');click('applyTime');check('visible().length>0&&visible().every(g=>g.time.slice(0,5)>="07:00"&&g.time.slice(0,5)<="09:00")','custom time interval');click('time','pm');check('page===0&&checks.size===0&&visible().length>0&&visible().every(g=>g.time>="12:00")','filter clears selection and filters cards')
 allsel();E('checks.add(dayGroups()[0].id)');check('selectionIds().length===visible().length','hidden selection fenced at action boundary');shot('02-time-filter');click('area','selection');shot('04-select-location');click('assign',-1)
 check('dayGroups().filter(g=>g.time>="12:00").every(g=>placeId(g)===-1&&placeBasis(g)==="時間帯")&&dayGroups().filter(g=>g.time<"12:00").every(g=>placeId(g)===null)','time assignment excludes hidden and unknown distinct')
 click('resetView');click('view','場所未登録');check('visible().every(g=>placeId(g)===null)&&visible().length>0','unregistered filter');shot('03-unregistered')
 click('pageSelect');check('checks.size===Math.min(15,visible().length)','page selection')
 click('clear');click('resetView')
 click('area','day');click('assign',0);check('dayGroups().some(g=>placeId(g)===0)&&dayGroups().some(g=>placeId(g)===-1)&&dayGroups().every(g=>!db.obs.has(g.id))','day assignment preserves override independent of discoveries')
 click('tab',2);p.fill('#placeSearch','コナラ');check('document.getElementById("placeList").textContent.includes("1件")','place normalized search');click('placePhotos',0);check('document.getElementById("placePhotos").textContent.includes("組")','location-only records visible')
 click('tab',0);click('resetView');click('area','one');click('assign',2);check('placeBasis(group(selected))==="個別"','single override')
 # group create with preview/remove
 p.locator('.card input').nth(0).click();p.locator('.card input').nth(1).click();p.locator('.card input').nth(2).click();click('observe','selection');check('document.querySelectorAll(".memberCard img").length===3','group preview')
 p.locator('.member').nth(2).uncheck();check('document.getElementById("obsSummary").textContent.includes("2組")','preview removal')
 p.fill('#species','ベニテングタケ');shot('05-new-discovery');click('saveObs')
 oid=E('db.obs.get(dayGroups()[0].id).id');check('db.obs.get(dayGroups()[0].id).ids.length===2&&db.obs.get(dayGroups()[0].id).count===null','two groups one discovery')
 p.locator('.card input').nth(2).click();click('addObs','selection');p.fill('#addSearch','べに');click('chooseObs',oid);shot('06-add-discovery');click('saveObs');check('db.obs.get(dayGroups()[0].id).ids.length===3','explicit add')
 click('observe','edit','#right');p.locator('.member').nth(1).uncheck();click('saveObs');check('db.obs.get(dayGroups()[0].id).ids.length===2&&!db.obs.has(dayGroups()[1].id)','detach')
 # exclusion and restoration
 p.locator('.card input').nth(1).click();click('exclude');click('view','除外');check('visible().length===1','excluded');allsel();click('exclude');click('resetView');check('dayGroups().length===32&&!Object.keys(state.exclude).length','restore')
 click('match');shot('07-blog-match');click('approve');check('state.links[selected]&&db.obs.get(selected).name==="ベニテングタケ"','match retains existing name');click('match');click('unlink');check('!state.links[selected]','unlink')
 click('tab',1);p.fill('#oreg','べに');check('document.querySelectorAll(".result").length>0','hiragana partial match');shot('09-kana-search');p.fill('#oreg','ベニ');n=E('document.querySelectorAll(".result").length');p.fill('#oreg','ﾍﾞﾆ');check(f'document.querySelectorAll(".result").length==={n}','halfwidth match')
 p.locator('#oreg').focus();E("""()=>{const el=$('oreg');el.dispatchEvent(new CompositionEvent('compositionstart'));el.value='て';el.dispatchEvent(new InputEvent('input',{isComposing:true}));}""");check('document.activeElement.id==="oreg"&&oreg==="ﾍﾞﾆ"','IME composition focus preserved');E("""()=>{const el=$('oreg');el.value='てんぐ';el.dispatchEvent(new CompositionEvent('compositionend'));}""");check('oreg==="てんぐ"&&document.activeElement.id==="oreg"','IME commit')
 click('tab',0);p.locator('.card input').nth(3).click();snapshot=E('[current,selected,page,timeMode,[...checks]]');click('tab',4);shot('10-guide');click('guideBack');assert E('[current,selected,page,timeMode,[...checks]]')==snapshot;print('PASS guide return preserves selection and page',flush=True)
 click('filter','日時注意');p.locator('.day').first.click();click('confirmDate');check('state.corrected[selected]===current&&!dateAlert(group(selected))','single date confirmation');original=E('group(selected).p.date');click('editDay');p.fill('#newDay','2024-03-09');p.check('#correct');shot('08-date');click('applyDay');assert E('group(selected).p.date')==original;check('current==="2024-03-09"&&!dateAlert(group(selected))','date correction')
 # sample UI and persistence
 saved=E('localStorage.getItem(KEY)');p.locator('#read').click();click('sample');p.wait_for_selector('.card');
 for _ in range(100):
  if E('!job&&!isDemo&&rows.length===6'):break
  p.wait_for_timeout(50)
 check('db.groups.length===5&&db.pairCount===1','embedded sample');click('match');check('!document.querySelector("[data-a=approve]")','date only blocked');click('close');assert E('localStorage.getItem(KEY)')==saved
 p.reload();p.wait_for_selector('.card');assert E('localStorage.getItem(KEY)')==saved
 # old key migration, invalid data protection and source preservation
 E('let legacy=JSON.parse(localStorage.getItem(KEY));delete legacy.placeSources;localStorage.setItem(OLDKEY,JSON.stringify(legacy));localStorage.removeItem(KEY)');p.reload();p.wait_for_selector('.card')
 old=E('localStorage.getItem(OLDKEY)');p.locator('#read').click();click('migrate');check('state.moves&&Object.keys(state.moves).length>0','legacy migration');assert E('localStorage.getItem(OLDKEY)')==old
 before=E('localStorage.getItem(KEY)');E('localStorage.setItem(OLDKEY,"{}")');p.locator('#read').click();click('migrate');assert E('localStorage.getItem(KEY)')==before;click('close');print('PASS invalid migration preserves edits',flush=True)
 p.locator('#read').click();with_download=p.expect_download()
 with with_download as download:
  click('backup')
 f=download.value;backup=SHOTS.parent/'demo-backup.json';f.save_as(backup)
 assert json.loads(backup.read_text())['format']=='kinoko-demo-edits-1'
 click('close');E('state.days[current]={place:2};save()');assert E('localStorage.getItem(KEY)')!=before;p.set_input_files('#backupfile',backup)
 for _ in range(100):
  if E('localStorage.getItem(KEY)')==before:break
  p.wait_for_timeout(50)
 assert E('localStorage.getItem(KEY)')==before;print('PASS backup export/import',flush=True)
 assert not errors and not outside and 'alert' not in dialogs,(errors,outside,dialogs)
 print('PASS all v1.1 checks; external requests 0; JS errors 0',flush=True)
 b.close()
