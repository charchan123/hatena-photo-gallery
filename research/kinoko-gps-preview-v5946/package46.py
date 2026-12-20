"""Build the offline Windows bundle from an allowlist, independent of working files."""
import argparse, hashlib, json, pathlib, zipfile
ROOT=pathlib.Path(__file__).resolve().parent
NAME='kinoko-gps-preview-v59462'
EXTRA="""package-integrity.json start-pwa.cmd serve-pwa.mjs
build-terrain.cmd build-terrain-gui.py build-terrain.py convert-map.cmd convert-map.py
fuji-terrain-demo.kmap SOURCE-LICENSE.md README.md UPDATE46.md FIELD46.md
RESULTS46.md PROGRESS46.md FIX461.md FIX462.md CHECKLIST-OPPO462.md CHECKLIST-AQUOS462.md TEST-OUTPUT462.txt""".split()

def bundle(dest):
    shell=json.loads((ROOT/'package-integrity.json').read_text())['files']
    data={n:(ROOT/n).read_bytes() for n in [*shell,*EXTRA]}
    hashes={name:hashlib.sha256(b).hexdigest() for name,b in data.items()}
    for name,meta in shell.items():
        if meta['sha256']!=hashes[name]:raise ValueError('Run node build-release.mjs before packaging')
    data['SHA256SUMS.txt']=''.join(f'{sha}  {n}\n' for n,sha in hashes.items()).encode()
    with zipfile.ZipFile(dest,'w') as z:
        for name,b in data.items():
            el=zipfile.ZipInfo(NAME+'/'+name,(2026,12,20,0,0,0))
            el.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(el,b)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        assert all(z.read(NAME+'/'+name)==b for name,b in data.items())
    print(len(data),'entries verified',hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('dest',type=pathlib.Path)
    bundle(parser.parse_args().dest)
