from suite import *
import tempfile
def build(p,name):
 p.fill('#name',name);p.click('#build');wait(p,'!lock&&active&&!creating')
def save(p,secure,path):
 if secure:p.fill('#pw',secret)
 with p.expect_download() as d:
  p.click('#seal' if secure else '#plain')
  if not secure:p.click('#ok')
 d.value.save_as(path)
 assert d.value.suggested_filename.startswith("map-") and 'CASE' not in d.value.suggested_filename
 assert '未確認' in p.inner_text('#receipt')
def verify(p,path,pw=secret,ok=True):
 p.fill('#pw',pw);p.set_input_files('#read',path);wait(p,'!lock')
 assert ('内容一致' if ok else '未完了') in p.inner_text('#receipt')
def opened(p,path,pw='',ok=True):
 p.fill('#pw',pw);p.set_input_files('#load',path);p.wait_for_selector('#question[open]');assert ('発行元は未確認' in p.inner_text('#ask'))==ok
 p.click('#ok');wait(p,'!lock')
def storage(p):
 return p.evaluate('''async()=>[localStorage.length,sessionStorage.length,(await indexedDB.databases()).length,(await caches.keys()).length,document.cookie.length,location.search.length,location.hash.length,performance.getEntriesByType('resource').filter(a=>!a.name.startsWith('file:')).length]''')
with sync_playwright() as w, tempfile.TemporaryDirectory() as td:
 d=P(td);b=w.chromium.launch(executable_path=os.environ['CHROMIUM'])
 p=start(b,app,False);snap(p,'01-public')
 p.fill('#search','富士');assert p.locator('#matches button').count();p.fill('#search','')
 p.click('#rect');bb=p.locator('#map').bounding_box()
 p.mouse.move(bb['x']+bb['width']*.45,bb['y']+bb['height']*.45);p.mouse.down();p.mouse.move(bb['x']+bb['width']*.6,bb['y']+bb['height']*.6,steps=4);p.mouse.up()
 assert p.evaluate('P!==null&&val("width")==="0"')
 p.select_option('#width','2');p.select_option('#style','route');build(p,'公開用の試験地図')
 snap(p,'02-route');save(p,False,d/'copy.kmap');verify(p,d/'copy.kmap','');snap(p,'03-public-check')
 save(p,True,d/'new.kmenc');verify(p,d/'new.kmenc');assert decrypt((d/'new.kmenc').read_bytes())==(d/'copy.kmap').read_bytes()
 print('public plain and encrypted readback matched, direct overwrite path absent')
 p.click('#rename');p.fill('#newname','別名の公開例');p.click('#ok');wait(p,'!lock&&active.h.title==="別名の公開例"');assert p.is_disabled('#verify')
 p.click('#reuse');p.select_option('#style','land');build(p,'森林の例')
 assert p.evaluate('library.length===2')
 p.locator('#list button').nth(1).click();wait(p,'active.h.title==="別名の公開例"&&cache')
 p.click('#plus');p.click('#map',position={'x':320,'y':290});p.select_option('#mode',index=2);p.click('#follow')
 assert p.evaluate('document.querySelector("#mode").selectedIndex===2')
 p.click('#create');p.select_option('#style','relief');p.select_option('#width','32');p.select_option('#quality',index=2)
 p.set_input_files('#source',bases/'chubu.kbase');wait(p,'!lock&&M.names.length===9143')
 p.select_option('#width','32');p.click('#build');p.wait_for_selector('#cancel:visible')
 t=time.perf_counter();p.click('#cancel');wait(p,'!lock');print('cancel to idle ms',round((time.perf_counter()-t)*1000));assert p.evaluate('library.length===2')
 p.select_option('#width','1');build(p,'再試行');assert p.evaluate('library.length===3')
 assert not any(storage(p));p.close()
 p=start(b,app);p.select_option('#width','1');p.fill('#lat','35.361729');p.fill('#lon','138.728419');build(p,'合成試験図 11')
 assert p.is_hidden('#plain')
 snap(p,'04-private');save(p,True,samples/'test.kmenc')
 data=(samples/'test.kmenc').read_bytes();plain=decrypt(data);assert sha(plain)==p.evaluate('active.hash')
 save(p,True,d/'repeat.kmenc');data2=(d/'repeat.kmenc').read_bytes();assert decrypt(data2)==plain and data[8:24]!=data2[8:24] and data[24:36]!=data2[24:36]
 verify(p,samples/'test.kmenc',ok=False);verify(p,d/'repeat.kmenc');snap(p,'05-verified')
 print('2 unique envelopes and independent decryption, mismatch and readback')
 (samples/'truncated.kmap').write_bytes((samples/'public.kmap').read_bytes()[:-13])
 (samples/'damaged.kmenc').write_bytes(data[:-1]+bytes([data[-1]^1]))
 (d/'version.kmenc').write_bytes(b'KMAPENC9'+data[8:])
 (d/'salt.kmenc').write_bytes(data[:8]+bytes([data[8]^1])+data[9:])
 for path,pw in [(samples/'test.kmenc','wrong-sample-11'),(samples/'damaged.kmenc',secret),(samples/'truncated.kmap',''),(d/'version.kmenc',secret),(d/'salt.kmenc',secret)]:
  opened(p,path,pw,False);assert p.evaluate('active.hash')==sha(plain) and p.evaluate('library.length===1&&!val("pw")')
 snap(p,'06-reject')
 p.click('#reuse');p.click('#view');p.click('#remove');p.click('#ok')
 wait(p,'!library.length',5)
 assert p.evaluate('!active&&!B&&!val("name")&&!val("lat")&&!document.body.innerText.includes("合成試験図 11")')
 opened(p,samples/'test.kmenc',secret);assert p.evaluate('active.hash')==sha(plain)
 snap(p,'07-origin')
 # Quota, denied, cancellation and cryptographic provider errors at the output boundary.
 for err in ['QuotaExceededError','NotAllowedError','AbortError','OperationError']:
  res=p.evaluate('''async ([err,pass])=>{
   let a=HTMLAnchorElement.prototype.click,k=crypto.subtle.encrypt,n=0;
   HTMLAnchorElement.prototype.click=function(){n++;throw new DOMException('test',err)};
   if(err==='OperationError')crypto.subtle.encrypt=async()=>{throw new DOMException('test',err)};
   try{$('pw').value=pass;await save(true);return [n,!active.receipt,!val('pw'),!lock]}
   finally{HTMLAnchorElement.prototype.click=a;crypto.subtle.encrypt=k}
  }''',[err,secret])
  assert res==[int(err!='OperationError'),True,True,True],res
 snap(p,'08-save-error')
 save(p,True,d/'rescue.kmenc');verify(p,d/'rescue.kmenc')
 assert p.evaluate('active.hash')==sha(plain)
 print('5 invalid inputs retained prior map, 4 output failures and retry')
 p.click('#wipe');p.wait_for_url('**/locked.html');snap(p,'09-locked');p.click('a');p.wait_for_url('**/index.html');p.click('#secure');wait(p,'M&&!lock')
 assert p.evaluate('!active&&!library.length&&!val("pw")')
 p.evaluate('deadline=Date.now()-1');p.wait_for_url('**/locked.html')
 p.close()
 p=start(b,app);p.click('#view');opened(p,d/'rescue.kmenc',secret);assert p.evaluate('active.hash')==sha(plain)
 p.evaluate("Object.defineProperty(document,'hidden',{value:true});document.dispatchEvent(new Event('visibilitychange'))")
 p.wait_for_url('**/locked.html');p.close();print('manual, elapsed clock and hidden lock, new context restored')
 p=start(b,app);p.select_option('#width','16');p.click('#build');p.wait_for_selector('#cancel:visible');p.close()
 p=start(b,app);p.click('#view');opened(p,d/'rescue.kmenc',secret);p.fill('#pw',secret);p.evaluate('$("seal").click()');p.close()
 assert sha(decrypt((d/'rescue.kmenc').read_bytes()))==sha(plain)
 print('close during generation and encryption, existing file retained')
 b.close();print('network / JS / console errors',events);assert not events
