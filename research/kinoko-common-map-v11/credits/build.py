"""Build portable public .kbase files. Run only on verified regional inputs."""
from extract import *
import gzip,numpy as np,struct,base64,io,functools,datetime
from PIL import Image,ImageDraw
@functools.lru_cache(maxsize=10)
def raw(y,x):
 f=Path(f'src/N{y}E{x:03d}.hgt.gz')
 with gzip.open(f) as z:a=z.read(3601*3601*2+1)
 assert len(a)==3601*3601*2
 return np.frombuffer(a,dtype='>i2').reshape(3601,3601)
def build(reg,stem,title,bounds=None):
 folder=Path('layers')/reg
 meta=json.loads((folder/'meta.json').read_bytes())
 bounds=bounds or meta['bounds']
 a,b,c,d=[round(k*20) for k in bounds]
 assert a<c and b<d and all(x==y/20 for x,y in zip(bounds,[a,b,c,d]))
 assert all(x>=y for x,y in zip(bounds[:2],meta['bounds'][:2])) and all(x<=y for x,y in zip(bounds[2:],meta['bounds'][2:]))
 names=[t for t in json.loads((folder/'names.json').read_bytes()) if a<=t[2]/5000<c and b<=t[3]/5000<d]
 names.sort(key=lambda k:({'town':0,'peak':1,'place':2}[k[1]],k[0]))
 entries={};offset=0;total=0;largest=0
 packed=Path(stem+'.blocks')
 dem=np.zeros(((d-b)*90,(c-a)*90),dtype=np.int16)
 paths=[]
 with packed.open('wb') as z:
  for i in range(a,c):
   for j in range(b,d):
    x,y=i%20*180,(19-j%20)*180
    block=raw(j//20,i//20)[y:y+181:2,x:x+181:2].astype('<i2')
    u,v=(i-a)*90,(d-j-1)*90
    dem[v:v+90,u:u+90]=block[:90,:90]
    f=folder/f'{i}_{j}'
    blob=block.tobytes()+(f.read_bytes() if f.exists() else b'')
    for line in blob[16562:].splitlines():
     if b'"main"' in line or b'"river"' in line or b'"coast"' in line:
      _,k,_,_,geom=json.loads(line)
      paths.append((k,geom[0]))
    encoded=gzip.compress(blob,compresslevel=5,mtime=0)
    largest=max(largest,len(blob));total+=len(blob)
    entries[f'{i}_{j}']=[offset,len(encoded),len(blob),hashlib.sha256(encoded).hexdigest()]
    z.write(encoded);offset+=len(encoded)
 h,w=dem.shape
 gy,gx=np.gradient(dem.astype(float))
 color=np.array([228,238,210])[None,None,:]+np.clip((gx+gy)*1.9,-62,19)[:,:,None]
 color[dem<=0]=[162,204,217]
 overview=Image.fromarray(np.clip(color,0,255).astype('uint8'))
 draw=ImageDraw.Draw(overview)
 for k,xy in paths:
  draw.line([((x/5000-a)*90,(d-y/5000)*90) for x,y in zip(xy[::2],xy[1::2])],fill='#df9951' if k=='main' else '#478cac',width=max(1,int(w/1100)))
 buf=io.BytesIO();overview.thumbnail((1500,1500));overview.save(buf,'JPEG',quality=87)
 head=encode(dict(version=1,title=title,region=reg,date=datetime.date.today().isoformat(),edition='261228',osmHash=meta['source'],bounds=bounds,entries=entries,names=names,preview=base64.b64encode(buf.getvalue()).decode(),credits='© OpenStreetMap contributors · ODbL 1.0 / Geofabrik • Mapzen Skadi · USGS SRTM/GMTED2010 · NOAA ETOPO1'))
 assert len(head)<8000000 and largest<12000000
 out=Path(stem+'.kbase')
 with out.open('xb') as z,packed.open('rb') as data:
  z.write(b'KBASE01\n'+struct.pack('<I',len(head))+head)
  import shutil
  shutil.copyfileobj(data,z)
  z.flush()
 with out.open('ab') as z:z.write(bytes.fromhex(sha(out)))
 packed.unlink()
 print(stem,dict(header=len(head),expanded=total,largest=largest,size=out.stat().st_size,places=len(names),chunks=len(entries),sha=sha(out)),flush=True)
if __name__=='__main__':
 reg=sys.argv[1]
 if reg=='chubu':build(reg,'fuji','富士山・本栖湖 体験版',[138.4,35.2,138.95,35.65])
 build(reg,reg,{'chubu':'静岡・山梨 広域','kansai':'近畿・京都北部','shikoku':'四国・高松周辺'}[reg])
