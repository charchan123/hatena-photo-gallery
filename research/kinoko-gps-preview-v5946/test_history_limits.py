"""Additional synthetic-only boundary/interaction test. No actual GPS or external network."""
from test_vault import *
def run(p,tmp):
 c=context(p,tmp/'profile');t=c.pages[0];t.goto(URL);ready(t)
 for i in range(30):
  tap(t,'toggle');t.evaluate('clearInterval(timer);advance(9)');tap(t,'end');tap(t,'ok');open_save(t);password(t,new=i==0)
  check(t,"phase==='ready'");assert len(row(t)['records'])==i+1
 stored=row(t);assert len({b['nonce'] for b in [stored['index'],*stored['records']]})==31
 tap(t,'toggle');t.evaluate('advance(9)');tap(t,'end');tap(t,'ok');open_save(t);password(t);assert '30件' in state(t);assert row(t)==stored
 tap(t,'vaultClose');reset(t);report('30 histories accepted; 31st refused and unchanged ciphertexts')
 t.evaluate("""()=>{window.kdfCalls=0;const f=SubtleCrypto.prototype.deriveKey;SubtleCrypto.prototype.deriveKey=function(...a){kdfCalls++;return f.apply(this,a)}}""")
 unlock(t);assert t.locator('.history-open').count()==15;check(t,'kdfCalls===1')
 t.locator('#historyFilters summary').click();t.locator('#historyDate').fill('2000-01-01');assert t.locator('.history-open').count()==0
 t.locator('#historyDate').fill('');t.locator('#historyKind').select_option('キノコ');assert t.locator('.history-open').count()==0
 t.locator('#historyKind').select_option('');t.locator('#historyTimeRange').select_option('custom');t.locator('#historyMinTime').fill('1');assert t.locator('.history-open').count()==0
 t.locator('#historyMinTime').fill('');t.locator('#historyDistRange').select_option('custom');t.locator('#historyMinDist').fill('1000');assert t.locator('.history-open').count()==0
 t.locator('#historyMinDist').fill('');assert t.locator('.history-open').count()==15
 select(t);check(t,'kdfCalls===1')
 tap(t,"heights");rect=t.locator('#replayChart').bounding_box();t.locator('#replayChart').click(position={'x':rect['width']*0.5,'y':rect['height']/2});check(t,'+replaySeek.value>2&&+replaySeek.value<7')
 report('all filters; one KDF for unlock + 30 summaries + selected-record decryption; graph seek')
 # Browser hidden event induced by controlled second tab; if Chromium does not hide, simulate.
 other=c.new_page();other.goto(URL);ready(other);other.bring_to_front()
 # actual new tab can legitimately trigger visibility; explicitly dispatch hidden on headless if not.
 if t.evaluate('!!restoredRecord'):
  t.evaluate("()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden}")
 check(t,'!restoredRecord&&!KinokoReplay.active()')
 other.close();t.bring_to_front();assert row(t)==stored
 report('second-tab/visibility lifecycle clears replay (synthetic visibility fallback in headless)')
 # XSS probe and missing altitude, actual UI uses provided strings but never HTML.
 unlock(t);t.locator('.history-row .danger').first.click();wait(t,'!kinokoVaultBusy');tap(t,'historyLock')
 tap(t,'toggle');t.evaluate("mode='noalt';advance(12)");tap(t,'pinAdd');t.locator('#mushroom').fill('<img src=x onerror=alert(1)>');t.locator('#memo').fill('<script>alert(1)</script>');tap(t,'writePin');tap(t,'pinDetail [data-close]');tap(t,'end');tap(t,'ok');open_save(t);password(t);check(t,"phase==='ready'")
 unlock(t);t.locator('#historyQuery').fill('<img');assert t.locator('.history-open').count()==1
 check(t,"!historyRows.querySelector('img,script')");select(t);tap(t,'replayLast');check(t,"fix.alt===null&&alt.textContent==='未取得'")
 tap(t,'journal');t.locator('#entries button').first.click();check(t,"pinMemo.textContent==='<script>alert(1)</script>'&&!pinMemo.querySelector('script')");t.evaluate('KinokoVault.lock()')
 assert not errors,errors;assert not external,external;report('XSS text-only rendering, no altitude, no external requests or errors')
 c.close()
if __name__=='__main__':
 try:
  start()
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run(p,pathlib.Path(d))
 finally:stop()
