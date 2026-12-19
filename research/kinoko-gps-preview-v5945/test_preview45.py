"""Synthetic-only, same-origin upgrade from actual Preview 4.4; no microphone / device GPS."""
from test_vault import *
import hashlib
def maps_snapshot(t):
 return t.evaluate("""async()=>{const rows=await MapStore.list(),inv=await MapStore.inventory(),entries=[];for(const [key,meta] of inv.entries){const b=await MapStore.tile(key),sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await b.blob.arrayBuffer())),v=>v.toString(16).padStart(2,'0')).join('');if(sha!==meta.hash)throw Error('tile checksum');entries.push([key,meta,sha])}return {rows,bytes:inv.bytes,selected:await MapStore.pref('selected'),entries:entries.sort((a,b)=>a[0].localeCompare(b[0]))}}""")
def vault_fingerprint(t):
 # Hash raw ciphertext in the browser instead of serializing millions of bytes across Playwright.
 return t.evaluate("""async()=>{const d=await new Promise((r,j)=>{const q=indexedDB.open('kinoko-gps-v5944-vault',1);q.onsuccess=()=>r(q.result);q.onerror=j});try{const v=await new Promise((r,j)=>{const q=d.transaction('vault').objectStore('vault').get('catalog');q.onsuccess=()=>r(q.result);q.onerror=j});for(const b of [v.index,...v.records]){b.bytes=b.cipher.byteLength;b.cipher=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b.cipher)),x=>x.toString(16).padStart(2,'0')).join('')}return v}finally{d.close()}}""")
def save_map(t,n):
 if not t.evaluate('mapManager.open'):tap(t,'mapManagerOpen')
 tap(t,'mPlanTab');t.locator('#mName').fill('合成地図'+str(n))
 t.evaluate("mRadius.value=300;mRadius.dispatchEvent(new Event('input'))")
 t.locator('#mMin').select_option('15');t.locator('#mMax').select_option('16')
 if n==2:t.locator('#mSource').select_option('pale')
 wait(t,'!mSave.disabled');tap(t,'mSave');wait(t,'!kinokoMapBusy',40)
 assert t.evaluate('MapStore.list().then(r=>r.length)')==n
 tap(t,'mClose')
def layouts(t,label):
 for w,h in [(320,568),(360,640),(390,844),(390,690),(768,1024),(1280,800),(844,390),(568,320)]:
  t.set_viewport_size({'width':w,'height':h});t.wait_for_timeout(130)
  data=t.evaluate("""()=>({w:document.documentElement.scrollWidth,h:document.documentElement.scrollHeight,view:innerHeight,footer:document.querySelector('footer').getBoundingClientRect().bottom,map:map.getBoundingClientRect().height,card:heights.getBoundingClientRect().right<=review.getBoundingClientRect().left})""")
  assert data['w']<=w and data['card'],(label,w,h,data)
  if h>=568 and w<=390:assert data['footer']<=h+2,(label,w,h,data)
  if (w,h) in [(390,844),(1280,800),(844,390)]:shot(t,f'gps5945-{label}-{w}')
 t.set_viewport_size({'width':390,'height':844});t.wait_for_timeout(120)
def direct_save(t,pw=PW,new=False):
 tap(t,'saveMain');wait(t,'!kinokoVaultBusy&&!vaultForm.hidden');password(t,pw,new)
def mock_voice(t):
 t.evaluate("""()=>{window.voiceCalls=0;window.voiceAvailability='available';window.voiceMode='success';class TestSpeech{static async available(x){if(!x.processLocally||x.langs[0]!=='ja-JP')throw Error('unsafe');return voiceAvailability} get processLocally(){return this.local||false}set processLocally(v){this.local=v}start(){if(!this.local)throw Error('unsafe');voiceCalls++;window.fakeSpeech=this;this.onstart?.();if(voiceMode==='success'){const r=[{transcript:'シイタケ'}];r.isFinal=true;this.onresult?.({results:[r]});this.onend?.()}else if(voiceMode==='deny'){this.onerror?.({error:'not-allowed'});this.onend?.()}}abort(){this.onend?.()}}Object.defineProperty(window,'SpeechRecognition',{value:TestSpeech,configurable:true})}""")
def run(p,tmp,baseline):
 start(baseline);profile=tmp/'profile';c=context(p,profile,'Mozilla/5.0 (Linux; Android 11; Test) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36')
 t=c.pages[0];t.goto(URL);ready(t);assert '4.4' in t.locator('#pwaBadge').inner_text()
 for n in [20,40]:
  explore(t,n);open_save(t);password(t,new=n==20)
 for i in range(1,4):save_map(t,i)
 before=row(t);maps=maps_snapshot(t);assert len(before['records'])==2 and len(maps['rows'])==3
 unlock(t);raw_before=[]
 for i in range(2):
  select(t,i);raw_before.append(t.evaluate('restoredRecord'));tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
 tap(t,'historyLock');report('actual 4.4 baseline: two encrypted records, three map regions, SHA-256 for every tile')
 # An unavailable server cannot apply a new build; old data stays byte-identical.
 stop();tap(t,'pwaOpen');wait(t,'!pwaUpdate.disabled');tap(t,'pwaUpdate');wait(t,'!pwaUpdate.disabled',35);check(t,'pwaApply.hidden');tap(t,'pwaClose');assert row(t)==before and maps_snapshot(t)==maps
 report('failed update with PC stopped retained original data')
 start();update(t);assert '4.5' in t.locator('#pwaBadge').inner_text()
 assert row(t)==before and maps_snapshot(t)==maps
 man=t.evaluate("fetch('./manifest.webmanifest').then(r=>r.json())");assert (man['id'],man['start_url'],man['scope'],man['short_name'],man['name'])==('/kinoko-pwa/','/kinoko-pwa/','/kinoko-pwa/','探索ナビ','キノコ探索ナビ')
 unlock(t)
 for i in range(2):
  select(t,i);assert t.evaluate('restoredRecord')==raw_before[i];tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
 tap(t,'historyLock');assert row(t)==before and maps_snapshot(t)==maps
 report('4.4 -> 4.5 actual SW update: byte-identical vault/map records and tile SHA, decrypted ALL fields, stable app ID, new short_name')
 layouts(t,'ready');tap(t,'toggle');t.evaluate('clearInterval(timer);advance(55)');check(t,"view==='follow'&&center.getAttribute('aria-pressed')==='true'");layouts(t,'running')
 tap(t,'in');check(t,"view==='follow'");tap(t,'north');t.wait_for_timeout(600);check(t,"view==='follow'")
 box=t.locator('#route').bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']*.64
 t.mouse.move(x,y);t.mouse.down();t.mouse.move(x+65,y+35,steps=6);t.mouse.up();check(t,"view==='manual'&&followLabel.textContent==='追従OFF'");shot(t,'gps5945-follow-off')
 tap(t,'center');check(t,"view==='follow'");shot(t,'gps5945-follow-on');t.evaluate("window.anchor0=followAnchor;mode='still';advance(10)");check(t,'followAnchor===anchor0||vector(followAnchor,anchor0).d<8')
 t.evaluate("mode='bad';advance(5)");check(t,"problem==='精度低下'");tap(t,'pinAdd');check(t,'!editor.open&&pins.length===0');t.evaluate("mode='normal';advance(20);window.pressedFix=JSON.stringify(demoEvidence.copy(fix))")
 tap(t,'pinAdd');check(t,'JSON.stringify(draft.p)===pressedFix');shot(t,'gps5945-voice-editor')
 mock_voice(t);t.locator('#mushroom').fill('し先');tap(t,'voiceName');wait(t,"mushroom.value.includes('シイタケ')");check(t,'voiceCalls===1&&JSON.stringify(draft.p)===pressedFix')
 t.locator('#mushroom').fill('シイタケ');t.locator('#memo').fill('ｼｲ しい シイ AＢ <img src=x>');t.evaluate("voiceMode='deny'");tap(t,'voiceMemo');wait(t,"voiceStatus.textContent.includes('できません')");check(t,"memo.value.includes('ｼｲ')")
 t.evaluate("voiceMode='wait'");tap(t,'voiceMemo');wait(t,'!voiceStop.hidden&&voiceCalls===3');tap(t,'voiceStop');check(t,"memo.value.includes('ｼｲ')&&voiceStop.hidden")
 t.evaluate("voiceAvailability='downloadable'");tap(t,'voiceMemo');wait(t,"voiceStatus.textContent.includes('利用できません')");check(t,'voiceCalls===3')
 t.evaluate("Object.defineProperty(window,'SpeechRecognition',{value:undefined,configurable:true});Object.defineProperty(window,'webkitSpeechRecognition',{value:undefined,configurable:true})");tap(t,'voiceMemo');check(t,"voiceStatus.textContent.includes('対応していません')&&voiceCalls===3")
 tap(t,'writePin');tap(t,'pinDetail [data-close]');check(t,"markers.length===1&&Math.hypot(markers[0].x-projection(pins[0].p.x,pins[0].p.y)[0],markers[0].y-projection(pins[0].p.x,pins[0].p.y)[1])<1e-6")
 shot(t,'gps5945-pin-exact');tap(t,'north');t.wait_for_timeout(700);check(t,"Math.hypot(markers[0].x-projection(pins[0].p.x,pins[0].p.y)[0],markers[0].y-projection(pins[0].p.x,pins[0].p.y)[1])<1e-6")
 t.evaluate('mode="normal";advance(20)');tap(t,'end');tap(t,'ok');check(t,"phase==='done'&&!saveMain.hidden&&state.textContent.includes('未保存')");layouts(t,'unsaved')
 tap(t,'toggle');check(t,"document.getElementById('confirm').open");tap(t,'cancel');check(t,"phase==='done'&&!saveMain.hidden")
 before_new=row(t);expected=t.evaluate('demoEvidence.capture()');tap(t,'saveMain');wait(t,'!kinokoVaultBusy')
 password(t,WRONG);check(t,"!vaultError.hidden&&vaultError.textContent.includes('違う')&&document.activeElement===vaultPass&&phase==='done'");shot(t,'gps5945-wrong-passphrase');assert row(t)==before_new
 # Transaction failure while direct save stays retryable.
 t.evaluate("()=>{window.origPut=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(...a){if(this.name==='vault')throw new DOMException('test','QuotaExceededError');return origPut.apply(this,a)}}")
 password(t);check(t,"vaultError.textContent.includes('容量')&&phase==='done'&&pins.length===1");assert row(t)==before_new
 t.evaluate('()=>{IDBObjectStore.prototype.put=origPut}');password(t);check(t,"phase==='ready'&&savedNotice&&state.textContent==='保存済み'&&saveMain.hidden");assert len(row(t)['records'])==3;shot(t,'gps5945-saved')
 report('state-specific direct save / no duplicate / confirmation / wrong key focused / quota retains draft / actual commit')
 tap(t,'historyMain');wait(t,'!kinokoVaultBusy');password(t);assert t.locator('.history-open').count()==3
 t.locator('#historyQuery').fill('しい');assert t.locator('.history-open').count()==1
 check(t,"Array.from(historyRows.querySelectorAll('mark')).some(n=>n.textContent==='ｼｲ')&&Array.from(historyRows.querySelectorAll('mark')).some(n=>n.textContent==='しい')&&Array.from(historyRows.querySelectorAll('mark')).some(n=>n.textContent==='シイ')")
 t.locator('#historyQuery').fill('ab');assert t.locator('.history-open').count()==1;check(t,"historyRows.querySelector('mark').textContent==='AＢ'")
 t.locator('#historyQuery').fill('<img');assert t.locator('.history-open').count()==1;check(t,"!historyRows.querySelector('img,script')")
 t.locator('#historyQuery').fill('しい');tap(t,'historyFilters summary')
 t.locator('#historyTimeRange').select_option('0,30');t.locator('#historyDistRange').select_option('0,500');assert t.locator('.history-open').count()==1
 t.locator('#historyTimeRange').select_option('30,60');assert t.locator('.history-open').count()==0
 # Boundary logic independently verifies all presets and custom inclusive/exclusive values.
 for kind,mult,opts in [('Time',60,[(0,30),(30,60),(60,120),(120,180),(180,None)]),('Dist',1,[(0,500),(500,1000),(1000,3000),(3000,5000),(5000,None)])]:
  for a,b in opts:
   t.locator('#history'+kind+'Range').select_option(f'{a},{b if b is not None else ""}')
   got=t.evaluate(f"HistorySearch.range('{kind}',{mult}).map(v=>Number.isFinite(v)?v:null)")
   assert got==[a*mult,b*mult if b is not None else None]
 t.locator('#historyTimeRange').select_option('custom');t.locator('#historyMinTime').fill('5');t.locator('#historyMaxTime').fill('2');check(t,'!historyFilterError.hidden');tap(t,'historyClear');assert t.locator('.history-open').count()==3
 t.locator('#historyQuery').fill('しい');t.locator('#historyTimeRange').select_option('0,30');t.locator('#historyDistRange').select_option('0,500');shot(t,'gps5945-search')
 select(t);exact_pre(t,expected);layouts(t,'replay');tap(t,'replayLast');check(t,'elapsed===restoredRecord.elapsed&&metres===restoredRecord.metres')
 tap(t,'replayLock');check(t,"!restoredRecord&&!historyRows.querySelector('mark')&&!historyQuery.value&&!historyTimeRange.value&&!historyDistRange.value")
 report('Unicode original-span multihighlight / XSS-safe / combined range filters / boundaries / clear / all-field restore / replay layout and lock')
 # Save and restore 1/3/5-hour full sample records; batch clock advance models the same samples, not real elapsed time.
 record_sizes=[]
 for duration in [3600,10800,18000]:
  tap(t,'sim');t.locator('#durationChoice').select_option(str(duration));t.locator('#speed').select_option('120');shot(t,'gps5945-long-mode') if duration==18000 else None
  tap(t,'apply');tap(t,'toggle')
  if duration==18000:
   t.evaluate('clearInterval(timer);advance(6000)');tap(t,'pinAdd');t.locator('#mushroom').fill('タマゴタケ');tap(t,'writePin');tap(t,'pinDetail [data-close]');tap(t,'toggle');t.wait_for_timeout(250);tap(t,'toggle')
   t.evaluate('advance(6000)');tap(t,'pinAdd');t.locator('#mushroom').fill('シイタケ');tap(t,'writePin');tap(t,'pinDetail [data-close]');tap(t,'heights');check(t,'detail.open');tap(t,'dismiss');tap(t,'north');tap(t,'in');tap(t,'out');t.evaluate('advance(6001)')
  else:t.evaluate(f'clearInterval(timer);advance({duration})')
  check(t,f"phase==='done'&&elapsed==={duration}&&lastSample==={duration}")
  data=t.evaluate('demoEvidence.capture()');assert len({p['time'] for p in data['samples']})==duration+1
  if duration==18000:assert len(data['discoveries'])==2 and len(data['pauses'])==1
  record_sizes.append((duration,len(json.dumps(data,ensure_ascii=False).encode()),data['metres']))
  direct_save(t);check(t,"phase==='ready'&&savedNotice")
 report('full 1/3/5-hour synthetic records captured and encrypted; sizes '+repr(record_sizes))
 saved=vault_fingerprint(t);assert len(saved['records'])==6
 c.close();stop();c=context(p,profile,'Mozilla/5.0 (Linux; Android 16; Test) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Mobile Safari/537.36');c.set_offline(True);t=c.pages[0];t.goto(URL);ready(t)
 assert vault_fingerprint(t)==saved and maps_snapshot(t)==maps
 unlock(t);assert t.locator('.history-open').count()==6
 select(t);check(t,'restoredRecord.elapsed===18000&&pins.length===2');seek(t,9000);check(t,'Math.abs(elapsed-9000)<2&&fix.alt===restoredRecord.altitudes.find(a=>a[0]===Math.floor(elapsed))[1]');tap(t,'replayLast');check(t,'elapsed===18000');tap(t,'replayLock')
 report('offline server-off browser restart: six records, three map regions, 5h replay')
 assert not errors,errors;assert not external,external;report('zero JS exceptions / external requests, no actual microphones or GPS sampled')
 c.close()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--baseline',required=True,type=pathlib.Path);args=a.parse_args()
 try:
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run(p,pathlib.Path(d),args.baseline.resolve())
 finally:stop()
