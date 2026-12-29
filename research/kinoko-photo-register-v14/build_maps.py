"""Developer-only. Fixed public samples. Keep the cache to resume. No user input or vault access."""
from pathlib import Path
import hashlib,subprocess,struct,math,time,json,base64,io
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter,zoom
folder=Path('maps');folder.mkdir(exist_ok=True)
maps=[('valley','ヨセミテ渓谷',14,2748,6333,4,3),('lake','クレーター湖',13,1315,3011,4,3),('fuji','富士山',14,14504,6468,4,4)]
sources={}
def get(name,url):
 p=folder/name
 if not p.exists():
  tmp=folder/'part'
  print(name,flush=True)
  subprocess.run(['curl','--max-time','35','--retry','2','-fsS',url,'-o',str(tmp)],check=True)
  with Image.open(tmp) as im:assert im.size==(256,256);im.verify()
  tmp.replace(p);time.sleep(.3)
 sources[url]=hashlib.sha256(p.read_bytes()).hexdigest()
 return p
def topo(z,x,y):
 return get(f't{z}-{x}-{y}',f'https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}')
def dem(x,y):
 t=get(f'd{x}-{y}',f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/12/{x}/{y}.png')
 a=np.array(Image.open(t).convert('RGB'),float)
 return a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
def encode(x):return base64.b64encode(x).decode()
def sha(x):return hashlib.sha256(x).hexdigest()
def build():
 info={};out=Path('cartography');out.mkdir(exist_ok=True)
 for k,title,z,x,y,w,h in maps:
  n=2**(z-12)
  grid=np.block([[dem(u,v) for u in range(x//n,(x+w-1)//n+1)] for v in range(y//n,(y+h-1)//n+1)])
  i,j=x%n*256//n,y%n*256//n
  grid=grid[j:j+256*h//n,i:i+256*w//n].round().astype('<i2')
  terrain=zoom(grid.astype(float),n,order=1)
  dy,dx=np.gradient(gaussian_filter(terrain,2))
  shade=np.clip((dy+dx)*12,-70,45)
  bands=np.array([np.interp(terrain,[1600,2400,3100,3800],s) for s in [[99,187,221,255],[160,196,194,250],[137,148,167,242]]])
  ink=np.abs((terrain+50)%100-50)<np.maximum(1,np.hypot(dy,dx)*0.6)
  image=Image.fromarray(np.clip(bands+shade-ink*45,0,255).astype('uint8').transpose(1,2,0))
  label='Map services and data available from U.S. Geological Survey, National Geospatial Program. DEM: Mapzen / USGS '+('SRTM' if k=='fuji' else '3DEP')
  header=dict(schema=1,kind='local',style='topo',title=title,attribution=label,revision='2026-12-30-v1',tiles=[],dem16=encode(grid.tobytes()))
  data=b''
  for v in range(h):
   for u in range(w):
    if k=='fuji':
     b=io.BytesIO();image.crop((u*256,v*256,(u+1)*256,(v+1)*256)).save(b,'JPEG',quality=89);raw=b.getvalue()
    else:raw=topo(z,x+u,y+v).read_bytes()
    assert raw[:3]==b'\xff\xd8\xff'
    header['tiles'].append(dict(z=z,x=x+u,y=y+v,offset=len(data),length=len(raw),sha256=sha(raw),mime='image/jpeg'))
    data+=raw
  head=json.dumps(header,separators=(',',':'),ensure_ascii=False).encode()
  binary=b'KNMAP42\n'+struct.pack('<I',len(head))+head+data
  (out/(k+'.kmap')).write_bytes(binary)
  Path('tiles-'+k+'.js').write_text('globalThis.RASTERS??={};RASTERS.'+k+'="'+encode(binary)+'";\n')
  lat=lambda Y:math.degrees(math.atan(math.sinh(math.pi*(1-2*Y/2**z))))
  lon=lambda X:X*360/2**z-180
  info[k]=dict(title=title,x=x,y=y,z=z,w=w,h=h,bytes=len(binary),sha=sha(binary),bounds=[round(a,5) for a in [lon(x),lat(y+h),lon(x+w),lat(y)]])
  print(k,info[k],grid.min(),grid.max())
 Path('catalog14.js').write_text('const MAPS='+json.dumps(info,ensure_ascii=False,indent=2)+';\n')
 Path('MAP-ORIGINS.json').write_text(json.dumps(sources,indent=2)+'\n')
if __name__=='__main__':build()
