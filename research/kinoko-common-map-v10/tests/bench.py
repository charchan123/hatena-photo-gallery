"""File mode Chrome, public examples only; no telemetry."""
import json,os,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
out=Path(os.environ["OUT"]).resolve()
out.mkdir(exist_ok=True)
inputs=Path(os.environ["BASES"]).resolve()
cases={'chubu':[('fuji',138.7274,35.36),('motosu',138.584,35.46),('asagiri',138.588,35.38),('mount_s',138.115,35.185),('mount_y',138.238,35.674),('shizuoka',138.383,34.975),('coast',138.51,35.003)],'shikoku':[('takamatsu',134.06,34.32)],'kansai':[('kyoto',135.76,35.07)]}
for reg in sys.argv[1:]:
 with sync_playwright() as w:
  b=w.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
  p=b.new_page(offline=True);errors=[];net=[];cdp=p.context.new_cdp_session(p);cdp.send('Performance.enable')
  def metrics():return {v['name']:v['value'] for v in cdp.send('Performance.getMetrics')['metrics']}
  p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:net.append(r.url[:10]) if r.url.startswith('http') else None)
  p.goto((root/'testbench.html').as_uri());p.set_input_files('input',inputs/(reg+'.kbase'))
  print(p.evaluate('async()=>{window.M=await baseRead(document.querySelector("input").files[0]);return M.bounds}'),flush=True)
  for name,x,y in cases[reg]:
   for size in ([4,8,16,24,32] if name=='fuji' else [8]):
    for q in ([0,1,2] if name=='fuji' else [1]):
     key=f'{name}-{size}-{q}'
     if (out/(key+'.json')).exists():continue
     print(key,flush=True);t=metrics()
     data=p.evaluate('''async ([name,x,y,size,q])=>{
      const start=performance.now(),P=await generate(M,plan(M,square(x,y,size),q),name,"normal"),build=performance.now()-start;
      let a=performance.now(),pack=await checkPack(P.file),v=await mosaic(pack,pack.s.max),load=performance.now()-a;
      let c=canvas(960,720),ctx=c.getContext("2d");a=performance.now();
      for(let k=0;k<10;k++){ctx.drawImage(v.out,-k*10,-k*10,720+20*k,720+20*k);ctx.getImageData(3,3,1,1)}
      let zoom=(performance.now()-a)/10;window.saved=P.file;v.out.width=1;
      return {name,size,q,build,load,zoom,bytes:P.file.size,sha:P.hash,tiles:P.s.index.size,levels:P.h.common.levels,counts:P.h.common.counts};
     }''',[name,x,y,size,q])
     m=metrics();data.update(taskMs=(m['TaskDuration']-t['TaskDuration'])*1000,JSHeap=m['JSHeapUsedSize'])
     if size==8:
      with p.expect_download() as d:p.evaluate("()=>{let a=document.createElement('a');a.download='sample.kmap';a.href=URL.createObjectURL(saved);a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)}")
      d.value.save_as(out/(key+'.kmap'))
     assert not errors and not net
     (out/(key+'.json')).write_text(json.dumps(data))
     print('PASS',key,round(data['build']),data['bytes'],flush=True)
  b.close()
