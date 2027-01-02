from suite import *
import tempfile,zlib,math,io,zipfile
marker='合成地図-MARKER-11-XYV';x=138.725813;y=35.362947
def scan(root):
 tokens=[marker,'MARKER-11-XYV','検索-11-SYNTH',secret]
 for v in [x,y]:tokens.extend(f'{v:.{n}f}' for n in (4,5,6))
 tokens+= [json.dumps(marker)[1:-1]]
 patterns=[s.encode(e) for s in tokens for e in ['utf8','utf-16le','utf-16be']]
 patterns+=[struct.pack(e,*pair) for pair in [(x,y),(y,x)] for e in ['<dd','>dd','<ff','>ff']]
 patterns+=[struct.pack(e,v) for v in [x,y] for e in ['<d','>d']]
 found=set();count=compressed=skip=0
 def search(raw):
  for i,s in enumerate(patterns):
   if s in raw:found.add(i)
 for f in root.rglob('*'):
  if f.is_symlink() or not f.is_file():continue
  try:
   if f.stat().st_size>64e6:skip+=1;continue
   b=f.read_bytes()
  except OSError:skip+=1;continue
  count+=1;search(b);search(f.name.encode())
  if b[:2]==b'PK' and zipfile.is_zipfile(io.BytesIO(b)):
   with zipfile.ZipFile(io.BytesIO(b)) as a:
    for e in a.infolist()[:250]:
     if e.file_size<=8e6:search(a.read(e));compressed+=1
  for sig,method in [(b'\x1f\x8b\x08',31),(b'x\x9c',15),(b'x\xda',15)]:
   at=b.find(sig);tries=0
   while at>=0 and tries<200:
    try:
     d=zlib.decompressobj(method);o=d.decompress(b[at:at+8000000],8000000)
     if d.eof:search(o);compressed+=1
    except zlib.error:pass
    tries+=1;at=b.find(sig,at+2)
 print('files compressed skipped matches',count,compressed,skip,sorted(found))
 assert not found
with tempfile.TemporaryDirectory() as t,sync_playwright() as w:
 root=P(t);tmp=root/'temp';tmp.mkdir()
 def ctx():
  return w.chromium.launch_persistent_context(root/'profile',executable_path=os.environ['CHROMIUM'],offline=True,env={**os.environ,'TMPDIR':str(tmp)},accept_downloads=True)
 def new(c):
  p=c.new_page();watch(p);p.goto((app/'index.html').as_uri());p.evaluate('start(true)');wait(p,'M&&!lock');return p
 c=ctx();p=new(c)
 def mark():
  p.evaluate('''([x,y,label])=>{$('width').value='1';center(x,y,label);$('search').value='検索-11-SYNTH'}''',[x,y,marker])
 mark();p.evaluate('document.getElementById("build").click()');wait(p,'!lock&&active')
 with p.expect_download() as download:p.evaluate("pw=>{$('pw').value=pw;$('seal').click()}",secret)
 path=root/'trial.kmenc';download.value.save_as(path);assert marker.encode() in decrypt(path.read_bytes())
 p.evaluate('''async pw=>{const old=crypto.subtle.encrypt;crypto.subtle.encrypt=async()=>{throw Error()};try{$('pw').value=pw;await save(true)}finally{crypto.subtle.encrypt=old}}''',secret)
 for err in ['QuotaExceededError','NotAllowedError']:
  p.evaluate('''async ([pw,err])=>{const old=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=()=>{throw new DOMException('test',err)};try{$('pw').value=pw;await save(true)}finally{HTMLAnchorElement.prototype.click=old}}''',[secret,err])
 p.fill('#pw','another-invalid');p.set_input_files('#load',path);p.wait_for_selector('#question[open]');p.click('#ok');wait(p,'!lock')
 p.click('#reuse');mark();p.evaluate("$('build').click();$('cancel').click()");wait(p,'!lock')
 for i in [1,2]:
  p.evaluate("$('build').click()");wait(p,'!lock&&active')
  if i==1:p.click('#reuse')
 p.evaluate('show(library[1])')
 print('local/session/IDB/cache/worker',p.evaluate('''async()=>[localStorage.length,sessionStorage.length,(await indexedDB.databases()).length,(await caches.keys()).length,navigator.serviceWorker?.controller?1:0]'''))
 p.click('#wipe');p.wait_for_url('**/locked.html');p.close();c.close();scan(root)
 c=ctx();p=new(c);assert p.evaluate('!active&&!library.length&&!val("pw")')
 mark();p.evaluate("$('build').click()");p.close();c.close();scan(root)
 c=ctx();p=new(c);mark();p.evaluate("$('build').click()");wait(p,'!lock&&active');p.evaluate("pw=>{$('pw').value=pw;$('seal').click()}",secret);p.close();c.close();scan(root)
 print('events',events);assert not events
