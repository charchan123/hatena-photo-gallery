"""Direct storage boundary probes in a disposable copy. No test hooks in distribution."""
from test_preview46 import *
from PIL import Image, TiffImagePlugin
import numpy as np

def local_package(tmp):
    tags=TiffImagePlugin.ImageFileDirectory_v2()
    for tag,kind,value in [(33550,12,(.0001,.0001,0.)),(33922,12,(0.,0.,0.,-.05,.05,0.)),
                            (34735,3,(1,1,0,2,1025,0,1,1,2048,0,1,4326))]:
        tags.tagtype[tag]=kind
        tags[tag]=value
    src=tmp/'dummy.tif'
    dest=tmp/'dummy.kmap'
    Image.fromarray(np.indices((1000,1000),dtype='float32')[0]).save(src,tiffinfo=tags)
    subprocess.run(['python',str(ROOT/'build-terrain.py'),str(src),str(dest),'--lat','0.002','--lon','0.003',
                    '--radius','300','--min','15','--max','16','--title','Fixture','--attribution','Synthetic',
                    '--revision','1','--rights-confirmed'],check=True)
    return dest

def run(p,tmp):
    dest=local_package(tmp)
    root=tmp/'probe'
    shutil.copytree(ROOT,root,ignore=shutil.ignore_patterns('screens','__pycache__','*.zip'))
    vault=root/'vault.js'
    marker='window.KinokoVault=Object.freeze'
    js=vault.read_text(encoding='utf-8')
    assert js.count(marker)==1
    vault.write_text(js.replace(marker,'window.testGuards={add,commit,validate};'+marker),encoding='utf-8')
    subprocess.run(['node','build-release.mjs'],cwd=root,check=True)
    start(root)
    c=context(p,tmp/'profile',UA11)
    t=c.pages[0];t.goto(URL);ready(t)
    tap(t,'mapManagerOpen');tap(t,'mPlanTab');t.select_option('#mSource','file')
    t.set_input_files('#mFile',dest)
    wait(t,"mSourceInfo.textContent.includes('Fixture')");t.check('#mRights')
    wait(t,'!mSave.disabled');check(t,"mRadius.value==='300'")
    tap(t,'mSave');wait(t,"!kinokoMapBusy && document.querySelector('.m-region')!==null")
    t.get_by_role('button',name='探索で使う',exact=True).click()
    wait(t,'!!MapRender.selected()')
    check(t,"MapStore.latlon(...MapRender.selected().active.center).every((v,i)=>Math.abs(v-[0.002,0.003][i])<1e-10)&&!MapRender.matchesMode(false)&&MapRender.matchesMode(true)")
    report('synthetic GeoTIFF -> local KMAP -> UI: exact center, extent, no synthetic overlay permission')
    t.evaluate('KinokoVault.storageUsage()')
    assert row(t) is None
    t.evaluate('clearInterval(timer);live=false;reset();begin();advance(60);finishDemo();window.validDemo=demoEvidence.capture();render()')
    results=t.evaluate("""async()=>{
      const g=testGuards,d=validDemo,attempt=async(fn)=>{try{await fn();return 'accepted'}catch(e){return e.message}};
      g.validate(d);
      const results=[await attempt(()=>g.add(null,{...d,source:'gps'},()=>true)),
        await attempt(()=>g.validate({...d,start:{...d.start,utc:123}}))];
      live=true;
      results.push(await attempt(()=>g.add(null,d,()=>true)),await attempt(()=>g.commit(null,{},()=>true)));
      live=false;
      const pending=g.commit(null,{},()=>true);live=true;
      results.push(await attempt(()=>pending));
      return results;
    }""")
    assert results==['source','format','source','source','source'],results
    assert row(t) is None and not errors and not external,(errors,external)
    report('source, extra position field, live add/commit, live transition before put rejected; vault remains empty')
    c.close()

if __name__=='__main__':
    try:
        with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run(p,pathlib.Path(d))
    finally:stop()
