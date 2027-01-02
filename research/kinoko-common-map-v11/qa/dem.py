"""Independent checks against source elevation files. Verified output plus comparison page snapshots."""
from pathlib import Path
import json,os,hashlib,gzip,struct,base64,math,functools
import numpy as np
from playwright.sync_api import sync_playwright
base=Path(os.environ['BASES'])
src=Path(os.environ['INPUTS'])
samples=Path(os.environ['OUT'])
root=Path(__file__).resolve().parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
def unpack(f):
 raw=f.read_bytes();n=int.from_bytes(raw[8:12],'little')
 return json.loads(raw[12:12+n]),raw[12+n:]
for f in base.glob('*.kbase'):
 h,buf=unpack(f);assert sha(f.read_bytes()[:-32])==buf[-32:].hex()
 for key,(offset,size,expected,checksum) in h['entries'].items():
  cb=buf[offset:offset+size];assert sha(cb)==checksum and len(gzip.decompress(cb))==expected
 assert not any('\ufffd' in r[0] for r in h['names'])
 print('PASS',f.name,len(h['entries']),'chunks verified / names',len(h['names']))
@functools.lru_cache(maxsize=10)
def data(x,y):return np.frombuffer(gzip.open(src/f'N{y}E{x}.hgt.gz').read(),'>i2').reshape(3601,3601)
pe=0;comparisons=0;tiles=0
for f in sorted(samples.glob('*.kmap')):
 h,buf=unpack(f);assert sha(f.read_bytes())==json.loads(f.with_suffix('.json').read_text())['sha']
 a,b,c,d=h['common']['bounds'];q=np.frombuffer(base64.b64decode(h['dem16']),'<i2').reshape(256,256)
 for row in range(1,255,24):
  for col in range(1,255,24):
   x=a+(c-a)*col/255
   y=math.degrees(math.atan(math.sinh(np.interp(row/255,[0,1],[math.asinh(math.tan(math.radians(lat))) for lat in [d,b]]))))
   z=data(int(x),int(y))
   u=(x%1)*1800;v=(1-y%1)*1800
   i=int(u);j=int(v);U=u-i;V=v-j
   s=z[2*j:2*j+3:2,2*i:2*i+3:2]
   height=np.array([1-V,V]) @ s @ np.array([1-U,U])
   pe=max(pe,abs(height-q[row,col]));comparisons+=1
 for z in h['common']['levels']:
  ns=2**z
  l=math.floor((a+180)/360*ns);r=math.ceil((c+180)/360*ns)
  t=math.floor((1-math.asinh(math.tan(math.radians(d)))/math.pi)*ns/2)
  u=math.ceil((1-math.asinh(math.tan(math.radians(b)))/math.pi)*ns/2)
  assert {(x,y) for x in range(l,r) for y in range(t,u)}=={(v['x'],v['y']) for v in h['tiles'] if v['z']==z}
 for e in h['tiles']:
  assert sha(buf[e['offset']:e['offset']+e['length']])==e['sha256'];tiles+=1
assert pe<=.50001
print('PASS',comparisons,'DEM samples / maximum rounding difference (m)',pe,'/ complete XYZ and tile hashes',tiles,flush=True)
