"""Development side only. Verifies fixed public regions. No viewer inputs accepted."""
from extract import REGIONS,sha,extract
from build import build
from pathlib import Path
import subprocess,json,sys,os,shutil
here=Path(__file__).resolve().parent
manifest=json.loads((here/'origins.json').read_text())
def run(region,download):
 assert region in REGIONS
 src=Path('src');src.mkdir(exist_ok=True)
 for n,desc in manifest.items():
  if n.endswith('.pbf') and not n.startswith(region+'.'):continue
  if n.endswith('.gz') and (n[4:] not in ['137.hgt.gz','138.hgt.gz','139.hgt.gz'] if region=='chubu' else n!=dict(kansai='N35E135.hgt.gz',shikoku='N34E134.hgt.gz')[region]):continue
  p=src/n;tmp=p.with_suffix(p.suffix+'.part')
  if not p.exists() and download:
   if tmp.exists():raise SystemExit('Check pending .part before retry')
   print('Fetching public region',n,flush=True)
   subprocess.run(['curl','--proto','=https','--proto-redir','=https','-fSL','--max-time','1800','-o',str(tmp),desc['url']],check=True)
   if sha(tmp)!=desc['sha256']:raise SystemExit('Different release. Not installed.')
   tmp.rename(p)
  if not p.is_file() or p.stat().st_size!=desc['bytes'] or sha(p)!=desc['sha256']:raise SystemExit('Missing or modified public source: '+n)
 print('Verified',region)
if __name__=='__main__':
 region=sys.argv[1];mode=sys.argv[2]
 if region not in REGIONS or mode not in ['fetch','check','build']:raise SystemExit('Use chubu|kansai|shikoku and fetch|check|build')
 run(region,mode=='fetch')
 if mode=='build':
  path=Path('layers')/region/'meta.json'
  if not path.exists():extract(region,REGIONS[region],Path('src'),Path('layers'))
  if json.loads(path.read_text())['source']!=manifest[region+'.osm.pbf']['sha256']:raise SystemExit('Wrong source')
  subprocess.run([sys.executable,str(here/'build.py'),region],check=True)
  if region=='chubu':subprocess.run([sys.executable,str(here/'embed.py')],check=True)
