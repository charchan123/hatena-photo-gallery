"""Synthetic-only browser tests; never use real geolocation or external network."""
import json, os, pathlib, tempfile, subprocess, time, urllib.request, shutil, argparse, copy
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent
URL='http://127.0.0.1:8641/kinoko-pwa/'
SHOTS=pathlib.Path(os.getenv('SCREEN_DIR',ROOT/'screens'));SHOTS.mkdir(exist_ok=True)
PW='synthetic-test-only-43-long'; WRONG='wrong-synthetic-passphrase'; MEMO='SYNTHETIC_MEMO_43_PRIVATE_TEST'
errors=[];external=[];server=None
def start(root=ROOT):
 global server
 server=subprocess.Popen(['node','serve-pwa.mjs'],cwd=root,stdout=subprocess.DEVNULL)
 for _ in range(100):
  if server.poll()!=None:raise AssertionError('server failed')
  try:
   if urllib.request.urlopen(URL,timeout=.2).status==200:return
  except OSError:time.sleep(.1)
 raise AssertionError('server timeout')
def stop():
 global server
 if server:server.terminate();server.wait(timeout=5);server=None
def context(p,profile,ua=None):
 c=p.chromium.launch_persistent_context(str(profile),headless=True,executable_path=os.getenv('CHROMIUM') or None,args=['--no-sandbox','--disable-background-networking'],viewport={'width':390,'height':844},has_touch=True,locale='ja-JP',user_agent=ua)
 c.add_init_script("""window.watches=[];Object.defineProperty(navigator,'geolocation',{value:{watchPosition(a,b){watches.push(a);return 1},clearWatch(){}}});
 window.mockFix=()=>watches.at(-1)({timestamp:Date.now(),coords:{latitude:.25,longitude:.25,accuracy:6,altitude:800,altitudeAccuracy:4,heading:90,speed:1.2}});""")
 def watch(t):
  t.on('pageerror',lambda e:errors.append(str(e)))
  t.on('dialog',lambda d:d.accept())
 for t in c.pages:watch(t)
 c.on('page',watch)
 c.on('request',lambda r:external.append('external request') if not r.url.startswith(URL) else None)
 c.route('**/*',lambda route:route.continue_() if route.request.url.startswith(URL) else route.abort())
 return c
def wait(t,expr,sec=25):
 until=time.monotonic()+sec
 while time.monotonic()<until:
  if t.evaluate(expr):return
  t.wait_for_timeout(100)
 raise AssertionError(f'timeout: {expr}; {t.evaluate("[phase, vaultState.textContent, pwaBadge.textContent]")}')
def tap(t,id):
 if id=='journal' and t.locator('#journal').is_hidden():
  if t.locator('#graphClose').is_visible():t.locator('#graphClose').click()
  else:t.locator('#handle').click()
 t.locator('#'+id).click(timeout=7000)
 if id=='toggle' and t.locator('#rescue').is_visible():t.locator('#rescueSkip').click(timeout=3500)
 if id=='sim' and t.locator('#drawer').is_visible():t.locator('#settingsOpen').click()
def check(t,expr):assert t.evaluate(expr),expr
def state(t):return t.locator('#vaultState').inner_text()+' '+t.locator('#vaultError').inner_text()
def ready(t):wait(t,"pwaBadge.dataset.ready==='true'")
def reset(t):
 t.evaluate("KinokoVault.lock();document.querySelectorAll('dialog[open]').forEach(d=>d.close());reset()")
def explore(t,n=35):
 tap(t,'toggle');t.evaluate(f'clearInterval(timer);advance({n})');tap(t,'pinAdd');t.locator('#mushroom').fill('タマゴタケ');t.locator('#memo').fill(MEMO)
 tap(t,'writePin');tap(t,'pinDetail [data-close]');tap(t,'toggle');t.wait_for_timeout(1100);tap(t,'toggle');t.evaluate('clearInterval(timer)')
 t.evaluate("mode='lost';advance(4);mode='normal';advance(15)");tap(t,'end');tap(t,'ok');check(t,"phase==='done'&&demoEvidence.eligible()&&pins.length===1")
def open_save(t):tap(t,'journal');tap(t,'archive');wait(t,'!kinokoVaultBusy&&!vaultForm.hidden')
def open_restore(t):tap(t,'journal');tap(t,'pastTab');wait(t,'!kinokoVaultBusy')
def password(t,pw=PW,new=False):
 t.locator('#vaultPass').fill(pw)
 if new:t.locator('#vaultRepeat').fill(pw)
 tap(t,'vaultSubmit');wait(t,'!kinokoVaultBusy',40)
def old_envelope(t):
 return t.evaluate("""async()=>{const d=await new Promise((r,j)=>{let q=indexedDB.open('kinoko-gps-v5943-vault',1);q.onsuccess=()=>r(q.result);q.onerror=j});try{return await new Promise((r,j)=>{let q=d.transaction('records').objectStore('records').get('single');q.onsuccess=()=>{let v=q.result;r(v?{...v,cipher:Array.from(new Uint8Array(v.cipher))}:null)};q.onerror=j})}finally{d.close()}}""")
def old_put(t,v):
 t.evaluate("""async v=>{const d=await new Promise(r=>{let q=indexedDB.open('kinoko-gps-v5943-vault',1);q.onsuccess=()=>r(q.result)});try{await new Promise((r,j)=>{let tx=d.transaction('records','readwrite');if(v){v.cipher=Uint8Array.from(v.cipher).buffer;tx.objectStore('records').put(v)}else tx.objectStore('records').delete('single');tx.oncomplete=r;tx.onabort=j})}finally{d.close()}}""",v)
def assert_record(t,expected):
 actual=t.evaluate('restoredRecord')
 for key in ['savedAt','updatedAt']:actual.pop(key);expected.pop(key,None)
 assert actual==expected,'roundtrip record mismatch'
 check(t,"phase==='done' && pins.length===1 && segments.length>0 && elevations.length>0")
def shot(t,n):t.screenshot(path=SHOTS/(n+'.jpg'),quality=88)
def row(t):
 return t.evaluate("""async()=>{const d=await new Promise((r,j)=>{let q=indexedDB.open('kinoko-gps-v5944-vault',1);q.onsuccess=()=>r(q.result);q.onerror=j});try{return await new Promise((r,j)=>{let q=d.transaction('vault').objectStore('vault').get('catalog');q.onsuccess=()=>{let v=q.result;if(v)for(let b of [v.index,...v.records])b.cipher=Array.from(new Uint8Array(b.cipher));r(v||null)};q.onerror=j})}finally{d.close()}}""")
def put(t,v):
 t.evaluate("""async v=>{const d=await new Promise(r=>{let q=indexedDB.open('kinoko-gps-v5944-vault',1);q.onsuccess=()=>r(q.result)});try{await new Promise((r,j)=>{let tx=d.transaction('vault','readwrite');for(let b of [v.index,...v.records])b.cipher=Uint8Array.from(b.cipher).buffer;tx.objectStore('vault').put(v);tx.oncomplete=r;tx.onabort=j})}finally{d.close()}}""",v)
def update(t):
 tap(t,'pwaOpen');tap(t,'pwaUpdate')
 wait(t,'!pwaApply.hidden&&!pwaApply.disabled',30);tap(t,'pwaApply')
 wait(t,"navigator.serviceWorker.getRegistration().then(r=>r.active?.state==='activated'&&!r.waiting)",25)
 for _ in range(3):
  if t.evaluate('!pwaReload.hidden&&!pwaReload.disabled'):break
  t.wait_for_timeout(2000)
  if t.evaluate('!pwaCheck.disabled'):tap(t,'pwaCheck')
 wait(t,'!pwaReload.hidden&&!pwaReload.disabled',25);tap(t,'pwaReload');ready(t)
def select(t,i=0):
 t.locator('.history-open').nth(i).click();wait(t,'!kinokoVaultBusy');check(t,'!!restoredRecord&&KinokoReplay.active()')
def unlock(t,pw=PW,new=False):
 open_restore(t);password(t,pw,new);wait(t,'!kinokoVaultBusy');check(t,'!vaultUnlocked.hidden')
def migrate(t,pw=PW):
 t.locator('#migrationPass').fill(pw);tap(t,'migrationGo');wait(t,'!kinokoVaultBusy',40)
def seek(t,v):
 t.evaluate("v=>{replaySeek.value=String(v);replaySeek.dispatchEvent(new Event('input'))}",v)
def exact_pre(t,expected):
 actual=t.evaluate('restoredRecord');a=copy.deepcopy(actual);e=copy.deepcopy(expected)
 for k in ['savedAt','updatedAt']:a.pop(k);e.pop(k)
 assert a==e,'capture mismatch'
 return actual
def report(s):print('PASS '+s,flush=True)
def run(p,tmp,baseline):
 start(baseline);profile=tmp/'profile'
 c=context(p,profile,'Mozilla/5.0 (Linux; Android 11; AQUOS sense3 lite) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36')
 t=c.pages[0];t.goto(URL);ready(t);explore(t);expected=t.evaluate('demoEvidence.capture()');open_save(t);password(t,new=True);check(t,"phase==='ready'")
 old=old_envelope(t)
 old_full=t.evaluate("""async ([v,p])=>{const enc=new TextEncoder(),hex=s=>Uint8Array.from(s.match(/../g),x=>parseInt(x,16)),base=await crypto.subtle.importKey('raw',enc.encode(p),'PBKDF2',false,['deriveKey']),key=await crypto.subtle.deriveKey({name:'PBKDF2',salt:hex(v.salt),iterations:600000,hash:'SHA-256'},base,{name:'AES-GCM',length:256},false,['decrypt']),aad=enc.encode(JSON.stringify([v.format,v.slot,1,v.kdf,v.iterations,v.salt,v.nonce,v.revision,'synthetic-only'])),buf=await crypto.subtle.decrypt({name:'AES-GCM',iv:hex(v.nonce),additionalData:aad,tagLength:128},key,Uint8Array.from(v.cipher));return JSON.parse(new TextDecoder().decode(buf)).record}""",[old,PW])
 report('actual 4.3 app produced encrypted synthetic record')
 t.evaluate("localStorage.setItem('kinoko.preview592.synthetic.v1','OLD_PLAINTEXT_TEST_SENTINEL')")
 stop();start();update(t);assert '4.5' in t.locator('#pwaBadge').inner_text();assert old_envelope(t)==old
 unlock(t,new=True);assert not t.locator('#migrationBox').evaluate('(e)=>e.hidden');assert not t.locator('#vaultLegacy').evaluate('(e)=>e.hidden')
 migrate(t,WRONG);assert '違うか' in t.locator('#migrationStatus').inner_text();assert len(row(t)['records'])==0 and old_envelope(t)==old
 migrate(t);assert '全項目一致' in t.locator('#migrationStatus').inner_text(),t.locator('#migrationStatus').inner_text()
 migrated=row(t);assert len(migrated['records'])==1 and old_envelope(t)==old
 migrate(t);assert row(t)==migrated and '重複' in t.locator('#migrationStatus').inner_text()
 select(t);assert t.evaluate('restoredRecord')==old_full;tap(t,'replayLock');assert old_envelope(t)==old
 report('same-origin PWA update; migration wrong key rejected, verified ALL fields, idempotent and old ciphertext unchanged')
 drafts=[]
 for n in [20,40]:
  explore(t,n);drafts.append(t.evaluate('demoEvidence.capture()'));open_save(t);password(t);check(t,"phase==='ready'&&!vaultDialog.open")
  assert len(row(t)['records'])==len(drafts)+1
 stored=row(t);assert stored['records'][0]==migrated['records'][0];assert len({b['nonce'] for b in [stored['index'],*stored['records']]})==4
 assert MEMO not in json.dumps(stored) and 'タマゴタケ' not in json.dumps(stored,ensure_ascii=False)
 check(t,"!Object.values(localStorage).some(v=>v.includes('SYNTHETIC_MEMO_43_PRIVATE_TEST'))&&!Object.values(sessionStorage).some(v=>v.includes('SYNTHETIC_MEMO_43_PRIVATE_TEST'))")
 report('three independent encrypted histories; previous ciphertext unchanged; unique nonces; no plaintext index/storage content')
 unlock(t);assert t.locator('.history-open').count()==3
 t.locator('#historyQuery').fill('NONMATCH');assert t.locator('.history-open').count()==0
 t.locator('#historyQuery').fill(MEMO);assert t.locator('.history-open').count()==3
 t.locator('#historyQuery').fill('タマゴタケ');assert t.locator('.history-open').count()==3
 t.locator('#historyQuery').fill('');shot(t,'gps5944-mobile-history')
 select(t);full=exact_pre(t,drafts[-1]);assert t.evaluate('elapsed')==0
 seek(t,10);check(t,'elapsed===10&&fix.time===10&&fix.alt===restoredRecord.altitudes.find(a=>a[0]===10)[1]')
 # pause timeline: active seconds held during actual paused wall interval
 p0=full['pauses'][0];extra=(p0['resumedAt']-p0['pausedAt'])/1000
 seek(t,p0['elapsed']+extra/2);check(t,"replayState.textContent==='記録中の休止'")
 missing=next(i for i in range(1,int(full['elapsed'])) if not any(p['time']==i for p in full['samples']))
 seek(t,missing+(extra if missing>=p0['elapsed'] else 0));check(t,"!fix&&replayState.textContent==='欠測'")
 d=full['discoveries'][0];a=d['point']['time'];seek(t,a+(extra if a>=p0['elapsed'] else 0));check(t,"KinokoReplay.highlight(pins[0].p.time)&&replayPin.textContent.includes('タマゴタケ')")
 shot(t,'gps5944-mobile-replay');t.set_viewport_size({'width':1280,'height':800});t.wait_for_timeout(200);shot(t,'gps5944-pc-replay')
 t.set_viewport_size({'width':844,'height':390});t.wait_for_timeout(200);shot(t,'gps5944-landscape-replay');check(t,'document.documentElement.scrollWidth<=innerWidth')
 t.set_viewport_size({'width':390,'height':844});tap(t,'replayLast');check(t,'elapsed===restoredRecord.elapsed&&metres===restoredRecord.metres')
 for speed in [1,2,5,10]:
  tap(t,'replayFirst');t.locator('#replaySpeed').select_option(str(speed));tap(t,'replayPlay');t.wait_for_timeout(600);tap(t,'replayPlay')
  value=float(t.locator('#replaySeek').input_value());assert speed*.30<value<speed*1.3,(speed,value)
 assert t.evaluate('restoredRecord')==full and row(t)==stored
 report('search, seek, paused time, missing fix, discovery highlight, altitude/distance synchronization, 1/2/5/10x, immutable source, responsive screens')
 tap(t,'replayPlay');tap(t,'replayLock');check(t,"phase==='ready'&&!restoredRecord&&!KinokoReplay.active()&&pins.length===0&&historyRows.children.length===0&&historyQuery.value===''");assert row(t)==stored
 report('explicit lock during replay removes decrypted UI and stops playback')
 # Offline browser process restart with server stopped
 c.close();stop();c=context(p,profile,'Mozilla/5.0 (Linux; Android 16; OPPO A5 5G) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Mobile Safari/537.36')
 c.set_offline(True);t=c.pages[0];t.goto(URL);ready(t);open_restore(t);password(t,WRONG);assert '違うか' in state(t);shot(t,'gps5944-mobile-locked');password(t);assert t.locator('.history-open').count()==3
 for i in range(3):
  select(t,i);tap(t,'replayLast');tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
 tap(t,'historyLock');assert row(t)==stored
 report('offline after browser process restart and PC server shutdown; all three records restored; wrong passphrase blocked')
 # Individual ciphertext corruption: one entry fails, another opens; index tamper fails closed
 bad=copy.deepcopy(stored);bad['records'][-1]['cipher'][5]^=1;put(t,bad);unlock(t)
 t.locator('.history-open').first.click();wait(t,'!kinokoVaultBusy');assert '破損' in state(t)
 select(t,1);tap(t,'replayLock');assert row(t)==bad;put(t,stored)
 bad=copy.deepcopy(stored);bad['index']['cipher'][5]^=1;put(t,bad);open_restore(t);password(t);assert '破損' in state(t);tap(t,'vaultClose');assert row(t)==bad
 bad=copy.deepcopy(stored);bad['version']=99;put(t,bad);open_restore(t);assert '形式' in state(t);tap(t,'vaultClose');put(t,stored)
 report('record / index tamper and unknown format fail closed; healthy individual record remains readable')
 # quota / aborted writes, preserve old and all normal records
 explore(t,25);open_save(t)
 t.evaluate("()=>{window.origPut=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(...a){if(this.name==='vault')throw new DOMException('test','QuotaExceededError');return origPut.apply(this,a)}}")
 password(t);assert '容量' in state(t);assert row(t)==stored;check(t,"phase==='done'&&pins.length===1")
 t.evaluate("()=>{IDBObjectStore.prototype.put=function(...a){let q=origPut.apply(this,a);if(this.name==='vault')this.transaction.abort();return q}}")
 password(t);assert row(t)==stored;check(t,"phase==='done'&&pins.length===1")
 t.evaluate('()=>{IDBObjectStore.prototype.put=origPut}');tap(t,'vaultClose');reset(t)
 report('quota and interrupted add transaction protect all saved histories and unsaved draft')
 unlock(t);t.evaluate("()=>{IDBObjectStore.prototype.put=function(...a){let q=origPut.apply(this,a);if(this.name==='vault')this.transaction.abort();return q}}")
 t.locator('.history-row .danger').first.click();wait(t,'!kinokoVaultBusy');assert row(t)==stored
 t.evaluate('()=>{IDBObjectStore.prototype.put=origPut}');tap(t,'historyLock')
 # stale row from second connection after unlock, check entire-row CAS
 unlock(t);changed=copy.deepcopy(stored);changed['index']['revision']='f'*32;put(t,changed)
 t.locator('.history-row .danger').first.click();wait(t,'!kinokoVaultBusy');assert '別のタブ' in state(t);assert row(t)==changed
 tap(t,'historyLock');put(t,stored)
 report('interrupted deletion and stale CAS (second IDB connection) protect existing records')
 # real live label/provenance test, mock only
 tap(t,'sim');t.locator('#choice').select_option('live');tap(t,'apply');tap(t,'toggle');tap(t,'ok');t.evaluate('mockFix()');tap(t,'end');tap(t,'ok');tap(t,'journal')
 check(t,'archive.hidden&&pastTab.hidden');t.evaluate('KinokoVault.openSave()');check(t,'!vaultDialog.open');assert row(t)==stored
 t.evaluate("live=false;render();KinokoVault.openSave()");check(t,'!vaultDialog.open&&!demoEvidence.eligible()');assert row(t)==stored
 reset(t);t.evaluate('live=false;reset()')
 report('mock real GPS and forged visible mode cannot persist')
 # simulated page lifecycle lock
 unlock(t);select(t);tap(t,'replayPlay');t.evaluate("window.dispatchEvent(new Event('pagehide'))");check(t,'!restoredRecord&&!KinokoReplay.active()&&historyRows.children.length===0')
 assert old_envelope(t)==old
 unlock(t);t.locator('.history-row .danger').first.click();wait(t,'!kinokoVaultBusy');assert len(row(t)['records'])==2 and old_envelope(t)==old
 t.evaluate("KinokoVault.lock()");check(t,"localStorage.getItem('kinoko.preview592.synthetic.v1')==='OLD_PLAINTEXT_TEST_SENTINEL'")
 unlock(t);tap(t,'vaultLegacyErase');check(t,"localStorage.getItem('kinoko.preview592.synthetic.v1')===null");tap(t,'historyLock')
 report('pagehide locks playback; confirmed per-record deletion; old encrypted data retained; old plaintext never auto-imported')
 # Instrument only the 5-minute delay, not cryptographic timers.
 unlock(t);t.evaluate("()=>{const real=window.setTimeout;window.setTimeout=(fn,ms,...a)=>ms===300000?(window.fireIdle=fn,real(fn,300000,...a)):real(fn,ms,...a)}")
 t.locator('#historyQuery').fill('タマゴ');t.evaluate('fireIdle()');check(t,"!vaultDialog.open&&!kinokoVaultUnlocked&&historyRows.children.length===0&&historyQuery.value===''")
 report('five-minute inactivity callback mocked and verified; no search text retained')
 c.close();assert not errors,errors;assert not external,external;report('zero page JS errors and unexpected external requests')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--baseline',type=pathlib.Path,required=True);args=a.parse_args()
 try:
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run(p,pathlib.Path(d),args.baseline.resolve())
 finally:stop()
