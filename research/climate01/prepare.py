"""Extract only required pinned public files from local Git. Run from research/climate01."""
import subprocess,hashlib,json,re,os
from pathlib import Path
if not os.environ.get('RAW'):raise SystemExit('Set RAW to a new directory outside Git.')
work=Path(os.environ['RAW']).resolve()
root=Path(subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip()).resolve()
if work.is_relative_to(root):raise SystemExit('Use a separate work directory.')
(work/'p').mkdir(parents=True,exist_ok=True)
pages='e6ad3bf613ad790fa5f25aa670b313eff8a8baed'
main='b75b87c6aa5cf4335cd1b486927ac3682cbc982b'
p3='0ac516eec98cb0d05d1d8196b80c0279eadd27be'
p2='519063890eaa6789e8dd075337b8331653a902b8'
hashes=json.loads(Path('inventory.json').read_bytes())['hashes']
def copy(rev,path,f):
    data=subprocess.check_output(['git','show',rev+':'+path],cwd=root)
    if f in hashes:assert hashlib.sha256(data).hexdigest()==hashes[f]
    if (work/f).exists() and (work/f).read_bytes()!=data:raise ValueError('Existing input differs: '+f)
    (work/f).write_bytes(data)
for f in ('portal-data.json','article-sync-snapshot.json'):copy(pages,f,f)
copy(main,'data/mushroom-master.json','master.json')
copy(main,'data/taxonomy-display-ja.json','display.json')
for f in ('live_model.py','analyze.py','collect.py','results.json'):
    copy(p3,'research/field-observations-phase3/'+f,'p/'+f)
copy(p2,'research/field-observations-phase2/external.py','p/external.py')
copy(p3,'research/field-observations-phase3/ui/boundaries.js','bnd')
