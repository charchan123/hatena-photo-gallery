import time
def wait(page,expr,timeout=40000):
 end=time.monotonic()+timeout/1000
 while time.monotonic()<end:
  try:
   if page.evaluate(expr):return
  except Exception as e:
   if 'destroyed' not in str(e) and 'context' not in str(e):raise
  page.wait_for_timeout(75)
 raise RuntimeError(expr+' '+page.locator('body').inner_text()[:180]+' '+page.locator('#vaultMsg').first.inner_text(timeout=400) if page.locator('#vaultMsg').count() else expr)
"""Offline integration, fault injection and measurement. No user credentials or private samples."""
from pathlib import Path
import json,os,secrets,tempfile,shutil,time
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
shots=Path(os.getenv('SHOTS','screens'));shots.mkdir(exist_ok=True)
pw,new,wrong=[secrets.token_urlsafe(24) for _ in range(3)]
errors=[];requests=[]
def ok(s):print('PASS',s,flush=True)
def setup(c,n='index.html',r=root):
 p=c.new_page();p.set_default_timeout(35000);p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('console',lambda e: errors.append(e.text) if e.type=='error' else None)
 p.on('dialog',lambda d:d.accept());p.goto((r/n).as_uri());return p
def v(p,n):p.click('[data-vault="'+n+'"]')
def btn(p,n,k=None):p.locator('[data-act="'+n+'"]'+('' if k==None else '[data-arg="'+str(k)+'"]')).first.click()
def shot(p,name):p.wait_for_timeout(110);p.screenshot(path=str(shots/(name+'.png')))
def saved(p):wait(p,"document.querySelector('#vbar strong')?.textContent.includes('保存済み')")
def rejected(p):wait(p,"document.querySelector('#vaultMsg')?.textContent.includes('処理できません')")
def login(p,secret,initial=False,legacy=False,fail=False):
 if not legacy:p.click('#switchMode')
 p.fill('#vp',secret)
 if initial:p.fill('#vp2',secret)
 v(p,'init' if initial else 'unlock')
 if fail:rejected(p);return
 saved(p)
def ticks():return round(time.perf_counter()*1000)
def restore(p,f,secret,fail=False):
 p.set_input_files('#vfile',str(f));p.fill('#backPass',secret);v(p,'restore')
 if fail:rejected(p)
 else:wait(p,"document.querySelector('#vaultMsg')?.textContent.includes('復元完了')")
def lock(p):
 with p.expect_navigation():v(p,'lock')
 p.wait_for_selector('.card')
def context(profile):
 c=w.chromium.launch_persistent_context(str(profile),executable_path=os.environ['CHROMIUM'],args=['--no-sandbox','--disable-background-networking'],viewport={'width':1440,'height':950},offline=True,locale='ja-JP')
 c.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:','ws:','wss:')) else None);return c
with tempfile.TemporaryDirectory() as temp,sync_playwright() as w:
 tmp=Path(temp);prof=tmp/'first';c=context(prof);p=setup(c);E=p.evaluate
 p.wait_for_selector('.readStory');btn(p,'day','2026-09-19');shot(p,'01-blog-article')
 assert E("rows().length===938&&S().snapshot.articles.filter(a=>a.url).every(a=>articleSafe(a.url))")
 assert E("""['javascript:alert(1)','https://evil.invalid/','https://exsudoporus-ruber.hatenablog.jp/entry/1?private','https://exsudoporus-ruber.hatenablog.jp/entry/%2F','https://exsudoporus-ruber.hatenablog.jp/entry/1#data'].every(s=>!articleSafe(s))""")
 E("window.calls=[];window.open=(...a)=>window.calls.push(a);document.querySelector('.readStory').click()");assert E('calls.length===0')
 before=E('[cur,sel,page]');p.locator('.readStory').first.click()
 assert E("calls.length===1&&calls[0][0]===A().get(get(sel).articles[0].articleId).url&&calls[0][1]==='_blank'&&calls[0][2]==='noopener,noreferrer'") and E('[cur,sel,page]')==before
 ok('91 article targets; explicit trusted click only (window.open spy, no navigation); blocked URL variants')
 btn(p,'tab',5);btn(p,'guideJump','group');shot(p,'02-guide');btn(p,'guideBack')
 p.click('#switchMode');p.wait_for_selector('#vp2');shot(p,'03-setup');p.fill('#vp',pw);p.fill('#vp2',pw);v(p,'init');saved(p);ok('initial setup')
 for width in (1100,1280,1440,1920):
  p.set_viewport_size({'width':width,'height':950});assert E("document.querySelector('header').scrollWidth<=innerWidth+2")
 p.set_viewport_size({'width':1440,'height':950})
 btn(p,'day','2030-06-01');shot(p,'04-unlocked')
 t=setup(c);t.click('#switchMode');t.fill('#vp',pw);v(t,'unlock');wait(t,"document.querySelector('#vaultMsg')?.textContent.includes('別のタブ')");assert not t.evaluate('isSynthetic');t.close();ok('two tabs')
 btn(p,'place','day');p.click('.form14 summary');btn(p,'applyPlace',0);saved(p);shot(p,'05-autosave')
 p.locator('.photoCheck').nth(0).check();p.locator('.photoCheck').nth(1).check();btn(p,'group','new');shot(p,'06-group');btn(p,'saveGroup');saved(p)
 assert E("edit().groups[0].count===null&&Object.keys(edit().locations).length===23")
 E("Private.data.trail=Private.fixtureTrail();saveSynth()");saved(p)
 pair=E('Vault.read()')
 assert not any(s in json.dumps(pair) for s in [pw,'syn-photo','demo-session','locations','groups','合成','memo','ベニ'])
 assert E('!localStorage.length&&!sessionStorage.length')
 ok('encrypted storage only; synthetic trail and group; no plaintext web storage')
 lock(p);assert not E('isSynthetic||Vault.active||Private.data');p.click('#switchMode');p.wait_for_selector('#vp');shot(p,'07-locked');p.fill('#vp',wrong);shot(p,'08-password');v(p,'unlock');rejected(p);assert not E('Vault.active');p.fill('#vp',pw);v(p,'unlock');saved(p);ok('manual lock, wrong password, correct unlock')
 E("""window.origPut=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(...args){this.transaction.abort();throw new DOMException('','QuotaExceededError')};edit().locations['syn-photo-0'].place=2;saveSynth()""")
 p.wait_for_selector('#vbar.unsaved');shot(p,'09-write-failure');assert E('Vault.read()')==pair
 E("IDBObjectStore.prototype.put=origPut;true");v(p,'retry');saved(p);assert E('(async()=> (await Vault.read()).previous.seq)()')==pair['current']['seq'];ok('quota exception + write abort, retry, generation preserved')
 v(p,'manage');shot(p,'10-backup');E("window.showSaveFilePicker=async()=>{throw new DOMException('','NotAllowedError')};true")
 v(p,'exit');v(p,'manage');v(p,'picker');rejected(p);ok('file permission refusal (simulated)')
 start=ticks()
 with p.expect_download() as d:v(p,'download')
 f=tmp/'backup.kinoko';d.value.save_as(f);backupms=ticks()-start
 box=json.loads(f.read_text());assert box['purpose']=='backup' and 'syn-photo-' not in f.read_text()
 p.set_input_files('#vfile',str(f));shot(p,'11-restore')
 ref=E('Vault.read()');bad=tmp/'bad.kinoko'
 for text in [f.read_text()[:96],json.dumps({**box,'seq':999999}),json.dumps({**box,'v':9}),json.dumps({**box,'body':('A' if box['body'][0]!='A' else 'B')+box['body'][1:]})]:
  bad.write_text(text);restore(p,bad,pw,True);assert E('Vault.read()')==ref
 restore(p,f,wrong,True);assert E('Vault.read()')==ref;ok('truncated / altered header / future format / ciphertext / wrong password rejected')
 E("IDBObjectStore.prototype.put=function(){this.transaction.abort();throw Error('interrupt')};true")
 restore(p,f,pw,True);assert E('Vault.read()')==ref;E("IDBObjectStore.prototype.put=origPut;true")
 start=ticks();restore(p,f,pw);restorems=ticks()-start
 assert E('Private.data.trail.manualProtected') and E("edit().locations['syn-photo-0'].place===2");ok('restore abort rolls back, then success')
 p.locator('#vpanel summary').click();p.fill('#currentPass',pw);p.fill('#nextPass',new);p.fill('#again',new);v(p,'rotate');wait(p,"document.querySelector('#vaultMsg')?.textContent.includes('変更しました')");v(p,'exit');lock(p)
 login(p,pw,fail=True);v(p,'exit');login(p,new);ok('password rotation, old refused')
 with p.expect_navigation(timeout=16000):E('window.testNow=Date.now;Date.now=()=>testNow()+920000;true')
 p.wait_for_selector('.card');assert not E('isSynthetic');ok('idle lock with advanced clock')
 c.close();c=context(prof);p=setup(c);login(p,new);E=p.evaluate;assert E('edit().groups.length===1');ok('browser process restarted, reauthentication')
 ref=E('Vault.read()')
 E("""window.defaultKey=SubtleCrypto.prototype.deriveKey;SubtleCrypto.prototype.deriveKey=()=>new Promise(()=>{});edit().groups=[];saveSynth()""")
 assert '保存中' in p.inner_text('#vbar');p.close(run_before_unload=False)
 p=setup(c);E=p.evaluate;login(p,new);assert E('Vault.read()')==ref and E('edit().groups.length===1');ok('forced page close while saving')
 lock(p)
 E("""async()=>{let db=await new Promise(ok=>{let r=indexedDB.open('kinoko14-photos');r.onsuccess=()=>ok(r.result)});let pair=await Vault.read();pair.current.body='broken';let tx=db.transaction('vault','readwrite');tx.objectStore('vault').put(pair,'pair');await new Promise(ok=>tx.oncomplete=ok);db.close()}""")
 login(p,new,fail=True);p.fill('#vp',new);v(p,'recover');p.wait_for_selector('[data-vault=confirmPrevious]');assert '取得不可' in p.inner_text('#vpanel');v(p,'confirmPrevious');saved(p);ok('damaged latest rejected, previous generation recovered')
 lock(p);t=setup(c,'legacy/index.html');login(t,new,legacy=True)
 assert t.evaluate("rows.length===5144&&db.groups.length===3231")
 t.locator('[data-a=send]').click();saved(t);shot(t,'12-originals');raw=t.evaluate("Private.data.shared[0]");assert t.evaluate("Private.data.shared.length===1")
 t.close();login(p,new);btn(p,'tab',4);assert E('rows().length===35');shot(p,'13-bridge')
 p.select_option('#to-'+raw,'syn-photo-0');btn(p,'attach');btn(p,'confirmLink');saved(p)
 assert E('rows().length===34&&Object.keys(edit().links).length===1');ok('legacy 5144 file fixture, original-first import, duplicate prevented, shared encrypted state')
 assert E('Private.data.originals!==null')
 v(p,'manage')
 with p.expect_download() as d:v(p,'download')
 full=tmp/'combined.kinoko';d.value.save_as(full);v(p,'exit')
 E("edit().links['syn-raw-pair']='syn-photo-1';saveSynth()");saved(p);lock(p);login(p,new)
 assert E("edit().links['syn-raw-pair']==='syn-photo-1'&&Private.data.shared.length===1");ok('blog-first link, cold reload preserves original relationship')
 assert E("!localStorage.length&&document.body.textContent.indexOf('発見記録')===-1")
 bench=E("""async()=>{let k=await Vault.password(crypto.randomUUID()),out=[],keys=new Set();
 for(let n of [938,5144,20000]){
 const data=Array.from({length:n},(_,i)=>({synthetic:true,photo:'syn-'+i,group:i%450,place:i%3,revision:13,note:'合成の記録',date:'2030-06-01',gps:null}));
 let t=performance.now(),box=await Vault.seal(data,k,'bench',1),ms=performance.now()-t;
 const {body,...h}=box;let o=performance.now(),dk=await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',iterations:600000,salt:Uint8Array.from(atob(h.salt),v=>v.charCodeAt(0))},k,{name:'AES-GCM',length:256},false,['decrypt']);
 let raw=await crypto.subtle.decrypt({name:'AES-GCM',iv:Uint8Array.from(atob(h.iv),v=>v.charCodeAt(0)),additionalData:new TextEncoder().encode(JSON.stringify(h))},dk,Uint8Array.from(atob(body),v=>v.charCodeAt(0)));
 if(JSON.parse(new TextDecoder().decode(raw)).length!==n)throw Error('size');
 let dec=performance.now()-o;
 const db=await new Promise(ok=>{let r=indexedDB.open('bench');r.onupgradeneeded=()=>r.result.createObjectStore('b');r.onsuccess=()=>ok(r.result)});
 let ts=performance.now();await new Promise(ok=>{let tx=db.transaction('b','readwrite',{durability:'strict'});tx.objectStore('b').put(box,'one');tx.oncomplete=ok});db.close();
 out.push([n,Math.round(ms),Math.round(dec),Math.round(performance.now()-ts),JSON.stringify(box).length])
 }
 for(let i=0;i<12;i++){let b=await Vault.seal({synthetic:true},k,'bench',1);keys.add(b.iv);keys.add(b.salt)}
 if(keys.size!==24)throw Error('random');return out}""")
 heap=c.new_cdp_session(p).send('Runtime.getHeapUsage')['usedSize']
 print('PERF',json.dumps(dict(rows=bench,backupMs=backupms,restoreMs=restorems,bytes=f.stat().st_size,combined=full.stat().st_size,heap=heap)))
 ok('fresh salt / nonce across 12 writes; benchmark roundtrip');c.close()
 newroot=tmp/'folder';shutil.copytree(root,newroot);c=context(tmp/'other');p=setup(c,r=newroot);login(p,wrong,True);v(p,'manage');restore(p,full,new)
 assert p.evaluate("Private.data.shared.length===1&&Private.data.trail.manualProtected&&edit().groups.length===1");ok('other folder and fresh browser profile restore')
 c.close();shutil.rmtree(tmp/'other');c=context(tmp/'other');p=setup(c,r=newroot);login(p,new,True);v(p,'manage');restore(p,f,pw);ok('fresh profile after data removal')
 old=tmp/'old.json';old.write_text(json.dumps(p.evaluate("({format:'kinoko-v12-synthetic-state-1',revision:'synthetic-1',edits:emptyEdits()})")))
 p.set_input_files('#vfile',old);v(p,'importOld');wait(p,"document.querySelector('#vaultMsg')?.textContent.includes('復元完了')&&edit().groups.length===0");ok('Ver.1.2 synthetic migration')
 old.write_text('{"format":"kinoko-v12-synthetic-state-1","edits":{"gps":[]}}');ref=p.evaluate('Vault.read()');p.set_input_files('#vfile',old);v(p,'importOld');rejected(p);assert ref==p.evaluate('Vault.read()');ok('invalid old data rejected')
 old.write_text(json.dumps(p.evaluate("({format:'kinoko-demo-edits-1',state:Fixture.init()})")));p.set_input_files('#vfile',old);v(p,'importOld');wait(p,"document.querySelector('#vaultMsg')?.textContent.includes('復元完了')&&Private.data.originals!==null");ok('1.1 original fixture migration')
 v(p,'exit');p.evaluate("edit().locations['syn-photo-4']={place:2,basis:'個別'};saveSynth()");lock(p);login(p,new);assert p.evaluate("edit().locations['syn-photo-4'].place===2");ok('lock while saving')
 c.close();assert not requests and not errors,(requests,errors);ok('offline, no unintended network requests, JS exceptions or console errors')
