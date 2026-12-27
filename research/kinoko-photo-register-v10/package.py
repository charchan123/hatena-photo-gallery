"""Package only the reviewed trial source and test-generated synthetic screenshots."""
from pathlib import Path as P
import os,zipfile,hashlib,shutil,json,re
root=P(__file__).parent
tmp=P(os.environ['RUNNER_TEMP'])
dst=P('delivery');dst.mkdir(exist_ok=True)
files=['index.html','style.css','atlas.js','catalog.js','engine.js','controller.js','ui.js','workflow.js','guide.js','preview3.js','heritage.js','sample.csv','start.cmd','README.md','README-V10.md','DESIGN.md','RESULTS.md','RESULTS-V10.md','WINDOWS-CHECK.md','PROGRESS.md','test.py','test_v11.py']
for n in ['README.md','DESIGN.md','WINDOWS-CHECK.md','PROGRESS.md']:shutil.copyfile(root/n,dst/n)
report=(root/'RESULTS.md').read_text()+'\n## CI実行証跡\n生成元 '+os.environ['SUBJECT']+'\n\n'
for f in ('baseline.txt','regression.txt','v11.txt'):
 report+='### '+f+'\n```text\n'+(tmp/f).read_text()+'\n```\n'
(dst/'RESULTS.md').write_text(report)
def zipit(name,parts):
 with zipfile.ZipFile(dst/name,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(parts.items()):
   assert not n.startswith('/') and '..' not in P(n).parts and not re.search(rb'-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[a-zA-Z0-9]{30,}',b),n
   z.writestr(n,b)
 with zipfile.ZipFile(dst/name) as z:
  assert not z.testzip() and len(z.namelist())==len(parts) and all(z.read(n)==b for n,b in parts.items())
shots={f.name:f.read_bytes() for f in (tmp/'shots11').glob('*.png')}
assert len(shots)==10
parts={n:(dst/n).read_bytes() if (dst/n).exists() else (root/n).read_bytes() for n in files}
assert len(parts)==len(files)
zipit('kinoko-photo-register-v1.1.zip',parts)
zipit('kinoko-photo-register-v1.1-screens.zip',shots)
(dst/'SHA256SUMS-photo-v11.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in sorted(dst.iterdir()) if p.is_file()))
print((dst/'SHA256SUMS-photo-v11.txt').read_text())
