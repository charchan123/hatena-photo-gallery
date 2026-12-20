"""Exercise a freshly unpacked local build after a 4.6 upgrade. Disposable profile only."""
from test_preview46 import *
from package46 import NAME,EXTRA
import hashlib,zipfile

def run(p,tmp,base,dest,ua,maps_count):
    shell=json.loads((ROOT/'package-integrity.json').read_text())['files']
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        assert sorted(z.namelist())==sorted(NAME+'/'+n for n in [*shell,*EXTRA,'SHA256SUMS.txt'])
        z.extractall(tmp)
    dist=tmp/NAME
    for line in (dist/'SHA256SUMS.txt').read_text().splitlines():
        sha,n=line.split('  ')
        assert hashlib.sha256((dist/n).read_bytes()).hexdigest()==sha
        assert (dist/n).read_bytes()==(ROOT/n).read_bytes()
    assert 'node serve-pwa.mjs' in (dist/'start-pwa.cmd').read_text()
    start(base)
    profile=tmp/'profile'
    c=context(p,profile,ua);t=c.pages[0];t.goto(URL);ready(t)
    assert t.locator('#pwaBadge').inner_text().startswith('4.6 ·')
    for i in range(4):new_record(t,10+i,True,new=i==0)
    new_record(t,18000)
    for i in range(1,maps_count+1):save_map(t,i)
    before=vault_fingerprint(t);maps=maps_snapshot(t)
    assert len(before['records'])==5 and len(maps['rows'])==maps_count
    expected=[]
    unlock(t)
    for i in range(5):
        select(t,i);expected.append(digest(t,'restoredRecord'))
        tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
    tap(t,'historyLock')
    stop();tap(t,'pwaOpen');tap(t,'pwaUpdate');wait(t,'!pwaUpdate.disabled',35);check(t,'pwaApply.hidden');tap(t,'pwaClose')
    assert vault_fingerprint(t)==before and maps_snapshot(t)==maps
    start(dist);update(t)
    assert t.locator('#pwaBadge').inner_text().startswith('4.6.1 ·')
    assert (base/'manifest.webmanifest').read_bytes()==(dist/'manifest.webmanifest').read_bytes()
    assert vault_fingerprint(t)==before and maps_snapshot(t)==maps
    unlock(t)
    for i in range(5):
        select(t,i);tap(t,'replayLast');check(t,"elapsed===restoredRecord.elapsed")
        assert digest(t,'restoredRecord')==expected[i]
        tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
    tap(t,'historyLock')
    c.close();stop()
    report(f'ZIP checksums and unpacked Node server; {maps_count} maps + 5 histories (one 5h), failed update safe, 4.6 -> 4.6.1 old passphrase, exact manifest, decrypted all five and identical ciphertext/map fingerprints')
    c=context(p,profile,ua);c.set_offline(True);t=c.pages[0];t.goto(URL);ready(t)
    assert vault_fingerprint(t)==before and maps_snapshot(t)==maps
    unlock(t);select(t);tap(t,'replayLast');check(t,'elapsed===restoredRecord.elapsed');assert digest(t,'restoredRecord')==expected[0];tap(t,'replayHistory');wait(t,'!vaultUnlocked.hidden')
    # Exercise deletion exclusively in the disposable synthetic profile after comparison.
    t.evaluate("window.originalConfirm=window.confirm;window.confirm=()=>false")
    t.locator('#historyRows .danger').first.click()
    assert vault_fingerprint(t)==before
    t.evaluate("window.confirm=originalConfirm")
    t.locator('#historyRows .danger').first.click();wait(t,'!kinokoVaultBusy&&historyRows.children.length===4')
    after=vault_fingerprint(t)
    assert len(after['records'])==4 and all(x in before['records'] for x in after['records'])
    assert maps_snapshot(t)==maps and not external and not errors,(external,errors)
    tap(t,'historyLock');c.close()
    report('server-off browser restart, offline replay, cancel delete and delete one, other ciphertexts and maps unchanged')

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--baseline',type=pathlib.Path,required=True)
    a.add_argument('zip',type=pathlib.Path)
    a.add_argument('--maps',type=int,choices=(2,3),required=True)
    args=a.parse_args()
    try:
        with tempfile.TemporaryDirectory() as d,sync_playwright() as p:
            run(p,pathlib.Path(d),args.baseline.resolve(),args.zip,UA16 if args.maps==3 else UA11,args.maps)
    finally:stop()
