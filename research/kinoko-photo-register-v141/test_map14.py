"""End-to-end, offline file mode. No real location or private photos."""
exec((__import__('pathlib').Path(__file__).with_name('test_vault.py')).read_text().split('with tempfile.TemporaryDirectory() as temp')[0])
packs=Path(os.environ['PACKS'])
with tempfile.TemporaryDirectory() as temp,sync_playwright() as w:
 tmp=Path(temp);c=context(tmp/'p');start=ticks();p=setup(c);E=p.evaluate
 def click(s):p.locator(s).first.click()
 def act(a):click('[data-field="'+a+'"]')
 def ready(k='motosu',where='#board14'):p.wait_for_selector(where+' canvas[data-ready="'+k+'"]')
 def mark(x=.5,y=.5,where='#draft14'):
  b=p.locator(where+' canvas').bounding_box();p.mouse.click(b['x']+x*b['width'],b['y']+y*b['height'])
 def tab(n):btn(p,'tab',n)
 def register(kind,name,shotname=None,x=.5,y=.5,star=False):
  ready('motosu','#draft14');p.select_option('#kind14',kind)
  if kind not in ('region','unknown'):
   mark(x,y)
   if kind=='polygon':mark(x+.08,y+.12);mark(x+.06,y+.24);mark(x-.06,y+.1)
  if name:p.fill('#name14',name);p.fill('#memo14','架空の林道・練習用')
  if star:p.check('#star14')
  if kind=="polygon":assert "4点" in p.inner_text("#tip14"),p.inner_text("#tip14")
  if shotname:shot(p,shotname)
  click('#apply14');p.wait_for_selector('#dialog',state='hidden');saved(p)
 p.wait_for_selector('.card');perf={'startMs':ticks()-start}
 assert E("rows().length===938")
 start=ticks();tab(6);ready();perf['mapMs']=ticks()-start
 assert E("!isSynthetic&&document.querySelector('.numbers14').textContent.includes('938枚')")
 shot(p,'01-japan');ok('public 938 offline, domestic terrain')
 for width in [1100,1280,1440,1920]:
  p.set_viewport_size({'width':width,'height':930})
  assert E("[...document.querySelectorAll('header,aside,main,body')].every(x=>x.scrollWidth<=x.clientWidth+2)"),width
 p.set_viewport_size({'width':1440,'height':950})
 for k in ['asagiri','summit','fuji','valley','lake','motosu']:
  start=ticks();p.select_option('#map14',k);ready(k);perf[k+'Ms']=ticks()-start
  assert '推定' in p.inner_text('.readout')
  if k!='motosu':shot(p,'terrain-'+k)
 click('[data-z=in]');assert '×1.4' in p.inner_text('.readout');click('[data-z=out]');click('[data-z=home]')
 before=p.inner_text('.readout');p.mouse.move(450,400);p.mouse.down();p.mouse.move(570,465,steps=4);p.mouse.up();assert p.inner_text('.readout')!=before
 p.select_option('.boardTools select','relief');shot(p,'02-relief');click('[data-z=home]');mark(.01,.01,'#board14');assert '収録範囲外' in p.inner_text('.readout')
 ok('6 maps switch, estimated elevation, relief, zoom, drag, bounds, 4 widths')
 tab(0);login(p,pw,True);btn(p,'day','2030-06-01');btn(p,'unplaced');assert E('selectedRows().length===23')
 shot(p,'03-batch');btn(p,'clearFilters');btn(p,'place','single');register('point','練習の森','04-point',star=True)
 btn(p,'photo','syn-photo-1');btn(p,'place','single');register('circle','練習の沢','05-circle',.4,.65)
 btn(p,'photo','syn-photo-2');btn(p,'place','single');register('polygon','架空の散策路','06-polygon',.56,.32)
 btn(p,'photo','syn-photo-3');btn(p,'place','single');register('region','山域だけの例','07-region')
 btn(p,'photo','syn-photo-4');btn(p,'place','single');register('unknown','')
 assert E('Private.data.geo.places.map(p=>p.kind).join()==="point,circle,polygon,region"&&Private.data.geo.places[3].points.length===0')
 btn(p,'place','day');assert p.is_checked('#skip14');p.select_option('#reuse14','m1');ready('motosu','#draft14');click('#apply14');saved(p)
 assert E('Object.keys(edit().locations).length===23&&edit().locations["syn-photo-4"].place===-1&&edit().locations["syn-photo-2"].place==="m3"')
 ok('point/circle/polygon/region/unknown, across-page selection, day bulk preserves previous records')
 btn(p,'day','2030-06-02');btn(p,'place','day');p.select_option('#reuse14','m1');ready('motosu','#draft14');click('#apply14');saved(p)
 tab(2);shot(p,'08-favorite');act('edit');p.fill('#name14','森の別名');click('#apply14');saved(p)
 assert E("Private.data.geo.places[0].name==='練習の森'&&Private.data.geo.stars[0]==='m5'")
 act('view');ready();shot(p,'09-history');assert '撮影 2日' in p.inner_text('#matches14')
 act('all');mark(.5,.5,'#board14');assert '観察履歴' in p.inner_text('#matches14');act('all')
 p.fill('#word14','べに');assert E("[...document.querySelectorAll('.photo14 b')].every(x=>x.textContent.includes('ベニ'))")
 shot(p,'10-search');p.fill('#word14','');p.select_option('#fdate','2030-06-02');assert '10枚' in p.inner_text('.numbers14')
 p.locator('#filters14 summary').click();p.select_option('#fregion','lake');assert '0枚' in p.inner_text('.numbers14');act('reset');p.select_option('#fstate','unknown');assert '1枚' in p.inner_text('.numbers14');act('reset');ready()
 ok('favorite reuse, independent rename, linked marker and history, kana, regional/date filtering')
 act('practice');ready();assert '938枚' in p.inner_text('.numbers14')
 start=ticks();p.fill('#word14','べに');perf['searchMs']=ticks()-start;assert E('document.querySelectorAll(".photo14 b").length>0')
 p.fill('#word14','');act('batch');p.select_option('#reuse14','m1');ready('motosu','#draft14')
 start=ticks();click('#apply14');perf['bulkMs']=ticks()-start;saved(p);perf['bulkSavedMs']=ticks()-start
 assert E('Object.keys(Private.data.geo.practice).length===938')
 ready();mark(.5,.5,'#board14');assert '938枚' in p.inner_text('.numbers14')
 shot(p,'11-photo-map');p.fill('#word14','べにてんぐ');shot(p,'12-kana');assert '0枚'!=p.inner_text('.numbers14').split()[0]
 act('detail');shot(p,'13-detail');E('()=>{window.out=null;window.open=(...a)=>window.out=a}');act('article');assert E('!window.out&&articleSafe(document.querySelector("[data-field=article]").textContent)')
 if p.locator('[data-field=guide]').count():act('guide');assert E('!window.out&&document.querySelector("[data-field=guide]").textContent==="https://charchan123.github.io/hatena-photo-gallery/"')
 btn(p,'close');ok('938 simulated associations, aggregation, search, detail and offline URL display')

 assert not errors and not requests,(errors,requests)
 print('MAP timing ms',json.dumps(perf))
 c.close()
