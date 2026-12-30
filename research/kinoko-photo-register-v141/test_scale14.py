"""Small controlled browser benchmark. Real public thumbnails with fictional places only."""
exec((__import__('pathlib').Path(__file__).with_name('test_vault.py')).read_text().split('with tempfile.TemporaryDirectory() as temp')[0])
with tempfile.TemporaryDirectory() as temp,sync_playwright() as w:
 tmp=Path(temp);c=context(tmp/'main');p=setup(c);E=p.evaluate
 perf={'startupMs':E("Math.round(performance.getEntriesByType('navigation')[0].loadEventEnd)")}
 def act(a):p.locator('[data-field="'+a+'"]').first.click()
 login(p,pw,True);start=ticks();btn(p,'tab',6);p.wait_for_selector('canvas[data-ready]');perf['mapMs']=ticks()-start
 start=ticks();p.select_option('#map14','asagiri');p.wait_for_selector('canvas[data-ready=asagiri]');perf['switchMs']=ticks()-start
 start=ticks();act('practice');E("Promise.all([...document.querySelectorAll('.photo14 img')].map(i=>{i.loading='eager';return i.decode()}))");perf['first24Ms']=ticks()-start
 start=ticks();p.fill('#word14','べに');perf['searchMs']=ticks()-start;p.fill('#word14','')
 act('batch');p.wait_for_selector('#draft14 canvas[data-ready]');p.click('#draft14 canvas');p.fill('#name14','合成・一括登録');start=ticks();p.click('#apply14');perf['bulk938Ms']=ticks()-start;saved(p);perf['bulkWithSaveMs']=ticks()-start
 assert E("Object.keys(Private.data.geo.practice).length===938")
 perf['prepare450Ms']=E("""()=>{let t=performance.now(),g=Private.data.geo;for(let i=0;i<450;i++){
 let p=structuredClone(g.places[0]);p.name='試験'+i;p.origin=p.id='m'+(i+2);p.points=[[10+i%25*40,20+Math.floor(i/25)*55]];
 if(i%3===1){p.kind='circle';p.radius=80;p.accuracy=Geo.accuracy.circle}
 if(i%3===2){const [x,y]=p.points[0];p.points.push([x+20,y],[x+10,y+30]);p.kind='polygon';p.accuracy=Geo.accuracy.polygon}
 g.places.push(p)}Object.values(g.practice).forEach((a,i)=>a.place=g.places[1+i%450].id);saveSynth();render();return Math.round(performance.now()-t)}""")
 saved(p);p.wait_for_selector('#board14 canvas[data-ready]');assert E("Private.data.geo.places.length===451")
 start=ticks();p.click('[data-z=in]');p.click('[data-z=out]');perf['zoomPairMs']=ticks()-start
 v(p,'manage');start=ticks()
 with p.expect_download(timeout=50000) as d:v(p,'download')
 f=tmp/'s.kinoko';d.value.save_as(f);perf['backupMs']=ticks()-start;perf['backupBytes']=f.stat().st_size
 start=ticks();restore(p,f,pw);perf['restoreMs']=ticks()-start;assert E("Private.data.geo.places.length===451")
 perf['heapBytes']=c.new_cdp_session(p).send('Runtime.getHeapUsage')['usedSize']
 print('PERF14',json.dumps(perf));assert not requests and not errors,(errors,requests);ok('938 photos, 450 shapes, encrypted round trip, offline with no JS errors');c.close()
