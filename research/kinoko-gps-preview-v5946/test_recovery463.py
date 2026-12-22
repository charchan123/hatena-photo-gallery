"""Disposable synthetic fixtures. No real position, microphone or external requests."""
from test_binding462 import *
from test_protection46 import local_package
import signal
SLOT="""async (op='read')=>{const d=await new Promise((ok,no)=>{const q=indexedDB.open('kinoko-gps-v5944-vault');q.onsuccess=()=>ok(q.result);q.onerror=no});
try{return await new Promise((ok,no)=>{const tx=d.transaction('vault',op==='read'?'readonly':'readwrite'),s=tx.objectStore('vault'),q=s.get('checkpoint-463');let v;
 q.onsuccess=()=>{const a=q.result;if(!a)return;
 if(op==='corrupt'){new Uint8Array(a.current.cipher)[0]^=1;s.put(a)}
 v=[a.current.rev,a.previous?.rev,a.current.cipher.byteLength,JSON.stringify(a).includes('SYNTHETIC'),new TextDecoder().decode(a.current.cipher).includes('SYNTHETIC')]};
 tx.oncomplete=()=>ok(v||null);tx.onabort=no})}finally{d.close()}}"""
def slot(t,op='read'):return t.evaluate(SLOT,op)
def auth(t,new=False,wrong=False):
 wait(t,'rescue.open&&!rescueForm.hidden&&!rescueUnlock.disabled',6)
 t.fill('#rescueKey',WRONG if wrong else PW)
 if new:t.fill('#rescueAgain',PW)
 tap(t,'rescueUnlock')
 wait(t,"!rescue.open||(!rescueUnlock.disabled&&rescueResult.textContent!=='鍵と記録を確認中…')",10)
 if wrong:check(t,"rescue.open&&rescueChoices.hidden&&rescueResult.textContent.includes('違う')&&rescueKey.value===''")
def settle(t):wait(t,"safety.textContent.includes('保存済み')",6)
def verify(t):
 assert not errors and not external,(errors,external)
def begin_safe(t,new=False):
 t.evaluate('clearInterval(timer);tick=()=>{};simLimit=18000;speed=1')
 t.click('#toggle');auth(t,new);settle(t);check(t,"phase==='running'&&Rescue.active()")
def restore(t,action='Inspect'):
 t.evaluate('clearInterval(timer);tick=()=>{}');auth(t)
 check(t,'!rescueChoices.hidden')
 tap(t,'rescue'+action)
 check(t,'!rescue.open&&Rescue.active()')
def abort_browser(c):
 session=c.browser.new_browser_cdp_session()
 pid=next(x['id'] for x in session.send('SystemInfo.getProcessInfo')['processInfo'] if x['type']=='browser')
 assert 'chrome-headless-shell' in pathlib.Path(f'/proc/{pid}/cmdline').read_text().split(chr(0))[0]
 os.kill(pid,signal.SIGKILL)
 try:c.close()
 except Exception:pass
 time.sleep(.4)
def new_context(p,tmp,offline=False):
 c=context(p,tmp/'rescue',UA16)
 if offline:c.set_offline(True)
 t=c.pages[0];t.set_default_timeout(6000);t.goto(URL);ready(t);t.evaluate('clearInterval(timer);tick=()=>{}')
 return c,t
def run(p,tmp):
 start();c,t=new_context(p,tmp)
 save_map(t,1);m=maps(t)[0]['id'];choose(t,m)
 begin_safe(t,True);before=vault_fingerprint(t)
 t.evaluate('advance(598);mode="lost";advance(2)')
 tap(t,'toggle');settle(t)
 assert slot(t)[1]
 report('600s paused checkpoint; previous generation present')
 t.reload();ready(t);wait(t,'rescue.open');snap(t,'01-interrupted');auth(t,wrong=True);restore(t)
 check(t,"elapsed===600&&phase==='paused'&&gap&&problem==='信号消失'&&MapRender.selected().id==='"+m+"'")
 assert vault_fingerprint(t)==before
 report('reload + wrong passphrase rejected; encrypted catalog unchanged; same map and missing fix')
 t.evaluate("mode='normal';begin();advance(5)");check(t,"segments.length===2&&segments[1][0].time===601")
 pin(t,'ベニテングタケ',MEMO);settle(t)
 assert slot(t)[3:]==[False,False]
 stop();abort_browser(c);c,t=new_context(p,tmp,True)
 restore(t,'Continue');check(t,"phase==='running'&&pins.length===1&&pins[0].memo==='"+MEMO+"'")
 report('SIGKILL after discovery commit; offline restart, original pin + memo and active session restored')
 t.evaluate('advance(2995)');tap(t,'toggle');settle(t);check(t,'elapsed===3600')
 snap(t,'02-protected');t.evaluate("document.dispatchEvent(new Event('freeze'))")
 wait(t,"phase==='ready'&&!Rescue.active()&&rescue.open&&!pins.length&&!segments.length&&rescueKey.value===''",8)
 auth(t);snap(t,'03-unlocked');tap(t,'rescueInspect')
 check(t,"elapsed===3600&&phase==='paused'&&pins.length===1")
 report('1h freeze lock, reauthentication, paused recovery')
 t.evaluate('begin();advance(7200)');tap(t,'toggle');settle(t)
 check(t,'elapsed===10800')
 c.close();c,t=new_context(p,tmp,True);restore(t)
 check(t,"elapsed===10800&&phase==='paused'&&pins.length===1")
 report('3h complete browser close + offline reopen')
 t.evaluate('begin();advance(7199)');tap(t,'toggle');settle(t)
 v=slot(t);d=digest(t,'[activeSession,day,elapsed,metres,walked,segments,fix,start,elevations,pins,simLimit,mode,speed]')
 t.evaluate("""()=>{window.prevPut=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(v,...a){
 if(v?.slot==='checkpoint-463')throw new DOMException('test','QuotaExceededError');return prevPut.call(this,v,...a)}}""")
 t.evaluate('Rescue.save()');assert slot(t)==v;check(t,"safety.textContent.includes('容量不足')")
 t.evaluate("""()=>{IDBObjectStore.prototype.put=function(v,...a){const q=prevPut.call(this,v,...a);if(v?.slot==='checkpoint-463')this.transaction.abort();return q}}""")
 t.evaluate('Rescue.save()');assert slot(t)==v
 report('quota fault and interrupted transaction after put retained prior ciphertext, recovery bytes '+str(v[2]))
 abort_browser(c);c,t=new_context(p,tmp,True);restore(t)
 assert digest(t,'[activeSession,day,elapsed,metres,walked,segments,fix,start,elevations,pins,simLimit,mode,speed]')==d
 t.evaluate('begin();advance(1)');settle(t);check(t,"elapsed===18000&&phase==='done'")
 tap(t,'heights');t.wait_for_timeout(150);graph_positions(t);snap(t,'04-five-hours')
 report('5h including 17999s forced termination, exact state digest, gap separation and altitude pin')
 t.reload();ready(t);restore(t);check(t,"phase==='done'&&elapsed===18000")
 direct_save(t);wait(t,"phase==='ready'",6)
 assert slot(t)==None and len(vault_fingerprint(t)['records'])==1
 t.reload();ready(t);t.wait_for_timeout(200);check(t,'!rescue.open')
 unlock(t);select(t);tap(t,'replayLast');check(t,"elapsed===18000&&pins.length===1")
 snap(t,'05-replay');tap(t,'backExplore');check(t,"!restoredRecord&&!KinokoReplay.active()&&!kinokoVaultUnlocked&&!pins.length&&!segments.length&&!elevations.length&&phase==='ready'")
 assert selected(t)==m
 report('atomic archive + removal, no duplicate after reload, 5h replay to clean exploration')
 begin_safe(t);t.evaluate('advance(50);Rescue.save()')
 # Simulate a second tab with the same checkpoint.
 other=c.new_page();other.goto(URL);ready(other);restore(other);check(other,'elapsed===50')
 t.evaluate('advance(10);Rescue.save()');v=slot(t)
 other.evaluate('Rescue.save()');check(other,"safety.textContent.includes('競合')");assert slot(t)==v
 other.close()
 report('two tabs: second stale revision refused without overwrite')
 abort_browser(c);c,t=new_context(p,tmp,True)
 wait(t,'rescue.open');slot(t,'corrupt');tap(t,'rescueClose');tap(t,'safety');auth(t)
 check(t,"rescueResult.textContent.includes('異常')");tap(t,'rescueInspect');check(t,'elapsed===50')
 t.evaluate('Rescue.save()');settle(t)
 t.evaluate("Rescue.lock()");wait(t,'rescue.open');auth(t);v=slot(t)
 t.evaluate('window.nativeConfirm=window.confirm;window.confirm=()=>false');tap(t,'rescueDelete');assert slot(t)==v
 t.evaluate('window.confirm=nativeConfirm');tap(t,'rescueDelete');wait(t,'!rescue.open');assert slot(t)==None
 report('corrupt newest authenticated generation -> prior 50s; manual lock, discard cancel + confirm')
 verify(t);c.close()
if __name__=='__main__':
 try:
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run(p,pathlib.Path(d))
 finally:stop()
