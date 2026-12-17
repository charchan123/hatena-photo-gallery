"""Synthetic-only browser tests; never use real geolocation or external network."""
import json, os, pathlib, tempfile, subprocess, time, urllib.request, shutil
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
def tap(t,id):t.locator('#'+id).click(timeout=7000)
def check(t,expr):assert t.evaluate(expr),expr
def state(t):return t.locator('#vaultState').inner_text()
def ready(t):wait(t,"pwaBadge.dataset.ready==='true'")
def reset(t):
 t.evaluate('KinokoVault.lock();reset()')
def explore(t,n=35):
 tap(t,'toggle');t.evaluate(f'advance({n})');tap(t,'pinAdd');t.locator('#mushroom').fill('タマゴタケ');t.locator('#memo').fill(MEMO)
 tap(t,'writePin');tap(t,'pinDetail [data-close]');tap(t,'toggle');t.wait_for_timeout(100);tap(t,'toggle')
 t.evaluate('advance(15)');tap(t,'end');tap(t,'ok');check(t,"phase==='done'&&demoEvidence.eligible()&&pins.length===1")
def open_save(t):tap(t,'journal');tap(t,'archive');wait(t,'!kinokoVaultBusy&&!vaultForm.hidden')
def open_restore(t):tap(t,'journal');tap(t,'pastTab');wait(t,'!kinokoVaultBusy')
def password(t,pw=PW,new=False):
 t.locator('#vaultPass').fill(pw)
 if new:t.locator('#vaultRepeat').fill(pw)
 tap(t,'vaultSubmit');wait(t,'!kinokoVaultBusy',40)
def envelope(t):
 return t.evaluate("""async()=>{const d=await new Promise((r,j)=>{let q=indexedDB.open('kinoko-gps-v5943-vault',1);q.onsuccess=()=>r(q.result);q.onerror=j});try{return await new Promise((r,j)=>{let q=d.transaction('records').objectStore('records').get('single');q.onsuccess=()=>{let v=q.result;r(v?{...v,cipher:Array.from(new Uint8Array(v.cipher))}:null)};q.onerror=j})}finally{d.close()}}""")
def put(t,v):
 t.evaluate("""async v=>{const d=await new Promise(r=>{let q=indexedDB.open('kinoko-gps-v5943-vault',1);q.onsuccess=()=>r(q.result)});try{await new Promise((r,j)=>{let tx=d.transaction('records','readwrite');if(v){v.cipher=Uint8Array.from(v.cipher).buffer;tx.objectStore('records').put(v)}else tx.objectStore('records').delete('single');tx.oncomplete=r;tx.onabort=j})}finally{d.close()}}""",v)
def assert_record(t,expected):
 actual=t.evaluate('restoredRecord')
 for key in ['savedAt','updatedAt']:actual.pop(key);expected.pop(key,None)
 assert actual==expected,'roundtrip record mismatch'
 check(t,"phase==='done' && pins.length===1 && segments.length>0 && elevations.length>0")
def shot(t,n):t.screenshot(path=SHOTS/(n+'.jpg'),quality=88)
def run(p,tmp):
 start();profile=tmp/'profile'
 c=context(p,profile,'Mozilla/5.0 (Linux; Android 11; AQUOS sense3 lite) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36')
 t=c.pages[0];t.goto(URL);ready(t)
 t.evaluate("localStorage.setItem('kinoko.preview592.synthetic.v1','LEGACY_TEST_SENTINEL')")
 print('PASS shell cache/Android 11 UA (desktop Chromium)',flush=True)
 explore(t);expected=t.evaluate('demoEvidence.capture()')
 open_save(t);check(t,'!vaultLegacy.hidden');shot(t,'gps5943-mobile-save')
 t.locator('#vaultPass').fill(PW);t.locator('#vaultRepeat').fill(WRONG);tap(t,'vaultSubmit');assert '一致' in state(t)
 password(t,new=True);check(t,"phase==='ready'&&!vaultDialog.open&&!restoredRecord")
 check(t,"localStorage.getItem('kinoko.preview592.synthetic.v1')==='LEGACY_TEST_SENTINEL'");old=envelope(t);assert old and len(old['nonce'])==24 and len(old['salt'])==64 and old['iterations']==600000
 assert MEMO not in bytes(old['cipher']).decode('utf8','ignore')
 assert set(old)=={'slot','format','version','kdf','iterations','salt','nonce','revision','cipher'}
 # Independently decode the stored envelope, verify inner SHA, and later compare ALL fields.
 encoded=t.evaluate("""async ([v,p])=>{const enc=new TextEncoder(),hex=s=>Uint8Array.from(s.match(/../g),x=>parseInt(x,16)),base=await crypto.subtle.importKey('raw',enc.encode(p),'PBKDF2',false,['deriveKey']),key=await crypto.subtle.deriveKey({name:'PBKDF2',salt:hex(v.salt),iterations:600000,hash:'SHA-256'},base,{name:'AES-GCM',length:256},false,['decrypt']),aad=enc.encode(JSON.stringify([v.format,v.slot,1,v.kdf,v.iterations,v.salt,v.nonce,v.revision,'synthetic-only'])),buf=await crypto.subtle.decrypt({name:'AES-GCM',iv:hex(v.nonce),additionalData:aad,tagLength:128},key,Uint8Array.from(v.cipher));const w=JSON.parse(new TextDecoder().decode(buf)),actual=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',enc.encode(JSON.stringify(w.record)))),x=>x.toString(16).padStart(2,'0')).join('');return {record:w.record,valid:actual===w.sha256}}""",[old,PW])
 assert encoded['valid'] and encoded['record']['savedAt']==encoded['record']['updatedAt']
 full=encoded['record']

 check(t,"!Object.values(localStorage).some(v=>v.includes('SYNTHETIC_MEMO_43_PRIVATE_TEST'))&&!Object.values(sessionStorage).some(v=>v.includes('SYNTHETIC_MEMO_43_PRIVATE_TEST'))")
 print('PASS passphrase confirmation, encrypted-only IDB envelope, no plaintext memo in local/session storage',flush=True)
 # Real browser process stop/restart, server off, same profile.
 c.close();stop();c=context(p,profile,'Mozilla/5.0 (Linux; Android 16; OPPO A5 5G) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Mobile Safari/537.36')
 c.set_offline(True);t=c.pages[0];t.goto(URL);ready(t);check(t,"phase==='ready'&&!restoredRecord&&!document.body.innerText.includes('SYNTHETIC_MEMO_43_PRIVATE_TEST')")
 open_restore(t);check(t,'!vaultLegacy.hidden');tap(t,'vaultLegacyErase');check(t,"localStorage.getItem('kinoko.preview592.synthetic.v1')===null");shot(t,'gps5943-mobile-locked');password(t,WRONG);assert 'パスフレーズが違うか' in state(t)
 password(t);assert t.evaluate('restoredRecord')==full;assert_record(t,expected.copy());shot(t,'gps5943-mobile-restored')
 tap(t,'journal');t.locator('#entries button').first.click();assert MEMO in t.locator('#pinMemo').inner_text()
 t.evaluate('KinokoVault.lock()');check(t,"phase==='ready'&&!restoredRecord&&pins.length===0&&segments.length===0&&elevations.length===0&&!document.body.innerText.includes('SYNTHETIC_MEMO_43_PRIVATE_TEST')&&memo.value===''")
 print('PASS offline browser process restart, wrong password refusal, exact restore (full decrypted record including save timestamps; original pre-save data fields unchanged), lock clears UI/RAM',flush=True)
 # tamper, invalid schema; do not change original permanently
 for field in ['cipher','nonce','version']:
  bad=json.loads(json.dumps(old))
  if field=='cipher':bad['cipher'][4]^=1
  elif field=='nonce':bad['nonce']='00'*12 if old['nonce']!='00'*12 else '01'*12
  else:bad['version']=99
  put(t,bad);open_restore(t)
  if field=='version':assert '形式' in state(t)
  else:password(t);assert '破損' in state(t)
  tap(t,'vaultClose');assert envelope(t)==bad
 put(t,old)
 print('PASS modified ciphertext, nonce and unsupported format fail closed; preserve bytes',flush=True)
 # Quota & aborted transaction: replace attempt must preserve old record and current draft.
 explore(t,22);open_save(t);shot(t,'gps5943-mobile-replace')
 t.evaluate("""()=>{window.origPut=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(...a){if(this.name==='records')throw new DOMException('test','QuotaExceededError');return origPut.apply(this,a)}}""")
 password(t);assert '容量' in state(t);check(t,"phase==='done'&&pins.length===1");assert envelope(t)==old
 t.evaluate('()=>{IDBObjectStore.prototype.put=origPut}')
 t.evaluate("""()=>{IDBObjectStore.prototype.put=function(...a){let q=origPut.apply(this,a);if(this.name==='records')this.transaction.abort();return q}}""")
 password(t);assert envelope(t)==old;check(t,"phase==='done'&&pins.length===1")
 t.evaluate('()=>{IDBObjectStore.prototype.put=origPut}')
 # Pause encryption, lock/close before the transaction, then resume crypto: no write.
 t.evaluate("""()=>{window.origEncrypt=SubtleCrypto.prototype.encrypt;SubtleCrypto.prototype.encrypt=async function(...a){await new Promise(r=>window.releaseEncrypt=r);return origEncrypt.apply(this,a)}}""")
 t.locator('#vaultPass').fill(PW);tap(t,'vaultSubmit');wait(t,"typeof window.releaseEncrypt==='function'")
 t.evaluate("()=>{KinokoVault.lock();window.releaseEncrypt();SubtleCrypto.prototype.encrypt=origEncrypt}")
 wait(t,'!kinokoVaultBusy');assert envelope(t)==old;check(t,"phase==='done'&&pins.length===1&&!vaultDialog.open")
 open_save(t);password(t)
 newer=envelope(t);assert newer['nonce']!=old['nonce'] and newer['salt']!=old['salt'] and newer['revision']!=old['revision']
 check(t,"phase==='ready'");print('PASS quota failure / transaction abort / lock mid-encryption preserve original and draft; replacement uses new nonce/salt',flush=True)
 # Two tabs see prior revision, one writes first; stale operation rejected by transaction compare.
 c.set_offline(False);start()
 explore(t,30);open_save(t)
 other=c.new_page();other.goto(URL);ready(other);open_restore(other)
 # tab becomes background; invoke a stale operation without BroadcastChannel for deterministic CAS test:
 # direct IDB write simulates another tab committing after current dialog read.
 changed=json.loads(json.dumps(newer));changed['revision']='f'*32 if newer['revision']!='f'*32 else 'e'*32
 put(other,changed);other.close();t.bring_to_front()
 # Reopen if background event closed dialog, then manually mutate from same second connection while open.
 if not t.evaluate('vaultDialog.open'):
  put(t,newer);open_save(t);put(t,changed)
 password(t);assert '別のタブ' in state(t);assert envelope(t)==changed
 put(t,newer);tap(t,'vaultClose');reset(t)
 print('PASS competing IDB revision rejected by atomic compare-and-swap',flush=True)
 # Real mode emulation never writes encrypted or legacy history.
 tap(t,'sim');t.locator('#choice').select_option('live');tap(t,'apply');tap(t,'toggle');tap(t,'ok');t.evaluate('mockFix()');tap(t,'end');tap(t,'ok');tap(t,'journal')
 check(t,'archive.hidden&&pastTab.hidden');t.evaluate('KinokoVault.openSave()');check(t,'!vaultDialog.open');assert envelope(t)==newer
 # UI/mode label tampering alone does not turn a real session into valid synthetic provenance.
 t.evaluate("live=false;render();KinokoVault.openSave()");check(t,'!vaultDialog.open&&!demoEvidence.eligible()');assert envelope(t)==newer
 reset(t);t.evaluate('live=false;reset()')
 print('PASS mocked real GPS cannot access persistence (no real device API)',flush=True)
 # PWA application cache deletion and map IDB deletion independent of vault
 t.evaluate("caches.keys().then(a=>Promise.all(a.map(k=>caches.delete(k))))")
 assert envelope(t)==newer
 t.evaluate("indexedDB.databases().then(a=>a.filter(d=>d.name!=='kinoko-gps-v5943-vault').map(d=>indexedDB.deleteDatabase(d.name)))")
 assert envelope(t)==newer
 c.close();c=context(p,profile);t=c.pages[0];t.goto(URL);ready(t)
 open_restore(t);password(t);check(t,'!!restoredRecord');t.set_viewport_size({'width':1280,'height':800});shot(t,'gps5943-pc-restored')
 t.set_viewport_size({'width':844,'height':390});shot(t,'gps5943-landscape-restored');t.evaluate('KinokoVault.lock()');open_restore(t)
 tap(t,'vaultErase');wait(t,'!kinokoVaultBusy');assert envelope(t) is None
 print('PASS app cache / map DB independence, PC & landscape, confirmed permanent delete',flush=True)
 c.close()
 assert not errors,errors
 assert not external,external
 print('PASS zero page JavaScript errors; zero unexpected external requests',flush=True)
if __name__=='__main__':
 try:
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run(p,pathlib.Path(d))
 finally:stop()
