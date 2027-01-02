import os,json,time
from pathlib import Path as P
from playwright.sync_api import sync_playwright
out=P('results');out.mkdir(exist_ok=True)
bases=P(os.environ.get('BASES','../kmwork/fixed'))
maps=P('bench');maps.mkdir(exist_ok=True)
cases={'chubu':[(.5,0),(1,1),(2,2),(4,0),(8,1),(16,1),(32,2)],'kansai':[(8,1)],'shikoku':[(8,1)],'fuji':[(4,2)]}
pts={'chubu':[138.7274,35.36],'kansai':[135.76,35.07],'shikoku':[134.06,34.32],'fuji':[138.7274,35.36]}
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['CHROMIUM'])
 p=b.new_page(offline=True);events=[];p.on('request',lambda r:events.append(r.url[:6]) if not r.url.startswith(('file:','blob:','data:')) else None);p.on('pageerror',lambda e:events.append(str(e)[:35]))
 cd=p.context.new_cdp_session(p);cd.send('Performance.enable')
 p.goto(P(os.getenv('APP','src')+'/index.html').resolve().as_uri())
 p.evaluate('start(false)')
 for reg,tests in cases.items():
  p.evaluate('''()=>{const f=document.createElement("input");f.type="file";f.id="bench";document.body.append(f)}''')
  p.set_input_files('#bench',bases/(reg+'.kbase'))
  load=p.evaluate('''async()=>{let f=$("bench"),t=performance.now();await setBase(f.files[0]);f.remove();return performance.now()-t}''')
  for size,q in tests:
   key=f'{reg}-{size}-{q}'
   a=p.evaluate('''async([x,y,km,q])=>{
    let t=performance.now(),tick=t,maxPause=0;
    let timer=setInterval(()=>{const now=performance.now();maxPause=Math.max(maxPause,now-tick);tick=now},25);
    const g=await generate(M,plan(M,square(x,y,km),q),"公開試験","normal");
    let tm=performance.now(),encFile=await crypt(g.file,"qa-common-11-sample",true),te=performance.now();
    let plain=await crypt(encFile,"qa-common-11-sample",false),td=performance.now();
    let loaded=await checkPack(plain),bitmap=await mosaic(loaded,loaded.s.max);
    must(g.hash===loaded.hash);bitmap.out.width=0;
    const res={gen:tm-t,encrypt:te-tm,decrypt:td-te,read:performance.now()-td,...loaded.timing,maxPause,bytes:g.file.size,tiles:g.s.index.size,sha:g.hash};
    clearInterval(timer);window.outpack=g.file;return res
   }''',[*pts[reg],size,q])
   a.update(region=reg,km=size,q=q,base=load,heap=next(m['value'] for m in cd.send('Performance.getMetrics')['metrics'] if m['name']=='JSHeapUsedSize')/1e6)
   print(key,round(a['gen']),a['bytes'],flush=True)
   with p.expect_download() as d:p.evaluate('''()=>{const a=document.createElement("a");a.href=URL.createObjectURL(outpack);a.download="test.kmap";a.click()}''')
   d.value.save_as(maps/(key+'.kmap'));(maps/(key+'.json')).write_text(json.dumps(a))
 assert not events,events
 b.close()
