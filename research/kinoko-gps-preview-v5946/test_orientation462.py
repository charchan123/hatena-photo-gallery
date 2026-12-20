"""Phone standalone orientation policy using mocked Screen Orientation API only."""
from test_vault import *
def run(p,tmp):
 start()
 for name,stand,w,h,expected in [('phone',True,390,844,True),('phone-landscape',True,844,390,True),('tablet',True,1024,768,False),('browser',False,390,844,False)]:
  c=context(p,tmp/name)
  cfg=json.dumps([stand,w,h])
  c.add_init_script(f"""(()=>{{const [stand,w,h]={cfg};const original=window.matchMedia.bind(window);
   window.matchMedia=q=>q==='(display-mode: standalone)'?{{matches:stand}}:original(q);
   Object.defineProperty(screen,'width',{{value:w}});Object.defineProperty(screen,'height',{{value:h}});
   Object.defineProperty(navigator,'maxTouchPoints',{{value:5}});
   window.orientationCalls=[];Object.defineProperty(screen.orientation,'lock',{{value:async v=>{{orientationCalls.push(v);throw Error('mock denial')}}}})
  }})()""")
  t=c.pages[0];t.set_viewport_size({'width':w,'height':h});t.goto(URL);ready(t)
  calls=t.evaluate('orientationCalls')
  assert bool(calls)==expected and all(x=='portrait-primary' for x in calls),(name,calls)
  r=t.locator('#toggle').bounding_box();assert r['y']>=0 and r['y']+r['height']<=h+1
  tap(t,'toggle');check(t,"phase==='running'");tap(t,'toggle');check(t,"phase==='paused'")
  report(name+' conditional orientation, denial fallback operation: '+str(calls))
  c.close()
 assert not errors and not external,(errors,external)
if __name__=='__main__':
 try:
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run(p,pathlib.Path(d))
 finally:stop()
