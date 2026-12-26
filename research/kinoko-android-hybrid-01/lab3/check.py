"""Host layers. A results file is written on every completed command, including on failure."""
import os,pathlib,datetime,subprocess,json,sys,re
root=pathlib.Path(__file__).resolve().parents[1]
os.chdir(root)
out=root/'build'/'lab3'
out.mkdir(parents=True,exist_ok=True)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
sha=os.getenv('SUBJECT') or subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
assert re.fullmatch('[0-9a-f]{40}',sha)
env=dict(os.environ,SYNTHETIC_FIXTURE=str(out/'trace'),SCREEN_DIR=str(out/'screens'))
cases={'bridge':[sys.executable,'tests/bridge.py'],'schema':['bash','tests/schema.sh'],'unit':['bash','tests/unit.sh'],'cut':['bash','tests/cut.sh'],'replay':['bash','lab/replay.sh'],
       'framework':[sys.executable,'tests/framework.py'],'panel':[sys.executable,'tests/panel.py'],
       'audit':[sys.executable,'tests/audit.py','build/kinoko-lab03.apk',os.getenv('BUILD_TOOLS','')]}
chosen=sys.argv[1:] or ['unit','cut','replay','framework','panel']
assert set(chosen)<=cases.keys()
bad=0
for key in chosen:
    if key=='panel' and not (out/'trace').is_file():raise SystemExit('run unit first')
    r=dict(start=now(),sha=sha,layer=key,platform=sys.platform,rerun='python lab3/check.py '+key)
    p=subprocess.run(cases[key],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    rows=[v for v in p.stdout.splitlines() if re.match(r'^(PASS |OK \(|external requests|fixed sleep input|virtual min=)',v)]
    r.update(end=now(),exit=p.returncode,observations=rows,status='fail' if p.returncode else 'pass')
    if p.returncode:
        bad+=1
        r.update(reason=next((v.strip() for v in p.stdout.splitlines() if re.search('AssertionError|Exception|error:|FAILED',v)),'see local output')[:180])
        print(p.stdout[-800:])
    (out/(key+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(key,r['status'],len(rows),flush=True)
sys.exit(int(bad>0))
