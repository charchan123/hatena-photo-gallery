"""Run separately for the two real source distributions and the unpacked 463 release."""
from test_recovery463 import *
def run_upgrade(p,tmp,base,dist,oppo):
 n,m,ua,version=(8,4,UA16,'4.6.2') if oppo else (5,2,UA11,'4.5.1')
 for path in [base,dist]:
  for f,v in json.loads((path/'package-integrity.json').read_text())['files'].items():
   assert hashlib.sha256((path/f).read_bytes()).hexdigest()==v['sha256'],f
 assert (base/'manifest.webmanifest').read_bytes()==(dist/'manifest.webmanifest').read_bytes()
 start(base);profile=tmp/'profile';c=context(p,profile,ua);t=c.pages[0];t.goto(URL);ready(t)
 assert t.locator('#pwaBadge').inner_text().startswith(version+' ·')
 for i in range(1,m+1):save_map(t,i)
 ids=[r['id'] for r in maps(t)]
 t.evaluate("voicePriority.value='voice';KinokoVoice.applyPreference()")
 pref0=t.evaluate('({...localStorage})');assert 'voice' in pref0.values()
 for i in range(n):
  t.evaluate("async id=>{await MapStore.setPref('selected',id);MapRender.install(await MapStore.region(id))}",ids[i%m])
  new_record(t,18000 if i==n-1 else 10+i,True,new=i==0,label='旧記録'+str(i))
 before=vault_fingerprint(t);ms=maps_snapshot(t);assert len(before['records'])==n and len(ms['rows'])==m
 normal=pref(t)
 def intact():
  assert vault_fingerprint(t)==before and maps_snapshot(t)==ms
  assert t.evaluate('({...localStorage})')==pref0 and slot(t)==None
 def records(after):
  unlock(t);out=[]
  for i in range(n):
   select(t,i);out.append(digest(t,'restoredRecord'))
   if after:
    binding(t,ids[(n-1-i)%m] if oppo else None,'記録地図' if oppo else '不明')
    tap(t,'replayLast');check(t,'elapsed===restoredRecord.elapsed')
    if i==0:
     tap(t,'heights');t.wait_for_timeout(200);graph_positions(t)
   tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
  tap(t,'historyLock');return out
 expected=records(False)
 stop();tap(t,'pwaOpen');tap(t,'pwaUpdate');wait(t,'!pwaUpdate.disabled',35);check(t,'pwaApply.hidden');tap(t,'pwaClose')
 intact();start(dist);update(t);assert t.locator('#pwaBadge').inner_text().startswith('4.6.3 ·')
 wait(t,f"MapRender.selected()?.id==='{normal}'");intact()
 assert records(True)==expected;intact()
 stop();c.close();c=context(p,profile,ua);c.set_offline(True);t=c.pages[0];t.goto(URL);ready(t)
 wait(t,f"MapRender.selected()?.id==='{normal}'");intact();verify(t);c.close()
 report(f'{version} -> 4.6.3, {m} maps ({len(ms["entries"])} blobs), {n} histories incl 5h. SHA-256 plaintext + ciphertext + map blobs, index, salts, IVs, voice, selected, manifest unchanged. Failed update safe, replay, graph pins, offline relaunch OK.')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--oppo',type=pathlib.Path,required=True);a.add_argument('--aquos',type=pathlib.Path,required=True);a.add_argument('--zip',type=pathlib.Path);args=a.parse_args()
 with tempfile.TemporaryDirectory() as d,sync_playwright() as p:
  tmp=pathlib.Path(d);dist=ROOT
  if args.zip:
   with zipfile.ZipFile(args.zip) as z:
    assert z.testzip()==None
    assert set(z.namelist())=={NAME+'/'+n for n in [*json.loads((ROOT/'package-integrity.json').read_text())['files'],*EXTRA,'SHA256SUMS.txt']}
    z.extractall(tmp)
   dist=tmp/NAME
   for line in (dist/'SHA256SUMS.txt').read_text().splitlines():
    sha,n=line.split('  ');assert hashlib.sha256((dist/n).read_bytes()).hexdigest()==sha
  for oppo,base in [(True,args.oppo),(False,args.aquos)]:
   try:run_upgrade(p,tmp/str(oppo),base.resolve(),dist,oppo)
   finally:stop()
