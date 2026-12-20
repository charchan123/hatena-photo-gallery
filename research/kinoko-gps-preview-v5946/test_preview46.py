"""4.5.1→4.6 exact upgrade, synthetic UI, mock voice, count/size tests.
Never real microphone, geolocation, or external requests. Use actual 4.5.1 ZIP directory."""
from test_preview45 import *
from test_vault import *
SIZES=[(320,568),(360,640),(390,844),(390,690),(768,1024),(1280,800),(844,390),(568,320),(390,350)]
UA11='Mozilla/5.0 (Linux; Android 11; Test) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36'
UA16='Mozilla/5.0 (Linux; Android 16; Test) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Mobile Safari/537.36'
def digest(t,expr):
 return t.evaluate(f"""async()=>{{const b=new TextEncoder().encode(JSON.stringify({expr}));return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('')}}""")
def new_record(t,duration=9,voice=False,new=False,label='シイタケ'):
 if duration==18000:
  tap(t,'sim');t.locator('#durationChoice').select_option('18000');t.locator('#speed').select_option('120');tap(t,'apply')
 tap(t,'toggle');t.evaluate(f'clearInterval(timer);advance({6000 if duration==18000 else duration})')
 if duration==18000 or voice:
  tap(t,'pinAdd');t.locator('#mushroom').fill(label);t.locator('#memo').fill('合成のみ・観察メモ');tap(t,'writePin');tap(t,'pinDetail [data-close]')
 if duration==18000:
  tap(t,'toggle');t.wait_for_timeout(220);tap(t,'toggle');t.evaluate('advance(6000)');tap(t,'pinAdd');t.locator('#mushroom').fill('タマゴタケ');tap(t,'writePin');tap(t,'pinDetail [data-close]');t.evaluate('advance(6001)');check(t,"phase==='done'&&elapsed===18000&&pins.length===2")
 else:
  tap(t,'end');tap(t,'ok')
 direct_save(t,new=new);check(t,"phase==='ready'&&savedNotice")
def check_shell(t,id):
 v=t.evaluate("""id=>{const d=document.getElementById(id),h=d.querySelector('.dialog-head'),b=d.querySelector('.dialog-body'),x=h.querySelector('button');const a=x.getBoundingClientRect();b.scrollTop=0;const initial=b.scrollTop;b.scrollTop=b.scrollHeight;const z=x.getBoundingClientRect();const hit=document.elementFromPoint(z.x+z.width/2,z.y+z.height/2);const result={d:d.open,reachable:z.top>=-1&&z.bottom<=innerHeight+1&&z.left>=0&&z.right<=innerWidth+1,stable:Math.abs(a.y-z.y)<1,hit:x===hit||x.contains(hit),scroll:b.scrollTop>initial,overflow:b.scrollWidth-b.clientWidth};return result}""",id)
 assert v['d'] and v['reachable'] and v['stable'] and v['hit'] and v['overflow']<=2,(id,t.viewport_size,v)
 return v['scroll']
def mock(t):
 t.evaluate("""()=>{window.voiceCalls=0;window.installCalls=0;window.voiceAvailability='available';window.voiceMode='success';window.transcript='ベニテングタケ、倒木の近くに3本発生';class SpeechMock{static async available(x){if(!x.processLocally||x.langs[0]!=='ja-JP')throw Error('unsafe');return voiceAvailability}static async install(x){if(!x.processLocally||x.langs[0]!=='ja-JP')throw Error('unsafe');installCalls++;voiceAvailability='available';return true}get processLocally(){return this.local||false}set processLocally(v){this.local=v}start(){if(!this.local)throw Error('unsafe');voiceCalls++;window.fakeSpeech=this;this.onstart?.();if(voiceMode==='success'){const r=[{transcript}];r.isFinal=true;this.onresult?.({results:[r]});this.onend?.()}else if(voiceMode==='deny'){this.onerror?.({error:'not-allowed'});this.onend?.()}else if(voiceMode==='fail'){this.onerror?.({error:'no-speech'});this.onend?.()}}abort(){this.onend?.()}}Object.defineProperty(window,'SpeechRecognition',{value:SpeechMock,configurable:true})}""")
def map_add(t,n):
 # Real repository API & actual generated image tiles, deliberately small and shared.
 return t.evaluate("""async n=>{const s=MapStore.sample('topo'),d={center:[.5,.5],radius:100,min:15,max:15};let p=MapStore.plan(s,d.center,d.radius,d.min,d.max);const r=await MapStore.createOrStage({name:'合成地域 '+n,source:s,plan:p,draft:d});const result=await MapStore.run(r.id,s,MapRender.sourceBlob);if(!result.active||result.job)throw Error('map failed');return result.active.bytes}""",n)
def run(p,tmp,base):
 start(base);profile=tmp/'profile';c=context(p,profile,UA16);t=c.pages[0];t.goto(URL);ready(t)
 assert t.locator('#pwaBadge').inner_text().startswith('4.5.1 ·')
 for i in range(4):new_record(t,10+i*6,True,new=i==0)
 new_record(t,18000)
 for i in range(1,4):save_map(t,i)
 before=vault_fingerprint(t);maps=maps_snapshot(t);assert len(before['records'])==5 and len(maps['rows'])==3
 man=t.evaluate("fetch('./manifest.webmanifest').then(r=>r.json())")
 unlock(t);raw_before=[]
 for i in range(5):
  select(t,i);raw_before.append(digest(t,'restoredRecord'));tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
 tap(t,'historyLock')
 stop();tap(t,'pwaOpen');tap(t,'pwaUpdate');wait(t,'!pwaUpdate.disabled',35);check(t,'pwaApply.hidden');tap(t,'pwaClose')
 assert vault_fingerprint(t)==before and maps_snapshot(t)==maps
 report('actual 4.5.1 baseline 3 maps + 5 histories including 5h, failed update retained byte-identical encrypted rows and map hashes')
 start();update(t);assert t.locator('#pwaBadge').inner_text().startswith('4.6 ·')
 assert t.evaluate("fetch('./manifest.webmanifest').then(r=>r.json())")==man
 assert vault_fingerprint(t)==before and maps_snapshot(t)==maps
 unlock(t)
 for i in range(5):
  select(t,i);assert digest(t,'restoredRecord')==raw_before[i];tap(t,'replayLast')
  if i==0:check(t,'elapsed===18000&&pins.length===2')
  tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
 tap(t,'historyLock')
 report('actual 4.5.1→4.6 SW update: full encrypted envelope + map hashes + every decrypted field match, old passphrase and manifest unchanged')
 # Full UI shell across eight sizes and a keyboard-sized viewport. Native
 # dialog showModal only for static detail examples; operational close paths for others.
 for w,h in SIZES:
  t.set_viewport_size({'width':w,'height':h});t.wait_for_timeout(100)
  print('layout',w,h,flush=True);tap(t,'pwaOpen');wait(t,"storageSummary.textContent.includes('暗号化履歴')");check_shell(t,'pwaDialog');tap(t,'pwaClose')
  tap(t,'sim');check_shell(t,'panel');tap(t,'close')
  tap(t,'mapManagerOpen');wait(t,'mRegions.children.length===3');check_shell(t,'mapManager');tap(t,'mClose')
  open_restore(t);check_shell(t,'vaultDialog');tap(t,'vaultClose')
 for id in ['detail','book','pinDetail','story']:
  t.evaluate("id=>document.getElementById(id).showModal()",id)
  check_shell(t,id);t.evaluate("id=>document.getElementById(id).close()",id)
 t.set_viewport_size({'width':390,'height':844});tap(t,'pwaOpen');wait(t,"storageSummary.textContent.includes('暗号化履歴')");shot(t,'gps5946-storage-390');tap(t,'pwaClose')
 report('common header 4 operational dialogs × 9 viewports + 4 detail dialogs; no horizontal overflow, close reachable after scrolling')
 # Voice mock, explicit install/diagnostic (no network), preference persistence.
 mock(t);tap(t,'sim');t.locator('#voicePriority').select_option('voice');t.evaluate("panel.querySelector('.dialog-body').scrollTop=0");shot(t,'gps5946-voice-settings');t.evaluate("voiceAvailability='downloadable'");tap(t,'voiceCheck');wait(t,'!voicePrepare.hidden');check(t,'installCalls===0&&voiceCalls===0');shot(t,'gps5946-diagnosis');tap(t,'voicePrepare');wait(t,"voiceDiagnosis.textContent.includes('利用可能')&&!voiceCheck.disabled");check(t,'installCalls===1&&voiceCalls===0');tap(t,'apply')
 check(t,"localStorage.getItem('kinoko.preview.voicePriority.v1')==='voice'")
 tap(t,'toggle');t.evaluate('clearInterval(timer);advance(50)');tap(t,'pinAdd')
 check(t,"voiceCalls===0&&document.activeElement===voiceName");stamp0=t.evaluate('JSON.stringify([draft.p,draft.foundAt])')
 for w,h in SIZES:
  t.set_viewport_size({'width':w,'height':h});t.wait_for_timeout(100);check_shell(t,'editor')
 t.set_viewport_size({'width':390,'height':844});t.evaluate("editor.querySelector('.dialog-body').scrollTop=0");shot(t,'gps5946-voice-main-390')
 t.locator('#combined summary').click();tap(t,'voiceBoth');wait(t,'!voiceUse.hidden');check(t,"voiceCalls===1&&mushroom.value===''&&voiceRaw.value.includes('倒木')&&voicePreview.textContent.includes('ベニテングタケ')");shot(t,'gps5946-voice-split-390')
 tap(t,'voiceUse');check(t,"mushroom.value==='ベニテングタケ'&&memo.value==='倒木の近くに3本発生'")
 t.evaluate("transcript='追加メモ'");tap(t,'voiceMemo');check(t,"memo.value.includes('追加メモ')")
 t.evaluate("transcript='シイタケ'");tap(t,'voiceName');check(t,"mushroom.value.includes('シイタケ')")
 t.locator('#mushroom').fill('シイタケ');t.locator('#memo').fill('既存メモ')
 # decline replace (override confirm only during this test)
 t.locator('#voiceRaw').fill('名前不明、白い小さなキノコが群生');tap(t,'voiceSplit')
 t.evaluate("window.oldConfirm=window.confirm;window.confirm=()=>false");tap(t,'voiceUse');check(t,"mushroom.value==='シイタケ'&&memo.value==='既存メモ'")
 t.evaluate("window.confirm=oldConfirm");tap(t,'voiceUse');check(t,"mushroom.value===''&&memo.value.includes('白い')&&category.value==='不明・候補名'")
 # Conservative local split examples and ambiguous candidate
 assert t.evaluate("""()=>['べにてんぐたけ、倒木','シイタケ、傘5cm','名前はハナイグチ、メモはカラマツ林','ヤマドリタケモドキ','名前不明、白い'].map(x=>KinokoVoice.split(x)?.name??null)""")==['ベニテングタケ','シイタケ','ハナイグチ','ヤマドリタケモドキ','']
 assert t.evaluate("KinokoVoice.split('シイタケモドキのようなもの')") is None
 t.evaluate("voiceMode='deny'");tap(t,'voiceBoth');wait(t,"voiceStatus.textContent.includes('拒否')");t.evaluate("voiceMode='fail'");tap(t,'voiceBoth');wait(t,"voiceStatus.textContent.includes('聞き取れ')")
 t.evaluate("voiceMode='wait'");tap(t,'voiceBoth');wait(t,'!voiceStop.hidden');tap(t,'voiceStop');check(t,"voiceStop.hidden&&memo.value.includes('白い')")
 t.evaluate("voiceAvailability='downloadable'");tap(t,'voiceBoth');wait(t,"voiceStatus.textContent.includes('未準備')");check(t,'installCalls===1')
 t.evaluate("voiceAvailability='downloading'");tap(t,'voiceBoth');wait(t,"voiceStatus.textContent.includes('準備中')")
 t.evaluate("voiceAvailability='unavailable'");tap(t,'voiceBoth');wait(t,"voiceStatus.textContent.includes('利用できません')");shot(t,'gps5946-voice-unavailable')
 t.evaluate("Object.defineProperty(window,'SpeechRecognition',{value:undefined,configurable:true});Object.defineProperty(window,'webkitSpeechRecognition',{value:undefined,configurable:true})");tap(t,'voiceBoth');wait(t,"voiceStatus.textContent.includes('対応していません')")
 tap(t,'voiceKeyboard');check(t,'document.activeElement===voiceRaw');t.locator('#voiceRaw').fill('シイタケ、手入力から振り分け');tap(t,'voiceSplit');tap(t,'voiceUse')
 check(t,"mushroom.value==='シイタケ'&&memo.value==='手入力から振り分け'&&category.value==='キノコ'");assert t.evaluate('JSON.stringify([draft.p,draft.foundAt])')==stamp0
 shot(t,'gps5946-voice-keyboard');t.set_viewport_size({'width':844,'height':390});shot(t,'gps5946-voice-landscape');t.set_viewport_size({'width':390,'height':844})
 tap(t,'writePin');tap(t,'pinDetail [data-close]');wait(t,'voiceRaw.value===""');check(t,'pins.length===1&&pins[0].name==="シイタケ"')
 # Tracking and accurate pins.
 check(t,"view==='follow'&&center.getAttribute('aria-pressed')==='true'");tap(t,'in');tap(t,'north');t.wait_for_timeout(450);check(t,"view==='follow'")
 check(t,"markers.length===1&&Math.hypot(markers[0].x-projection(pins[0].p.x,pins[0].p.y)[0],markers[0].y-projection(pins[0].p.x,pins[0].p.y)[1])<1e-6")
 tap(t,'end');tap(t,'ok');direct_save(t);check(t,"phase==='ready'&&savedNotice")
 # Advisory low quota rejects an additional save and retains the unsaved draft.
 pre=vault_fingerprint(t);tap(t,'toggle');t.evaluate('advance(12)');tap(t,'end');tap(t,'ok')
 t.evaluate("window.savedEstimate=navigator.storage.estimate;Object.defineProperty(navigator.storage,'estimate',{configurable:true,value:async()=>({usage:10000000,quota:10000001})})")
 tap(t,'saveMain');wait(t,'!kinokoVaultBusy');password(t);assert '容量' in state(t);assert vault_fingerprint(t)==pre;check(t,"phase==='done'&&demoEvidence.eligible()")
 t.evaluate("Object.defineProperty(navigator.storage,'estimate',{configurable:true,value:savedEstimate})");tap(t,'vaultClose');reset(t)
 report('advisory vault quota shortage refused addition; prior encrypted envelope unchanged and unsaved draft retained')
 report('voice mock available / explicit install / denial / no speech / cancel / downloadable/downloading/unavailable/unsupported / raw fallback split & confirmation / snapshot position/time / no automatic recording; 9 editor viewports')
 # After upgrade, exact baseline records still remain; test 32 region limit & pagination.
 begin_time=time.monotonic()
 for i in range(4,33):map_add(t,i)
 maps_big=maps_snapshot(t);assert len(maps_big['rows'])==32
 result=t.evaluate("""async()=>{const s=MapStore.sample('topo'),d={center:[.5,.5],radius:100,min:15,max:15};try{await MapStore.createOrStage({name:'limit',source:s,draft:d,plan:MapStore.plan(s,d.center,d.radius,d.min,d.max)});return 'bad'}catch(e){return e.code}}""");assert result=='REGION_LIMIT'
 tap(t,'mapManagerOpen');wait(t,'mRegions.children.length===10');check_shell(t,'mapManager');shot(t,'gps5946-map-scroll-390');tap(t,'mNextPage');wait(t,"mPage.textContent.startsWith('2 /')");check_shell(t,'mapManager');tap(t,'mNextPage');tap(t,'mNextPage');wait(t,'mRegions.children.length===2');tap(t,'mClose')
 assert maps_snapshot(t)==maps_big
 report('32 actual map regions incl 8/9/30, shared small tiles; 33rd refused; page list + fixed close. unique tile bytes='+str(maps_big['bytes'])+' elapsed_s='+str(round(time.monotonic()-begin_time,2)))
 # History capacity: 3 independent 5h records plus short histories through count cap.
 btime=time.monotonic()
 for i in range(2):new_record(t,18000)
 for i in range(8,30):new_record(t,10)
 hist=vault_fingerprint(t);assert len(hist['records'])==30
 hist_bytes=hist['index']['bytes']+sum(x['bytes'] for x in hist['records'])
 for x,y in zip(before['records'],hist['records']):assert x==y
 tap(t,'toggle');t.evaluate('advance(12)');tap(t,'end');tap(t,'ok');tap(t,'saveMain');wait(t,'!kinokoVaultBusy');password(t);assert '30件' in state(t);assert vault_fingerprint(t)==hist;tap(t,'vaultClose');reset(t)
 unlock(t);assert t.locator('.history-open').count()==15;check(t,"vaultCount.textContent.includes('30 / 30件')");check_shell(t,'vaultDialog');shot(t,'gps5946-history-scroll-390')
 tap(t,'historyNext');assert t.locator('.history-open').count()==15;t.locator('#historyQuery').fill('たまごたけ');assert t.locator('.history-open').count()==3;select(t);check(t,'restoredRecord.elapsed===18000');seek(t,9000);check(t,"Math.abs(elapsed-9000)<2&&fix.alt===restoredRecord.altitudes.find(a=>a[0]===Math.floor(elapsed))[1]");tap(t,'replayLast');tap(t,'replayLock');check(t,"!restoredRecord&&historyRows.children.length===0&&historyPages.hidden&&!('pages' in historyPages.dataset)")
 report('30 encrypted histories, 15/16/30 accepted, 31 refused unchanged; three complete 5h; pagination/search/seek/lock; ciphertext_bytes='+str(hist_bytes)+' elapsed_s='+str(round(time.monotonic()-btime,2)))
 # Offline browser restart / preference & data preserved.
 c.close();stop();c=context(p,profile,UA11);c.set_offline(True);t=c.pages[0];t.goto(URL);ready(t)
 assert maps_snapshot(t)==maps_big and vault_fingerprint(t)==hist
 tap(t,'sim');check(t,"voicePriority.value==='voice'");tap(t,'close')
 unlock(t);t.locator('#historyQuery').fill('タマゴタケ');assert t.locator('.history-open').count()==3;select(t);tap(t,'replayLast');shot(t,'gps5946-replay-390');t.set_viewport_size({'width':1280,'height':800});shot(t,'gps5946-replay-pc');tap(t,'replayLock')
 check(t,"Object.keys(localStorage).every(k=>k==='kinoko.preview.voicePriority.v1')&&Object.keys(sessionStorage).length===0")
 assert not errors,errors;assert not external,external
 report('full Chromium restart & loopback server stopped, offline, maps and history fingerprints unchanged, preference retained; no JS errors/unexpected external requests')
 c.close()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--baseline',required=True,type=pathlib.Path);args=a.parse_args()
 try:
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run(p,pathlib.Path(d),args.baseline.resolve())
 finally:stop()
