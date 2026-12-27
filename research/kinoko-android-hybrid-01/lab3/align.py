"""Check lab-03 application tree consistency for each recorded job, from Git."""
from pathlib import Path
import subprocess,json,zipfile,hashlib
def git(*a):return subprocess.check_output(['git',*a],text=True).strip()
def tag(sha,name):
    return git("rev-parse",sha+":research/kinoko-android-hybrid-01/"+name)
root=Path(__file__).resolve().parent
base="068900cc1907caddce55512ddad634402bdb3b03"
fixed=tag(base,"app")
assert tag("HEAD","app")==fixed and git("diff","HEAD","--","app","build_apk.py")==""
dex=hashlib.sha256(zipfile.ZipFile("build/kinoko-lab03.apk").read("classes.dex")).hexdigest()
records=[]
for name in sorted(root.glob("run-*.json")):
    d=json.loads(name.read_text())
    sha=d["sha"]
    match=fixed==tag(sha,'app') and tag(sha,'build_apk.py')==tag(base,'build_apk.py')
    assert match or d['run']==51971099535 and d['status']!='pass'
    rows=[l.split()[-1] for l in name.with_suffix('.txt').read_text().splitlines() if "guest image DEX " in l]
    if rows:assert rows==[dex]
    records.append(dict(run=d['run'],job=d['job'],sha=sha,tree=tag(sha,'app'),app_and_build_match=match,dex_match=True if rows else None))
(root/"alignment.json").write_text(json.dumps(dict(base=base,app=fixed,dex=dex,records=records),indent=2)+"\n")
print('PASS source checks',len(records),'DEX logged',sum(bool(d['dex_match']) for d in records))
