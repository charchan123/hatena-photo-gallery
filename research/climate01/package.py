"""Create a local-only package in RAW, verify contents and reopen extracted HTML."""
from pathlib import Path
from weather import R
import shutil,hashlib,sys,os,zipfile,subprocess,tempfile
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'kinoko-climate01'
    for name in ('code','data/p','screens'):(root/name).mkdir(parents=True,exist_ok=True)
    for pat in ['*.md','*.json','*.csv','*.sql']:
        for file in Path('.').glob(pat):shutil.copy2(file,root/file.name)
    for file in [*Path('.').glob('*.py'),Path('template.html')]:shutil.copy2(file,root/'code'/file.name)
    for stem in ('events counts audit daily features exceptions episodes statistics prior_years ranks voucher_counts voucher_search regions species ecology-sources jma extra normals jma-sources extra-sources').split():
        shutil.copy2(R/(stem+'.csv'),root/'data')
    for station in ['47654','0989','47640']:
        for series in ['era5','era5_land']:shutil.copy2(R/(station+series+'.json'),root/'data')
    for rel in ['p/live_model.py','layers.json']:shutil.copy2(R/rel,root/'data'/rel)
    shutil.copy2(R/'index.html',root)
    for p in (R/'screens').glob('*.png'):shutil.copy2(p,root/'screens')
    assert len(list((root/'screens').glob('*.png')))==8
    assert all(f.suffix not in ('.tif','.dem','.jpg','.sqlite','.gsj') for f in root.rglob('*'))
    (root/'SHA256SUMS.txt').write_text(''.join(f'{digest(p)}  {p.relative_to(root)}\n' for p in sorted(root.rglob('*')) if p.is_file()))
    z=R/'kinoko-climate01.zip'
    with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as a:
        for p in sorted(root.rglob('*')):
            if p.is_file():a.write(p,p.relative_to(root))
    x=Path(tmp)/'unpacked'
    with zipfile.ZipFile(z) as a:
        assert a.testzip() is None
        a.extractall(x)
        print('ZIP CRC OK',len(a.namelist()),flush=True)
    for line in (x/'SHA256SUMS.txt').read_text().splitlines():
        expected,rel=line.split('  ')
        assert expected==digest(x/rel),rel
    print('SHA-256 OK',flush=True)
    subprocess.run([sys.executable,'code/offline.py'],cwd=x,check=True)
    subprocess.run([sys.executable,'code/browser_test.py',str(x),'--verify'],cwd=x,check=True)
    print('Verified',digest(z))
