"""Synthetic-only actual SW upgrade and authenticated catalog linkage regressions.
Never obtains device GPS, never uploads anything; all profiles disposable.
"""
from test_preview46 import *
from package46 import NAME,EXTRA
from test_field46 import pin,terrain,snap
import hashlib,zipfile

def pref(t):return t.evaluate("MapStore.pref('selected')")
def selected(t):return t.evaluate('MapRender.selected()?.id??null')
def maps(t):return t.evaluate('MapStore.list()')
def choose(t,id,review=False):
    if not t.evaluate('mapManager.open'):tap(t,'mapManagerOpen')
    t.wait_for_timeout(200)
    wait(t,f"!!mRegions.querySelector('[data-region=\"{id}\"]')")
    card=t.locator(f'[data-region="{id}"]')
    b=card.get_by_role('button',name='一時表示' if review else '探索で使う',exact=True)
    if b.count():b.click()
    else:assert card.get_by_role('button',name='選択中',exact=True).count()==1
    wait(t,f"MapRender.selected()?.id==='{id}'")
    if not review and t.evaluate('mapManager.open'):tap(t,'mClose')
    if not review:assert pref(t)==id
def open_named(t,name):
    unlock(t);t.fill('#historyQuery',name);assert t.locator('.history-open').count()==1
    select(t)
def leave(t):
    tap(t,'replayLock');check(t,'!restoredRecord&&!kinokoVaultUnlocked')
def binding(t,id,review_kind=None):
    assert selected(t)==id,(selected(t),id,t.locator('#mapStatus').inner_text())
    if review_kind:check(t,f"KinokoMaps.reviewNotice().includes({json.dumps(review_kind)})")
def graph_positions(t):
    # The marker's center must equal the plotting transforms derived independently
    # from the recorded time (including pauses for playback) and elevation range.
    vals=t.evaluate("""()=>{const q=replayChart.getBoundingClientRect(),hs=elevations.map(a=>a[1]).filter(Number.isFinite),lo=Math.min(...hs)-1,hi=Math.max(...hs)+1,
      pauses=restoredRecord?.pauses||[],duration=restoredRecord?restoredRecord.elapsed+pauses.reduce((n,p)=>n+(p.resumedAt-p.pausedAt)/1000,0):elapsed;
      return [...graphPins.children].map(b=>{const i=Number(b.dataset.indices.split(',')[0]),p=pins[i].p,
        tt=p.time+pauses.reduce((n,a)=>n+(a.elapsed<=p.time?(a.resumedAt-a.pausedAt)/1000:0),0),r=b.getBoundingClientRect(),
        x=q.x+q.width*(64+592*tt/Math.max(.001,duration))/720,y=q.y+q.height*(35+107*(hi-p.alt)/(hi-lo))/180,
        hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
        return {i,dx:r.x+r.width/2-x,dy:r.y+r.height/2-y,hit:hit===b,valid:Number.isFinite(p.alt),count:b.dataset.indices.split(',').length}
      })}""")
    assert vals and all(abs(v['dx'])<1 and abs(v['dy'])<1 and v['hit'] and v['valid'] for v in vals),vals
    return vals

def fresh_map(t,ref,name,region_id=None):
    return t.evaluate("""async ([ref,name,id])=>{const s=MapStore.sample(ref.sourceId.split('-').at(-1)),d={center:ref.center,radius:ref.radius,min:ref.min,max:ref.max},
    plan=MapStore.plan(s,d.center,d.radius,d.min,d.max),r=await MapStore.createOrStage({id:id||null,name,source:s,draft:d,plan});
    const v=await MapStore.run(r.id,s,MapRender.sourceBlob);if(v.active.status!=='complete')throw Error('map failed');return v.id}""",[ref,name,region_id])

def setup_upgrade(p,tmp,base,dest,maps_count):
    shell=json.loads((ROOT/'package-integrity.json').read_text())['files']
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        assert sorted(z.namelist())==sorted(NAME+'/'+n for n in [*shell,*EXTRA,'SHA256SUMS.txt'])
        z.extractall(tmp)
    dist=tmp/NAME
    for line in (dist/'SHA256SUMS.txt').read_text().splitlines():
        sha,n=line.split('  ');assert hashlib.sha256((dist/n).read_bytes()).hexdigest()==sha
        assert (dist/n).read_bytes()==(ROOT/n).read_bytes()
    assert (base/'manifest.webmanifest').read_bytes()==(dist/'manifest.webmanifest').read_bytes()
    ua=UA16 if maps_count==3 else UA11
    start(base);profile=tmp/'profile';c=context(p,profile,ua);t=c.pages[0];t.goto(URL);ready(t)
    assert t.locator('#pwaBadge').inner_text().startswith(('4.6.1' if maps_count==3 else '4.5.1')+' ·')
    for i in range(1,3):save_map(t,i)
    if maps_count==3:
        tap(t,'mapManagerOpen');tap(t,'mPlanTab');t.select_option('#mSource','file');t.set_input_files('#mFile',ROOT/'fuji-terrain-demo.kmap')
        wait(t,"mSourceInfo.textContent.includes('富士山')");t.check('#mRights');wait(t,'!mSave.disabled');tap(t,'mSave');wait(t,"!kinokoMapBusy&&mRegions.children.length===3");tap(t,'mClose')
    rows=maps(t)
    a=next(r['id'] for r in rows if r['active']['source']['id']=='sample-v1-topo')
    b=next(r['id'] for r in rows if r['active']['source']['id']=='sample-v1-pale')
    normal=next(r['id'] for r in rows if r['id'] not in [a,b]) if maps_count==3 else b
    # Set the real old application's selection/pref via its existing repository
    # and renderer, to avoid a race with its async map list refresh in fixtures.
    def old_choose(id):
        t.evaluate("async id=>{await MapStore.setPref('selected',id);MapRender.install(await MapStore.region(id))}",id)
        assert selected(t)==id
    # Old records use different maps but neither old source has binding metadata.
    for i in range(4):
        old_choose(a if i%2==0 else b)
        new_record(t,10+i,True,new=i==0,label='旧記録'+str(i))
    old_choose(normal);new_record(t,18000)
    before=vault_fingerprint(t);ms=maps_snapshot(t);assert len(before['records'])==5 and len(ms['rows'])==maps_count and pref(t)==normal
    expected=[]
    unlock(t)
    for i in range(5):
        select(t,i);expected.append(digest(t,'restoredRecord'));tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
    tap(t,'historyLock')
    stop();tap(t,'pwaOpen');tap(t,'pwaUpdate');wait(t,'!pwaUpdate.disabled',35);check(t,'pwaApply.hidden');tap(t,'pwaClose')
    assert vault_fingerprint(t)==before and maps_snapshot(t)==ms
    start(dist);update(t);assert t.locator('#pwaBadge').inner_text().startswith('4.6.2 ·')
    assert vault_fingerprint(t)==before and maps_snapshot(t)==ms
    wait(t,f"MapRender.selected()?.id==='{normal}'")
    unlock(t)
    for i in range(5):
        select(t,i);binding(t,None,'不明');tap(t,'replayLast');check(t,'elapsed===restoredRecord.elapsed')
        assert digest(t,'restoredRecord')==expected[i] and pref(t)==normal
        if i==0:
            tap(t,'heights');t.wait_for_timeout(100);graph_positions(t);snap(t,f'old-{maps_count}-unknown')
        tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden');binding(t,normal)
    tap(t,'historyLock')
    assert vault_fingerprint(t)==before and maps_snapshot(t)==ms
    report(f'actual {"4.6.1" if maps_count==3 else "4.5.1"} → extracted 4.6.2: {maps_count} maps + 5 old histories, 5h, all plaintext digests / all ciphertexts / map hashes / preferences / manifest unchanged; unknown grid, failed update safe')
    stop();c.close();c=context(p,profile,ua);c.set_offline(True);t=c.pages[0];t.goto(URL);ready(t);wait(t,f"MapRender.selected()?.id==='{normal}'")
    assert vault_fingerprint(t)==before and maps_snapshot(t)==ms
    # Explicit association of one legacy record; cancellation and temporary display don't write.
    unlock(t);select(t);choose(t,b,True);binding(t,b,'一時');assert pref(t)==normal and vault_fingerprint(t)==before
    t.evaluate("window.oldConfirm=window.confirm;window.confirm=()=>false");tap(t,'mBindCurrent')
    assert vault_fingerprint(t)==before
    t.evaluate("window.confirm=oldConfirm");tap(t,'mBindCurrent');wait(t,"!kinokoVaultBusy&&mNotice.textContent.includes('変更しました')")
    after=vault_fingerprint(t);assert before['records']==after['records'] and before['index']!=after['index']
    snap(t,f'old-{maps_count}-manual-link')
    tap(t,'mClose');tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden');binding(t,normal)
    select(t,1);binding(t,None,'不明');tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
    select(t);binding(t,b,'記録地図');assert digest(t,'restoredRecord')==expected[0]
    tap(t,'replayLock');binding(t,normal)
    report(f'{maps_count} maps: legacy one-record explicit link (index only), cancellation and temporary choice unchanged, normal preference restored, other legacy records unknown')
    # Create distinct new histories on the existing maps, with one midway display switch.
    choose(t,a);tap(t,'toggle');t.evaluate('clearInterval(timer);advance(120)');pin(t,'新記録A','合成')
    t.evaluate('advance(460)');pin(t,'シイタケ','2')
    t.evaluate("mode='noalt';advance(30)");pin(t,'標高なし','欠測')
    t.evaluate("mode='normal';advance(400)");pin(t,'タマゴタケ','3')
    t.evaluate('advance(300)');tap(t,'heights');t.wait_for_timeout(150)
    graph_positions(t);check(t,"!graphUnknown.hidden&&graphUnknown.textContent.includes('1件')")
    snap(t,f'graph-{maps_count}-active')
    choose(t,b);tap(t,'end');tap(t,'ok');graph_positions(t);snap(t,f'graph-{maps_count}-ended')
    direct_save(t);check(t,"phase==='ready'")
    choose(t,b);new_record(t,160,True,label='新記録B')
    if maps_count==3:
        choose(t,normal);new_record(t,180,True,label='新記録C')
    choose(t,normal)
    startfp=vault_fingerprint(t)
    open_named(t,'新記録A');binding(t,a,'記録地図')
    tap(t,'heights');t.wait_for_timeout(200);graph_positions(t);check(t,"!graphUnknown.hidden")
    snap(t,f'graph-{maps_count}-replay')
    t.locator('#graphPins button').first.click();check(t,"pinDetail.open&&pinTitle.textContent==='新記録A'&&elapsed===pins[0].p.time&&fix.alt===pins[0].p.alt")
    tap(t,'pinDetail [data-close]');tap(t,'graphUnknown');check(t,"$('book').open");t.locator('#entries button').nth(2).click();check(t,"pinDetail.open&&pinTitle.textContent==='標高なし'&&fix.alt===null");tap(t,'pinDetail [data-close]');tap(t,'book [data-close]')
    choose(t,b,True);assert pref(t)==normal and vault_fingerprint(t)==startfp
    tap(t,'mReturnRecorded');wait(t,f"MapRender.selected()?.id==='{a}'");tap(t,'mClose')
    leave(t);binding(t,normal)
    open_named(t,'新記録B');binding(t,b,'記録地図');leave(t)
    if maps_count==3:open_named(t,'新記録C');binding(t,normal,'記録地図');leave(t)
    report(f'{maps_count} maps: new A/B'+('/C' if maps_count==3 else '')+' distinct start-map link; mid-exploration view switch retained A; plot/time/elevation, missing altitude, detail/seek, temporary reset and preference pass')
    # Renames do not change matching, deleted map does not substitute another.
    ref=t.evaluate("async id=>MapStore.reference(await MapStore.region(id))",a)
    t.evaluate("(id)=>MapStore.rename(id,'名称変更の合成地図')",a)
    open_named(t,'新記録A');binding(t,a,'記録地図');leave(t)
    t.evaluate('id=>MapStore.remove(id)',a)
    open_named(t,'新記録A');binding(t,None,'なし');assert pref(t)==normal
    tap(t,'replayLast');check(t,'elapsed===restoredRecord.elapsed&&segments.length>0');snap(t,f'deleted-{maps_count}-grid');leave(t)
    a2=fresh_map(t,ref,'再取得の合成地図')
    open_named(t,'新記録A');binding(t,a2,'再連携');leave(t)
    a3=fresh_map(t,ref,'同一範囲の別地図')
    open_named(t,'新記録A');binding(t,None,'複数');choose(t,a2,True)
    tap(t,'mBindCurrent');wait(t,"!kinokoVaultBusy&&mNotice.textContent.includes('変更しました')");tap(t,'mClose');leave(t)
    open_named(t,'新記録A');binding(t,a2,'記録地図');leave(t)
    assert vault_fingerprint(t)['records']==startfp['records']
    # Updated source/area under the same region ID must not silently substitute.
    t.evaluate("id=>MapStore.remove(id)",a3)
    changed={**ref,'radius':ref['radius']+100}
    fresh_map(t,changed,'範囲を変更',a2)
    open_named(t,'新記録A');binding(t,None,'なし');leave(t)
    open_named(t,'新記録B');binding(t,b,'記録地図');leave(t)
    # Offline browser restart carries the explicit choice and selection; it is not placed in prefs.
    endfp=vault_fingerprint(t);endmaps=maps_snapshot(t)
    c.close();c=context(p,profile,ua);c.set_offline(True);t=c.pages[0];t.goto(URL);ready(t)
    assert vault_fingerprint(t)==endfp and maps_snapshot(t)==endmaps
    open_named(t,'新記録A');binding(t,None,'なし');leave(t)
    open_named(t,'新記録B');binding(t,b,'記録地図');leave(t)
    assert not errors and not external,(errors,external)
    c.close()
    report(f'{maps_count} maps: rename, delete, route-only, exact reacquisition, ambiguity, explicit override, changed scope same ID, offline restart; old/new record boxes unchanged, no external requests/JS errors')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--baseline',type=pathlib.Path,required=True);a.add_argument('zip',type=pathlib.Path);a.add_argument('--maps',type=int,choices=[2,3],required=True);args=a.parse_args()
    try:
        with tempfile.TemporaryDirectory() as d,sync_playwright() as p:setup_upgrade(p,pathlib.Path(d),args.baseline.resolve(),args.zip,args.maps)
    finally:stop()
