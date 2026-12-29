"""Offline build. From the bounded OSM layers prepared with extract_jp.sh, and public DEM cache. No private inputs."""
from build_maps import *
from PIL import ImageDraw, ImageFont
from collections import Counter
import contourpy
root=Path('domestic')
catalog=json.loads(Path('catalog14.js').read_text().split('=',1)[1].strip(';\n'))
out=Path('cartography');out.mkdir(exist_ok=True)
stats={}
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def pt(lon,lat):
 return (lon+180)/360*4096,(1-math.asinh(math.tan(lat*math.pi/180))/math.pi)*2048
def make(code,title,tx,ty,dem_path):
 a=np.asarray(Image.open(dem_path).convert('RGB'),float)
 dem=(a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768).round().astype('<i2')
 z=zoom(dem.astype(float),4,order=1)
 gradY,gradX=np.gradient(gaussian_filter(z,1.5))
 shade=np.clip((gradY+gradX)*13,-80,38)
 forest=Image.new('L',(1024,1024));wood=ImageDraw.Draw(forest)
 items=[];labels=[];counts=Counter()
 def xy(pair):
  u,v=pt(*pair);return round((u-tx)*1024),round((v-ty)*1024)
 for layer in ['multipolygons','lines','points']:
  for f in json.loads((root/(layer+'.geojson')).read_text())['features']:
   g=f['geometry'];p=f['properties'];name=p.get('name','');kind=g['type']
   if kind=='Point':
    i,j=xy(g['coordinates'])
    if 0<=i<1024 and 0<=j<1024 and name:
     mountain='peak' in str(p.get('other_tags'))
     labels.append((0 if mountain else 2,i,j,('▲ ' if mountain else '')+name));counts['peak' if mountain else 'place']+=1
    continue
   for geom in (g['coordinates'] if kind.startswith('Multi') else [g['coordinates']]):
    poly='Polygon' in kind
    coords=list(map(xy,geom[0] if poly else geom))
    if len(coords)<2 or any(min(axis)>1024 or max(axis)<0 for axis in zip(*coords)):continue
    path=p.get('highway')
    tag=('water' if p.get('natural')=='water' else 'wood') if poly else ('stream' if p.get('waterway') else 'trail' if path in ('footway','path','bridleway','steps') else 'track' if path=='track' else 'major' if path in ('primary','secondary','trunk','motorway') else 'road')
    counts[tag]+=1
    if tag=='wood':
     if p.get('landuse')=='forest' or p.get('natural')=='wood':
      wood.polygon(coords,fill=1)
      for hole in geom[1:]:wood.polygon(list(map(xy,hole)),fill=0)
     continue
    items.append((tag,coords))
    if name and len(name)<=14 and tag in ['water','major','track','stream','trail','road']:
     i,j=coords[len(coords)//2]
     if tag=='water':i,j=map(lambda a:round((min(a)+max(a))/2),zip(*coords))
     labels.append((1 if tag=='water' else 3,i,j,name))
 base=np.dstack([212+shade,225+shade,184+shade])-np.array(forest)[:,:,None]*[43,21,22]
 if code=='summit':base+=np.clip((z-2300)/900,0,1)[:,:,None]*[32,-9,12]
 im=Image.fromarray(np.clip(base,0,255).astype('uint8'))
 d=ImageDraw.Draw(im,'RGBA')
 interval=50 if code=='summit' else 25
 cg=contourpy.contour_generator(z=z)
 for elev in range(0,4000,interval):
  for a in cg.lines(elev):
   if len(a)>1:d.line([tuple(i) for i in a],fill=(110,79,49,125 if elev%100==0 else 60),width=1)
 for typ in ['water','stream','road','major','track','trail']:
  for tag,q in items:
   if tag!=typ:continue
   if typ=='water':d.polygon(q,fill='#8bd2e9',outline='#428eaf')
   elif typ=='stream':d.line(q,fill='#298dc6',width=2)
   elif typ in ['major','road']:
    thick=typ=='major';d.line(q,fill='#796953',width=6 if thick else 3);d.line(q,fill='#ffca6d' if thick else '#fff9ed',width=4 if thick else 1)
   else:
    run=0
    for (x,y),(i,j) in zip(q,q[1:]):
     n=math.ceil(math.hypot(x-i,y-j))
     for a in range(n):
      if run%9<6:
       u,v=x+(i-x)*a/n,y+(j-y)*a/n;d.rectangle((u,v,u+1,v+1),fill='#9a5e32' if typ=='track' else '#b12c51')
      run+=1
 placed=[];seen=set()
 for rank,x,y,name in sorted(labels):
  if name in seen or not 8<y<1000:continue
  f=ImageFont.truetype(font,18 if rank<2 else 15,index=0)
  w=d.textlength(name,font=f)
  x=round(x-w/2)
  if x<0 or x+w>=1024 or any(abs(y-v)<24 and not(x+w<u-6 or x>r+6) for u,v,r in placed):continue
  d.text((x,y),name,font=f,fill='#153b33' if rank!=1 else '#104d77',stroke_width=2,stroke_fill='#fffff4')
  placed.append((x,y,x+w));seen.add(name)
 stats[code]={'counts':dict(counts),'names':sorted(seen),'interval':interval}
 im.save(root/(code+'.png'))
 head=dict(schema=1,kind='local',style='topo',title=title,attribution='© OpenStreetMap contributors (ODbL) https://www.openstreetmap.org/copyright | Mapzen / USGS SRTM',revision='2026-12-30-jp1',tiles=[],dem16=encode(dem.tobytes()))
 data=b''
 for v in range(4):
  for u in range(4):
   b=io.BytesIO();im.crop((u*256,v*256,(u+1)*256,(v+1)*256)).save(b,'JPEG',quality=91,subsampling=0);raw=b.getvalue()
   head['tiles'].append(dict(z=14,x=tx*4+u,y=ty*4+v,offset=len(data),length=len(raw),sha256=sha(raw),mime='image/jpeg'));data+=raw
 h=json.dumps(head,separators=(',',':'),ensure_ascii=False).encode()
 binary=b'KNMAP42\n'+struct.pack('<I',len(h))+h+data
 (out/(code+'.kmap')).write_bytes(binary)
 Path('tiles-'+code+'.js').write_text('globalThis.RASTERS??={};RASTERS.'+code+'="'+encode(binary)+'";\n')
 lat=lambda y:math.degrees(math.atan(math.sinh(math.pi*(1-2*y/4096))))
 lon=lambda x:x*360/4096-180
 catalog[code]=dict(title=title,x=tx*4,y=ty*4,z=14,w=4,h=4,bytes=len(binary),sha=sha(binary),bounds=[round(v,5) for v in [lon(tx),lat(ty+1),lon(tx+1),lat(ty)]],jp=True)
 print(code,len(binary),counts,len(seen))
make('motosu','本栖湖北部・中ノ倉',3624,1615,root/'1615.png')
make('asagiri','竜ヶ岳・朝霧高原',3624,1616,root/'1616.png')
make('summit','富士山・登山道',3626,1617,Path('cache14/d3626-1617'))
Path('catalog14.js').write_text('const MAPS='+json.dumps(catalog,ensure_ascii=False,indent=2)+';\n')
Path('MAP-JP.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
