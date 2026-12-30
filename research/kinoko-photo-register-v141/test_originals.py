"""Check legacy offline sample, notes and place data using only the fixed fixtures."""
from pathlib import Path
import os,secrets
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 c=b.new_context(offline=True,viewport={'width':1440,'height':950})
 p=c.new_page();p.set_default_timeout(15000);p.on('dialog',lambda d:d.accept())
 errors=[];requests=[]
 p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:requests.append(r.url) if r.url.startswith('http') else None)
 p.goto((Path(__file__).parent.resolve()/'legacy/index.html').as_uri());pw=secrets.token_urlsafe(24)
 p.fill('#vp',pw);p.fill('#vp2',pw);p.click('[data-vault=init]');p.wait_for_selector('#photoCards')
 assert p.evaluate('isDemo&&rows.length===5144&&db.pairCount>0')
 p.evaluate("""()=>{state.obs[0].note='fixture-note-sample';state.obs[0].count=3;state.places[0].fav=false;state.corrected[selected]=current;state.moves[selected]=current;save()}""")
 p.wait_for_selector('#vbar strong:text("保存済み")')
 assert p.evaluate("Vault.read().then(pair=>!JSON.stringify(pair).includes('fixture-note-sample'))")
 p.reload();p.fill('#vp',pw);p.click('[data-vault=unlock]');p.wait_for_selector('#photoCards')
 assert p.evaluate("state.obs[0].note==='fixture-note-sample'&&state.obs[0].count===3&&!state.places[0].fav&&Object.keys(state.corrected).length===1")
 print('PASS legacy synthetic memo, individual count, date correction, favorite, RAW/JPEG persistence')
 saved=p.evaluate('Vault.read()');p.click('#read');p.click('[data-a=sample]');p.wait_for_timeout(1800)
 assert p.evaluate('!isDemo&&rows.length===6&&db.pairCount===1')
 assert saved==p.evaluate('Vault.read()') and not requests and not errors
 print('PASS temporary sample.csv 6 files/1 pair, no private store mutation or network')
 b.close()
