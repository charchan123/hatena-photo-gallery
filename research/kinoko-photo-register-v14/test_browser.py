import time
def wait(page,expr,timeout=12000):
 end=time.monotonic()+timeout/1000
 while time.monotonic()<end:
  try:
   if page.evaluate(expr):return
  except Exception as e:
   if 'destroyed' not in str(e) and 'context' not in str(e):raise
  page.wait_for_timeout(75)
 raise RuntimeError(expr+' '+page.locator('body').inner_text()[:180]+' '+page.locator('#vaultMsg').first.inner_text(timeout=400) if page.locator('#vaultMsg').count() else expr)
"""Independent offline Chromium acceptance; all edit actions synthetic."""
from pathlib import Path
import secrets
pw=secrets.token_urlsafe(24)
import json,os,tempfile
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).parent.resolve()
SHOTS=Path(os.getenv('SHOTS','shots12'));SHOTS.mkdir(parents=True,exist_ok=True)
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,args=['--no-sandbox','--disable-background-networking'])
 c=b.new_context(viewport={'width':1440,'height':950},offline=True,locale='ja-JP')
 p=c.new_page();p.set_default_timeout(10000);errors=[];outside=[];console=[]
 p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:outside.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
 p.on('console',lambda m:console.append(m.text) if m.type=='error' else None);p.on('dialog',lambda d:d.accept())
 p.add_init_script("Object.defineProperty(navigator,'geolocation',{get(){throw Error('GPS prohibited')}})")
 E=p.evaluate
 def click(a,v=None,root=''):
  p.locator(root+' [data-act="'+a+'"]'+('' if v is None else '[data-arg="'+str(v)+'"]')).first.click()
 def check(expr,label):
  assert E(expr),label;print('PASS',label,flush=True)
 def shot(n):
  p.wait_for_timeout(120);p.screenshot(path=str(SHOTS/(n+'.png')))
 p.goto((ROOT/'index.html').as_uri());p.wait_for_selector('.card')
 check('!isSynthetic&&rows().length===938&&S().snapshot.articles.length===112','default public blog, no original folder requirement')
 check('document.querySelector("[data-act=place]").disabled&&localStorage.getItem(SKEY)===null','public readonly and no private persistence')
 for width in (1100,1280,1440,1920):
  p.set_viewport_size({'width':width,'height':950})
  check("[...document.querySelectorAll('header,aside,main,section,body')].every(x=>x.scrollWidth<=x.clientWidth+2)",'layout '+str(width))
 p.set_viewport_size({'width':1440,'height':950});click('day','2026-09-19');shot('01-blog')
 check('document.querySelectorAll(".day").length>40&&document.querySelector("#right").textContent.includes("撮影時刻")','day list and date provenance')
 shot('02-date-list');p.locator('.card').nth(2).click();shot('03-name-detail')
 check('pcands(get(sel)).length>0&&document.querySelector("#right").textContent.includes("未確認")','public article place evidence')
 shot('04-place-candidate')
 click('filter','unregistered');check('effectiveVisible().every(p=>!pplace(p))','unregistered filter');shot('05-unregistered')
 click('tab',1);check('S().snapshot.proposals.length>0&&document.querySelectorAll(".proposal").length>0','discovery proposals');shot('06-proposal')
 click('proposal',E('S().snapshot.proposals[0].id'));check('document.querySelector("dialog").textContent.includes("未確定")','public proposal preview no merge');click('close')
 click('tab',0);click('filter','unknownDate');check('cur==="不明"&&effectiveVisible().length===30','unknown dates distinct')
 click('time','am');check('effectiveVisible().length===0','missing times cannot be morning guesses');click('clearFilters')
 click('tab',3)
 data=json.loads((ROOT/'public-snapshot.json').read_text())
 with tempfile.TemporaryDirectory() as temp:
  f=Path(temp)/'bad.json';bad=dict(data);bad['complete']=False;f.write_text(json.dumps(bad));p.set_input_files('#snapshotInput',f);p.wait_for_timeout(150);check('pending===null&&rows().length===938','malformed public snapshot rollback')
  f=Path(temp)/'same.json';f.write_text(json.dumps(data,ensure_ascii=False));p.set_input_files('#snapshotInput',f);p.wait_for_selector('[data-act=applyDiff]');check('pending.diff.add.length===0&&pending.diff.change.length===0','idempotent public snapshot preview');click('cancelDiff')
 click('tab',4);check("[...document.querySelectorAll('a')].some(a=>a.getAttribute('href')==='legacy/index.html')",'legacy tool entry');shot('08-original')
 click('tab',0);snapshot=E('[cur,sel,page,[...checks],time,view,query]');click('tab',5);shot('09-guide');click('guideBack');assert E('[cur,sel,page,[...checks],time,view,query]')==snapshot
 p.locator('#switchMode').click();p.fill('#vp',pw);p.fill('#vp2',pw);p.click('[data-vault=init]');wait(p,'isSynthetic')
 check('isSynthetic&&rows().length===34','separate synthetic mode');click('day','2030-06-01')
 click('selectAll');check('selectedRows().length===23','synthetic all page selection')
 click('pager',1);check('page===1&&selectedRows().length===23','cross-page selection');p.locator('main .page').last.locator('[data-act=pager][data-arg="-1"]').click()
 click('time','pm');check('selectedRows().length===0&&effectiveVisible().length>0&&effectiveVisible().every(p=>p.time>="12:00")','time hides and clears selected')
 click('selectAll');count=E('selectedRows().length');click('place','selected');p.click('.form14 summary');click('applyPlace',1,'dialog')
 check(f'Object.keys(edit().locations).length==={count}&&effectiveVisible().every(p=>pplace(p).place===1)','time assignment only visible')
 click('clearFilters');click('place','day');p.click('.form14 summary');click('applyPlace',0,'dialog');check('Object.values(edit().locations).some(x=>x.basis==="時間帯")&&Object.keys(edit().locations).length===23','day assignment preserves override')
 click('tab',2);check('document.querySelector(".locmap")!==null&&edit().groups.length===0','location map independent of discoveries')
 click('tab',0);p.locator('.photoCheck').nth(0).check();p.locator('.photoCheck').nth(1).check();click('group','new','main');click('saveGroup',root='dialog');check('edit().groups.length===1&&edit().groups[0].ids.length===2','group creation')
 click('clearChecks');p.locator('.photoCheck').nth(2).check();click('chooseGroup');click('addGroup',E('edit().groups[0].id'),'dialog');click('saveGroup',root='dialog');check('edit().groups[0].ids.length===3','group addition')
 click('clearChecks');p.locator('.card').nth(0).click();click('group',E('edit().groups[0].id'),'#right');p.locator('.gcheck').last.uncheck();click('saveGroup',root='dialog');check('edit().groups[0].ids.length===2','group detach')
 check("checks.size===0&&document.querySelector('[data-act=clearChecks]').disabled",'empty selection disables actions');p.locator('.photoCheck').nth(3).check();click('exclude');click('filter','excluded');check('effectiveVisible().length===1','exclude');click('selectAll');click('exclude');click('clearFilters');check('edit().excluded.length===0','restore excluded')
 click('tab',1);p.fill('#search','べに');check('document.activeElement.id==="search"&&query==="べに"','hiragana live search')
 p.fill('#search','ﾍﾞﾆ');check('document.activeElement.id==="search"&&NORM(query)==="べに"','halfwidth search')
 E("()=>{let el=$('search');el.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));el.value='て';el.dispatchEvent(new InputEvent('input',{isComposing:true,bubbles:true}))}");check('query==="ﾍﾞﾆ"&&document.activeElement.id==="search"','IME composing')
 E("()=>{let el=$('search');el.value='てんぐ';el.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true}))}");check('query==="てんぐ"&&document.activeElement.id==="search"','IME committed')
 p.fill('#search','');click('tab',4);click('linkRaw');check('rows().length===34&&Object.keys(edit().links).length===1','raw/jpeg matched without add');click('addRaw');check('rows().length===35&&edit().supplement','unpublished original supplement')
 click('tab',3);click('sampleDiff');check('pending.diff.add.length===1&&pending.diff.remove.length===1&&pending.diff.names.length===1','synthetic new edit delete difference');shot('07-diff')
 saved=E('JSON.stringify(edit())');click('applyDiff');check('S().snapshot.revision==="synthetic-2"&&S().archive["syn-photo-2"]','retired archive')
 assert E('JSON.stringify(edit())')==saved
 click('rollback');assert E('JSON.stringify(edit())')==saved;check('S().snapshot.revision==="synthetic-1"','rollback preserves edits')
 wait(p,"document.getElementById('vbar').textContent.includes('保存済み')");p.reload();p.wait_for_selector('.card');check('!isSynthetic&&rows().length===938','always public default after reload');p.locator('#switchMode').click();p.fill('#vp',pw);p.click('[data-vault=unlock]');wait(p,'isSynthetic');assert E('JSON.stringify(edit())')==saved;print('PASS synthetic state restore without public writes',flush=True)
 p.click('[data-vault=manage]')
 with p.expect_download() as d:p.click('[data-vault=download]')
 with tempfile.TemporaryDirectory() as tmp:
  f=Path(tmp)/'backup.kinoko';d.value.save_as(f);obj=json.loads(f.read_text());assert obj['purpose']=='backup';p.set_input_files('#vfile',f);p.fill('#backPass',pw);p.click('[data-vault=restore]');wait(p,"document.querySelector('#vaultMsg')?.textContent.includes('復元完了')");assert E('JSON.stringify(edit())')==saved
 print('PASS synthetic backup/restore',flush=True)
 p.goto((ROOT/'kinoko-photo-register-v1.4-report.html').as_uri());p.wait_for_selector('h1')
 for width in (390,768,1280):
  p.set_viewport_size({'width':width,'height':844});check("document.documentElement.scrollWidth<=innerWidth+1",'report responsive '+str(width))
 p.set_viewport_size({'width':390,'height':844});shot('10-report-mobile')
 assert not errors and not outside and not console,(errors,outside)
 print('PASS no external requests, no JS page errors; console errors',console[:3],flush=True)
 b.close()
