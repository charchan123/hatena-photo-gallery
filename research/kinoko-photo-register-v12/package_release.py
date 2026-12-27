"""Build only from staged verified public/synthetic distribution inputs. No network.
Run after CI and local thumbnail verification; no raw inputs or private files included."""
from pathlib import Path
import argparse,hashlib,json,re,zipfile,shutil
from PIL import Image
P=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def archive(path,files):
 with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for name,p in files:
   z.write(p,name)
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None
  assert len(z.namelist())==len(set(z.namelist()))==len(files)
  for name,p in files:
   assert not name.startswith('/') and '..' not in Path(name).parts
   assert z.read(name)==p.read_bytes()
def cleanthumb(p):
 with Image.open(p) as im:
  assert max(im.size)<=320 and not im.getexif() and not im.info.get('xmp') and not im.info.get('iptc');im.verify()
 b=p.read_bytes();i=2;assert b[:2]==b'\xff\xd8'
 while b[i:i+2]!=b'\xff\xda':
  assert b[i]==255;marker=b[i+1];assert marker!=254 and not 225<=marker<=239
  i+=2+int.from_bytes(b[i+2:i+4],'big')
def run(out,shots):
 out.mkdir(parents=True,exist_ok=True)
 snap=json.loads((P/'public-snapshot.json').read_bytes())
 keys={p['thumbKey']:p['url'] for p in snap['photos']}
 files={p.stem:p for p in (P/'thumbs').glob('*.jpg')}
 assert len(keys)==len(files)==938 and set(keys)==set(files)
 for k,f in files.items():
  assert hashlib.sha256(keys[k].encode()).hexdigest()==k;cleanthumb(f)
 idx=json.loads((P/'thumb-index.js').read_text().split('new Set(',1)[1].split(');',1)[0]);assert set(idx)==set(files)
 # Ensure embedded JS is exactly the JSON snapshot. Build script chunks are deterministic.
 head=(P/'public-head.js').read_text().split('globalThis.PUBLIC_HEAD=',1)[1].split(';\n',1)[0]
 data=json.loads(head);data['photos']=[]
 parts=sorted(P.glob('public-part-*.js'))
 for p in parts:data['photos']+=json.loads(p.read_text().split('PUBLIC_ROWS.push(...',1)[1].split(');\n',1)[0])
 assert data==snap
 root_html=(P/'index.html').read_text()
 assert set(re.findall(r'src="(public-part-[^"]+\.js)"',root_html))=={p.name for p in parts}
 assert "connect-src 'none'" in root_html
 legacy=['atlas.js','catalog.js','controller.js','engine.js','guide.js','heritage.js','index.html','preview3.js','sample.csv','start.cmd','style.css','ui.js','workflow.js']
 docs=['README.md','DESIGN.md','RESULTS.md','WINDOWS-CHECK.md','PROGRESS.md','PUBLIC-RESULTS.md','PUBLIC-RESULTS.json','DATA-CONTRACT.md','CONTRACT-VERSION.json','GPS-DESIGN.md','GPS-RESULTS.md','GPS-PRIVACY.md','kinoko-photo-register-v1.2-report.html']
 names=['index.html','start.cmd','style.css','blog.css','blog.js','model.js','public-head.js','thumb-index.js','public-snapshot.json','build_public.py','thumbs.py','test_model.js','test_browser.py','gps_match.py','test_gps.py','test_privacy.py','package_release.py','SOURCES.json',*docs]
 app=[(n,P/n) for n in names]+[(p.name,p) for p in parts]+[('legacy/'+n,P/'legacy'/n) for n in legacy]+[('thumbs/'+f.name,f) for f in sorted(files.values())]
 assert len({n for n,p in app})==len(app)
 secret=re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{35}')
 for n,p in app:
  if p.suffix!='.jpg':assert not secret.search(p.read_bytes()),n
 manifest=P/'PACKAGE-SHA256.txt';manifest.write_text(''.join(sha(f)+'  '+n+'\n' for n,f in sorted(app)),encoding='utf-8')
 app.append((manifest.name,manifest))
 archive(out/'kinoko-photo-register-v1.2.zip',app)
 pngs=sorted(shots.glob('*.png'));assert len(pngs)>=9
 for p in pngs:
  with Image.open(p) as im:im.verify()
 archive(out/'kinoko-photo-register-v1.2-screens.zip',[(p.name,p) for p in pngs])
 for n in docs+['public-snapshot.json']:shutil.copyfile(P/n,out/n)
 sums=out/'SHA256SUMS-photo-v12.txt';sums.write_text(''.join(sha(f)+'  '+f.name+'\n' for f in sorted(out.iterdir()) if f.is_file() and f!=sums),encoding='utf-8')
 for line in sums.read_text().splitlines():
  h,n=line.split('  ',1);assert sha(out/n)==h
 print('PASS',len(app),'app entries,',len(pngs),'screen PNGs, 938 thumbnails, CRC, byte matches, SHA256, secret pattern check')
 print('internal manifest SHA256',sha(manifest))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--shots',type=Path,required=True);a=ap.parse_args();run(a.out,a.shots)
