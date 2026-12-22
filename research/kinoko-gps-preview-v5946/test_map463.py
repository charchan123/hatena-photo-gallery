"""No GPS device. Mock fixes relative to a public pack or artificial DEM."""
from test_recovery463 import *
def run_map(p,tmp,pack):
 dest=pack or local_package(tmp);start();c,t=new_context(p,tmp)
 tap(t,'mapManagerOpen');tap(t,'mPlanTab');t.select_option('#mSource','file');t.set_input_files('#mFile',dest)
 wait(t,"mSourceInfo.textContent.includes('｜')&&mSourceInfo.textContent.length>12");t.check('#mRights');wait(t,'!mSave.disabled')
 tap(t,'mSave');wait(t,"!kinokoMapBusy && !!document.querySelector('.m-region')")
 t.get_by_role('button',name='探索で使う',exact=True).click()
 wait(t,"live&&!!MapRender.selected()&&MapRender.stats().decoded>0&&!credit.hidden")
 check(t,"!fix&&!start&&!origin&&!segments.length&&center.disabled&&!watches.length&&!MapRender.matchesMode(false)")
 stop();c.set_offline(True);snap(t,'06-offline-map')
 before=t.evaluate('({...cam})');tap(t,'in');check(t,"view==='manual'");assert t.evaluate('cam.z')>before['z']
 x=t.evaluate('cam.x');t.mouse.move(140,320);t.mouse.down();t.mouse.move(195,350,steps=6);t.mouse.up();assert t.evaluate('cam.x')!=x
 tap(t,'out');tap(t,'fit');assert abs(t.evaluate('cam.z')-before['z'])<1e-7
 report(f'pre-fix zoom, pan, fit, no watch/marker, offline, {t.evaluate("MapRender.selected().active.items.length")} tiles')
 ms=maps_snapshot(t)
 t.evaluate("""()=>{
 window.sinks=[];
 for(const obj of [Storage.prototype,IDBObjectStore.prototype,Cache.prototype,History.prototype])for(const k of ['setItem','add','put','delete','clear','pushState','replaceState']){
 if(!obj[k])continue;const orig=obj[k];obj[k]=function(...a){sinks.push(k);return orig.apply(this,a)}}
 const [lat,lon]=MapStore.latlon(...MapRender.selected().active.center);
 window.emit=(accuracy,off=0)=>watches.at(-1)({timestamp:Date.now(),coords:{latitude:lat+off,longitude:lon,accuracy,altitude:100,heading:45,speed:1.2}});
 const old=ctx.arc;window.arcs=[];ctx.arc=function(...a){arcs.push(a[2]);return old.apply(this,a)}
 }""")
 tap(t,'toggle');check(t,'!watches.length');tap(t,'ok');t.evaluate('emit(4,.08)')
 wait(t,"mapStatus.textContent.includes('範囲外')&&!!fix");tap(t,'mapManagerOpen');tap(t,'mOverview')
 wait(t,"mapStatus.textContent.includes('範囲外')&&!credit.hidden");snap(t,'07-outside')
 tap(t,'center');check(t,"view==='follow'")
 t.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
 check(t,"phase==='paused'&&live&&fix&&watchId===null&&gap")
 t.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))")
 check(t,"phase==='paused'&&live&&fix&&watchId===null&&!sinks.length")
 assert not row(t) and not slot(t) and maps_snapshot(t)==ms
 report('out of bounds browse and recenter, BFCache events retain paused memory, zero writes')
 t.reload();ready(t);wait(t,"!live&&!watches.length&&!fix?.utc&&safety.textContent.includes('復元不可')&&!!MapRender.selected()")
 tap(t,'mapManagerOpen');t.get_by_role('button',name='実地形を表示',exact=True).click();wait(t,'live&&!fix')
 tap(t,'toggle');tap(t,'ok')
 t.evaluate("""()=>{
 const [lat,lon]=MapStore.latlon(...MapRender.selected().active.center);
 window.emit=(accuracy)=>watches.at(-1)({timestamp:Date.now(),coords:{latitude:lat,longitude:lon,accuracy,altitude:100,heading:45,speed:1.2}});
 const old=ctx.arc;window.arcs=[];ctx.arc=function(...a){arcs.push(a[2]);return old.apply(this,a)}
 }""")
 for a in (1,4,10,30,100,None):
  t.wait_for_timeout(35);t.evaluate('a=>emit(a)',a)
  for z,ang in [(.3,0),(1,45),(4,90)]:
   v=t.evaluate("""([z,ang])=>{angle=ang;cam.z=z;arcs.length=0;draw();return [arcs.slice(),problem,cam.z]}""",[z,ang])
   if a and a<=35:assert not v[1] and abs(v[0][-1]-a*z)<1e-6 and v[0].count(a*z)>=2,(v,a,z)
   else:assert v[1] and v[0]==[11],v
  if a==4:
   t.evaluate('angle=0;cam.z=1;draw()');snap(t,'08-accuracy-4m');t.evaluate('cam.z=4;draw()');snap(t,'09-accuracy-zoom')
  if a==100:snap(t,'10-rejected')
 assert not row(t) and not slot(t) and ms==maps_snapshot(t)
 verify(t);c.close()
 report('real-scale radius at 0.3/1/4 px per metre, 0/45/90 degrees, 1/4/10/30 m, 100 m and unavailable rejected. Reload message, no auto watch or archive.')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--pack',type=pathlib.Path)
 try:
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run_map(p,pathlib.Path(d),a.parse_args().pack)
 finally:stop()
