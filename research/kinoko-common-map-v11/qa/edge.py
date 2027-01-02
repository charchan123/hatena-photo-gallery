from suite import *
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['CHROMIUM']);c=b.new_context(offline=True)
 p=c.new_page();q=c.new_page()
 for f in (p,q):
  watch(f);f.goto((app/'index.html').as_uri())
  assert f.evaluate('!library.length&&!active')
  f.evaluate('start(true)');wait(f,'M&&!lock')
 for width in (1024,1366,1920):
  p.set_viewport_size({'width':width,'height':850})
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.evaluate("center(138.723456,35.361234,'MarkerXY');$('width').value='2';choose();$('build').click()")
 assert p.evaluate('lock&&$("editor").disabled&&$("manager").disabled')
 assert q.evaluate('!library.length&&val("name")!=="MarkerXY"')
 wait(p,'active&&!lock')
 assert p.evaluate("""async()=>{try{await save(false);return false}catch{return active.receipt==null}}""")
 p.evaluate("pw=>{$('pw').value=pw;$('seal').click();$('wipe').click()}",secret);p.wait_for_url('**/locked.html')
 p.go_back();p.wait_for_timeout(200)
 assert p.evaluate("!document.body?.innerText.includes('MarkerXY')&&!Array.from(document.querySelectorAll('input')).some(i=>i.value==='MarkerXY')")
 q.evaluate("$('build').click();$('wipe').click()");q.wait_for_url('**/locked.html')
 print('2 tabs; 3 desktop sizes; no private plaintext; wipe during crypto/generation and history OK')
 s=start(b,app);s.evaluate("$('width').value='1';choose();$('build').click()");wait(s,'active&&!lock')
 load(s,samples/'test.kmenc')
 r=s.evaluate("""async pw=>{
  const id=active.hash,b=$('fixture').files[0],a=new Uint8Array(await b.arrayBuffer());
  const hints=[];
  for(const i of [0,7,8,23,24,35,36,a.length-1]){const v=a.slice();v[i]^=1;try{await openMap(new Blob([v]),pw);hints.push(i)}catch{}}
  must(active.hash===id);return hints
 }""",secret)
 assert not r
 print('8 boundary bytes refused; current preserved')
 assert not events,events;b.close()
