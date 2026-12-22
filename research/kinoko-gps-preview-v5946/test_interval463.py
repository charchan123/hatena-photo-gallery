"""Wall timer and interrupted writes using a disposable browser."""
from test_recovery463 import *
def test(p,tmp):
 start();c,t=new_context(p,tmp)
 t.evaluate("""()=>{
 const native=window.setTimeout;window.setTimeout=(fn,delay,...a)=>{
 if(delay===300000)window.idleLock=fn;
 return native(fn,delay,...a)}
 }""")
 begin_safe(t,True);prev=slot(t);t.evaluate("advance(48.2)")
 for i in range(85):
  t.wait_for_timeout(200)
  if slot(t)[0]!=prev[0]:break
 assert slot(t)[1]==prev[0]
 report('actual 15s periodic timer advanced encrypted generation')
 t.evaluate('idleLock()');wait(t,"rescue.open&&!Rescue.active()&&!pins.length&&phase==='ready'")
 restore(t);check(t,"elapsed===48.2&&phase==='paused'")
 report('five-minute inactivity handler (triggered manually), reauthentication and fractional time')
 t.evaluate("begin();advance(2)");settle(t);before=slot(t)
 t.evaluate("""()=>{const old=crypto.subtle.encrypt.bind(crypto.subtle);crypto.subtle.encrypt=(...a)=>new Promise(()=>{})}""")
 pin(t,'SYNTHETIC',MEMO);assert before==slot(t)
 abort_browser(c);stop();c,t=new_context(p,tmp,True);restore(t)
 check(t,"elapsed===50.2&&pins.length===0&&phase==='paused'")
 report('process killed during unconcluded discovery encryption: prior commit restored, uncommitted pin absent')
 t.evaluate('Rescue.lock()');wait(t,'rescue.open');auth(t);tap(t,'rescueEnd');settle(t)
 check(t,"phase==='done'&&Rescue.active()");direct_save(t);wait(t,"phase==='ready'")
 assert slot(t)==None and len(vault_fingerprint(t)['records'])==1
 verify(t);report('explicit interrupted exploration finish + single archive');c.close()
if __name__=='__main__':
 try:
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:test(p,pathlib.Path(d))
 finally:stop()
