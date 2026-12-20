"""End-to-end field and replay flows with a public terrain fixture. No device GPS or audio."""
from test_preview46 import *
import math,struct
SIZES=[(320,568),(360,640),(390,844),(768,1024),(1280,800),(844,390),(568,320)]
def snap(t,n):
 t.wait_for_timeout(260)
 if t.evaluate('!!MapRender.selected()'):wait(t,'MapRender.stats().pending===0')
 t.screenshot(path=SHOTS/(n+'.png'))
def terrain(t):
 tap(t,'mapManagerOpen');tap(t,'mPlanTab');t.select_option('#mSource','file')
 t.set_input_files('#mFile',ROOT/'fuji-terrain-demo.kmap')
 wait(t,"mSourceInfo.textContent.includes('富士山')");t.check('#mRights');wait(t,'!mSave.disabled');tap(t,'mSave')
 wait(t,"!kinokoMapBusy && document.querySelector('.m-region')!==null")
 t.get_by_role('button',name='探索で使う',exact=True).click();wait(t,'MapRender.stats().decoded>0')
def area(t,tag):
 results=[]
 for w,h in SIZES:
  t.set_viewport_size(dict(width=w,height=h));t.wait_for_timeout(200)
  r=t.evaluate("""()=>{const r=route.getBoundingClientRect(),xs=[],ys=[],ob=[];
  for(const e of document.querySelectorAll('.card,#north,#mapManagerOpen,#tools,#scale,#mapStatus,#credit,#warning,footer')){
    if(!e.getClientRects().length)continue;const b=e.getBoundingClientRect();
    ob.push([b.left,b.top,b.right,b.bottom])}
  let n=0;for(let y=r.top+.5;y<r.bottom&&y<innerHeight;y++)for(let x=r.left+.5;x<r.right&&x<innerWidth;x++)
   if(!ob.some(([l,t,p,b])=>x>=l&&x<p&&y>=t&&y<b))n++;
  return [Math.round(r.width),Math.round(r.height),n,Math.round(n/innerWidth/innerHeight*1000)/10]}""")
  results.append([w,h,*r])
  if w==390:snap(t,tag)
 t.set_viewport_size(dict(width=390,height=844));t.wait_for_timeout(150)
 return results
def pin(t,name,memo):
 tap(t,'pinAdd');t.fill('#mushroom',name);t.fill('#memo',memo);tap(t,'writePin');tap(t,'pinDetail [data-close]')
def route_demo(t):
 t.evaluate('clearInterval(timer);begin();advance(120)');pin(t,'ベニテングタケ','倒木の近くに3本発生')
 t.evaluate('advance(197)');pin(t,'ヤマドリタケモドキ','傘の直径は約8cm')
 t.evaluate('advance(276)');tap(t,'fit')
def drag(t,dy):
 b=t.locator('#handle').bounding_box();x=b['x']+b['width']/2;y=b['y']+16
 t.mouse.move(x,y);t.mouse.down();t.mouse.move(x,y+dy,steps=6);t.mouse.up();t.wait_for_timeout(130)
def field(t):
 tap(t,'center');t.wait_for_timeout(160);z=t.evaluate('cam.z')
 drag(t,-70);check(t,"sheet.dataset.level==='1'&&view==='follow'");snap(t,'03-detail')
 tap(t,'showProfile');check(t,"sheet.dataset.level==='2'&&graphPins.children.length===2");assert z==t.evaluate('cam.z')
 check(t,"Math.abs(projection(fix.x,fix.y)[1]-(mapWindow().upper+mapWindow().lower)/2)<2")
 tap(t,'fit');snap(t,'04-altitude')
 for w,h in SIZES:
  t.set_viewport_size(dict(width=w,height=h));t.wait_for_timeout(220)
  check(t,"document.documentElement.scrollWidth<=innerWidth && sheet.getBoundingClientRect().bottom<=innerHeight+1")
  check(t,"[graphClose,toggle,pinAdd,center,fit,$('in'),$('out'),north,mapManagerOpen,$('end')].every(b=>{const r=b.getBoundingClientRect();const e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return e===b||b.contains(e)})")
  check(t,"[...segments.flat(),...pins.map(p=>p.p)].every(p=>{const [x,y]=projection(p.x,p.y);return x>=0&&x<=W&&y>=topPad&&y<H})")
  if w in [320,360,844,1280,768]:snap(t,'14-layout-'+str(w))
 t.set_viewport_size(dict(width=390,height=844));tap(t,'graphClose');check(t,"sheet.dataset.level==='1'")
 tap(t,'heights');drag(t,85);check(t,"sheet.dataset.level==='0'")
 # Distinguish pan, follow, zoom and fit on a real pointer path.
 t.mouse.move(170,390);t.mouse.down();t.mouse.move(230,410,steps=6);t.mouse.up()
 check(t,"view==='manual'");a=t.evaluate('[cam.x,cam.y,cam.z]');tap(t,'handle');t.wait_for_timeout(150);assert a==t.evaluate('[cam.x,cam.y,cam.z]');tap(t,'handle')
 tap(t,'center');tap(t,'in');check(t,"view==='follow'");tap(t,'out');tap(t,'fit')
 t.click('#sim');snap(t,'07-menu');tap(t,'settingsOpen');snap(t,'12-settings')
 t.select_option('#voicePriority','voice');tap(t,'close');tap(t,'sim');check(t,"voicePriority.value==='keyboard'");tap(t,'close')
 tap(t,'pinAdd');snap(t,'05-register');mock(t)
 for spoken,expected in [('ペニ天狗岳','ベニテングタケ'),('山取りたけもどき','ヤマドリタケモドキ')]:
  t.fill('#mushroom','');t.fill('#memo','記述は保持');t.evaluate('s=>transcript=s',spoken);tap(t,'voiceName')
  assert t.input_value('#mushroom')==spoken
  t.locator('#suggestions button').first.click();assert t.input_value('#mushroom')==expected and t.input_value('#memo')=='記述は保持' and spoken in t.inner_text('#heard')
 check(t,"KinokoVoice.split('ペニ天狗岳登北の近くに3本発生').memo==='登北の近くに3本発生'&&KinokoVoice.split('山取りたけもどき 傘の直径は約8cm').name==='ヤマドリタケモドキ'&&KinokoVoice.split('名前 不明 白い小さなキノコが群生').unknown")
 check(t,"KinokoVoice.split('ペニ天狗岳切り株の脇に2本').memo==='切り株の脇に2本'&&!KinokoVoice.split('ペニ天狗岳モドキ')")
 t.fill('#mushroom','タマゴタケ');t.fill('#memo','林道の脇に1本');tap(t,'writePin');snap(t,'06-observation');tap(t,'editPin');t.fill('#memo','林道の脇に2本');tap(t,'writePin');check(t,"pins.length===3&&pins[2].memo.endsWith('2本')");tap(t,'pinDetail [data-close]')
 tap(t,'heights')
 for w,h in [(320,568),(390,844)]:
  t.set_viewport_size(dict(width=w,height=h));t.wait_for_timeout(180)
  check(t,"[...graphPins.children].every(b=>{const a=b.getBoundingClientRect(),c=graphClose.getBoundingClientRect();return a.top>=c.bottom-1||a.right<=c.left+1||a.left>=c.right-1})")
 drag(t,80)
 t.evaluate("mode='bad';advance(4)");snap(t,'13-accuracy');check(t,"!!warning.offsetHeight&&problem==='精度低下'")
 t.evaluate("mode='normal';advance(210)");check(t,"segments.length===2")
 tap(t,'toggle');tap(t,'toggle');t.evaluate('advance(250)');tap(t,'end');tap(t,'cancel');check(t,"phase==='running'");tap(t,'end');tap(t,'ok')
 direct_save(t,new=True);open_restore(t);password(t,WRONG);check(t,'!vaultError.hidden&&vaultUnlocked.hidden');password(t);wait(t,'!vaultUnlocked.hidden')
 snap(t,'08-history');t.fill('#historyQuery','倒木');check(t,"!!historyRows.querySelector('mark')&&historyRows.textContent.includes('倒木')")
 snap(t,'08-search');select(t);tap(t,'fit');snap(t,'09-replay-fit');seek(t,360);t.select_option('#replaySpeed','5');tap(t,'replayPlay');snap(t,'10-playing');check(t,'elapsed>360')
 tap(t,'heights');t.wait_for_timeout(150);snap(t,'11-replay-graph');t.locator('#graphPins button').nth(1).click()
 check(t,"pinDetail.open&&pinTitle.textContent==='ヤマドリタケモドキ'&&elapsed===pins[1].p.time&&fix.alt===pins[1].p.alt")
 tap(t,'pinDetail [data-close]');seek(t,t.evaluate('restoredRecord.altitudes.find(a=>a[1]===null)[0]+0.1'));check(t,"!fix&&alt.textContent==='未取得'")
 seek(t,700)
 for w,h in SIZES:
  t.set_viewport_size(dict(width=w,height=h));t.wait_for_timeout(130)
  check(t,"[graphClose,replayPlay,replaySeek,replayHistory,replayLock].every(b=>{const r=b.getBoundingClientRect();const e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return e===b||b.contains(e)})")
  check(t,"north.getBoundingClientRect().bottom<=mapManagerOpen.getBoundingClientRect().top && $('in').getBoundingClientRect().top>=0")
  if w in [320,844]:snap(t,'15-replay-'+str(w))
 t.set_viewport_size(dict(width=390,height=844));tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
 # Exercise the actual inactivity handler, only shortening its clock in the test.
 t.evaluate("()=>{const f=window.setTimeout;window.setTimeout=(fn,d,...a)=>f(fn,d===300000?800:d,...a)}")
 select(t);wait(t,'!restoredRecord&&!kinokoVaultUnlocked',5);check(t,"!historyRows.children.length&&!graphPins.children.length&&!pinMemo.textContent")
 report('sheet drag/tap/fit/manual/follow, 7 viewports, edit, A/B/C voice, wrong password, history highlights, replay markers/gap/lock')
def storage_snapshot(t):
 cache=t.evaluate("""async()=>{
  const files=[];
  for(const id of await caches.keys()){
   const c=await caches.open(id);
   for(const r of await c.keys()){
    const sha=await crypto.subtle.digest('SHA-256',await (await c.match(r)).arrayBuffer());
    files.push([id,r.url,Array.from(new Uint8Array(sha))]);
   }
  }
  return [files.sort(),JSON.stringify(localStorage),JSON.stringify(sessionStorage)]
 }""")
 assert cache[0] and all(url.startswith(URL) and '?' not in url for _,url,_ in cache[0])
 return cache,maps_snapshot(t),vault_fingerprint(t)

def live_test(t):
 before=storage_snapshot(t)
 t.evaluate("""()=>{window.logCalls=0;for(const k of ['log','debug','info','warn','error','trace','table'])console[k]=()=>logCalls++}""")
 raw=(ROOT/'fuji-terrain-demo.kmap').read_bytes();lat,lon=json.loads(raw[12:12+struct.unpack_from('<I',raw,8)[0]])['demoAnchor']
 # Independent coordinate reference, not a call to MapStore.merc.
 u=lon/360+.5;v=.5-math.log(math.tan(math.pi/4+math.radians(lat)/2))/(2*math.pi)
 t.evaluate("""([lat,lon])=>{
  const base=Date.now();let time=base;Date.now=()=>time;
  window.sinks=[];window.requests=[];window.cleared=0;
  for(const [obj,methods] of [[Storage.prototype,['setItem']],[IDBObjectStore.prototype,['put','add','delete','clear']],[Cache.prototype,['put','add','addAll']],[History.prototype,['pushState','replaceState']]]){
   for(const k of methods){const f=obj[k];obj[k]=function(...a){sinks.push(k);return f.apply(this,a)}}
  }
  navigator.geolocation.watchPosition=(a,b)=>{requests.push({a,b});return requests.length};
  navigator.geolocation.clearWatch=()=>cleared++;
  window.emit=(m=0,acc=5,alt=123,dt=1000,skew=0)=>{time+=dt;requests.at(-1).a({timestamp:time+skew,coords:{latitude:lat,longitude:lon+m/6371008.8/Math.cos(lat*Math.PI/180)*180/Math.PI,accuracy:acc,altitude:alt,heading:null,speed:null}})}
 }""",[lat,lon])
 tap(t,'sim');t.select_option('#choice','live');tap(t,'apply');check(t,"live&&!fix&&requests.length===0")
 tap(t,'toggle');check(t,'!requests.length');tap(t,'ok');t.evaluate('requests[0].b({code:1})')
 check(t,"phase==='paused'&&problem==='許可拒否'&&!fix");tap(t,'toggle');tap(t,'ok');t.evaluate('emit()')
 wait(t,"MapRender.stats().decoded>0&&mapStatus.textContent.includes('オフライン地図')")
 assert t.evaluate("([u,v])=>Math.abs(origin.u-u)<1e-12&&Math.abs(origin.v-v)<1e-12",[u,v])
 t.evaluate('for(let i=0;i<45;i++)emit(Math.sin(i)*1.1)');check(t,'metres===0&&heading===null')
 t.evaluate("emit(1,85)");check(t,"problem==='精度低下'&&gap");t.evaluate('emit(2);emit(1000)');check(t,"problem==='位置飛び'&&fix.alt===123")
 t.evaluate('emit(3,5,98,1000,-24000);emit(3,5,98,1000,-3500)');check(t,"problem==='測位時刻異常'&&fix.alt===123")
 t.evaluate('emit(3,5,null);requests.at(-1).b({code:2})');check(t,"fix.alt===null&&problem==='測位不能'")
 t.evaluate('emit(4);emit(14,5,130,5000)');check(t,"!problem&&metres>9.9&&metres<10.1&&segments.length===4&&Math.abs(fix.x-14)<.001")
 tap(t,'north');t.wait_for_timeout(700);check(t,"Math.abs(angle-90)<1")
 pin(t,'模擬観察','一時記録');tap(t,'in');tap(t,'out');tap(t,'center')
 t.evaluate('emit(1100,5,132,400000)');wait(t,"mapStatus.textContent.includes('保存範囲外')");check(t,'metres<11')
 t.evaluate('emit(16,5,135,400000)');wait(t,"mapStatus.textContent.includes('オフライン地図')&&MapRender.stats().decoded>0")
 t.evaluate("document.dispatchEvent(new Event('freeze'))");check(t,"phase==='paused'&&cleared>=2")
 tap(t,'toggle');tap(t,'ok');t.evaluate("emit(17);Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden")
 check(t,"phase==='paused'");tap(t,'end');tap(t,'ok');t.evaluate("KinokoVault.openSave()")
 check(t,"!vaultDialog.open&&saveMain.hidden&&!demoEvidence.eligible()&&!sinks.length")
 t.evaluate("window.dispatchEvent(new Event('pagehide'));emit(18)");check(t,"!live&&phase==='ready'&&!origin&&!start&&!pins.length&&!elevations.length&&!segments.length&&fix.utc===undefined&&!sinks.length&&!deviceInfo.textContent&&!graphPins.children.length")
 tap(t,'sim');t.select_option('#choice','live');tap(t,'apply');tap(t,'toggle');tap(t,'ok');t.evaluate('emit(19)')
 check(t,"live&&!!origin&&!!start");tap(t,'sim');tap(t,'reset');tap(t,'ok');t.evaluate('emit(20)')
 check(t,"!live&&!origin&&!start&&!pins.length&&!segments.length&&!elevations.length&&!sinks.length&&!logCalls&&fix.utc===undefined")
 assert t.url==URL and storage_snapshot(t)==before
 report('explicit reset + stale callback; cache contents, map hashes, encrypted vault and web storage unchanged; no console output')
 report('mock-only WGS84/terrain: consent/denial, jitter, low accuracy, jump, stale/reversed time, signal break/recovery, null altitude/heading, rotation, bounds return, freeze/hidden/pagehide; zero storage writes')
def run(p,tmp,base):
 start(base);c=context(p,tmp/'old');t=c.pages[0];t.goto(URL);ready(t);terrain(t);route_demo(t);before=area(t,'00-before');c.close();stop()
 start();c=context(p,tmp/'new');t=c.pages[0];t.goto(URL);ready(t);terrain(t);stop();c.set_offline(True)
 snap(t,'01-ready')
 t.click('#toggle');t.click('#sim');a=t.evaluate('elapsed');t.wait_for_timeout(300);check(t,"phase==='running'&&elapsed>"+str(a));tap(t,'drawer [data-close]');reset(t)
 route_demo(t);after=area(t,'02-active')
 print('AREA',json.dumps([before,after]),flush=True)
 assert after[2][4]>before[2][4]
 field(t);live_test(t)
 assert not errors,errors
 assert not external,external
 c.close()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--baseline',required=True,type=pathlib.Path);args=a.parse_args()
 try:
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run(p,pathlib.Path(d),args.baseline.resolve())
 finally:stop()
