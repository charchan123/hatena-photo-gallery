"""Independent checks against source elevation files. Verified output plus comparison page snapshots."""
from pathlib import Path
import json,os,hashlib,gzip,struct,base64,math,functools
import numpy as np
from playwright.sync_api import sync_playwright
base=Path(os.environ['BASES'])
src=Path(os.environ['INPUTS'])
samples=Path(os.environ['OUT'])
shots=Path(os.environ['SHOTS'])
legacy=Path(os.environ['LEGACY'])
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
with sync_playwright() as w:
 br=w.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 p=br.new_page(offline=True,viewport={'width':1560,'height':660});p.goto((root/'testbench.html').as_uri())
 p.evaluate("""()=>{document.body.style='background:#f4f5ed;color:#16483f;margin:24px;font:16px sans-serif';document.querySelector('input').hidden=true}""")
 for group,title,maps in [
 ('compare','富士山周辺   ｜   同じ山頂付近での比較  ・  切り出し範囲と縮尺に差があります',[(legacy/'summit.kmap','写真登録 1.4  固定地域'),(samples/'fuji-8-1.kmap','共通地図  標準'),(samples/'fuji-8-2.kmap','共通地図  高精細')]),
 ('levels','富士山を中心に 8 km 四方   ｜   各地図の最大詳細度を同じ大きさで表示',[(samples/f'fuji-8-{i}.kmap',name) for i,name in enumerate(['軽量','標準','高精細'])]),
 ('regions','各地の地形と道   ｜   公開地域の試験図  ・  通行可否の判断には使えません',[(samples/(n+'-8-1.kmap'),lab) for n,lab in [('coast','清水海岸'),('kyoto','京都市北部'),('takamatsu','高松市周辺')]])]:
  p.evaluate('''t=>{document.querySelector('main')?.remove();let a=document.createElement('main');document.body.append(a);a.innerHTML='<h2></h2><section style="display:flex;gap:20px"></section><p>© OpenStreetMap contributors · ODbL 1.0 / Geofabrik　　Mapzen · USGS SRTM / GMTED2010 · NOAA ETOPO1</p>';a.querySelector('h2').textContent=t}''',title)
  for file,lab in maps:
   p.set_input_files('input',file)
   p.evaluate('''async t=>{let a=document.createElement('div'),s=await checkPack(document.querySelector('input').files[0]),{s:r,out}=await mosaic(s,s.s.max);let {l,u,t:y,r:x}=geo(s.B),c=canvas(490,490);c.getContext('2d').drawImage(out,(l*r.n-r.x)*256,(y*r.n-r.y)*256,(x-l)*r.n*256,(u-y)*r.n*256,0,0,490,490);a.textContent=t+'　 Z'+s.s.max+'　'+(s.file.size/1e6).toFixed(2)+' MB';a.append(document.createElement('br'),c);document.querySelector('section').append(a)}''',lab)
  p.screenshot(path=shots/(group+'.png'),full_page=True)
 br.close()
print('PASS 3 comparison screens')

