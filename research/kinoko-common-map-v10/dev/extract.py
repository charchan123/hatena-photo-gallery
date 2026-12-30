"""Index public regional OSM features into 0.05 degree cells. No network."""
import sys,osmium as osm,math,time,json,hashlib,collections
from pathlib import Path
from shapely.geometry import shape,mapping,box
from shapely.ops import clip_by_rect
REGIONS={'chubu':(137.4,34.5,139.3,36.),'shikoku':(134.,34.15,134.3,34.5),'kansai':(135.55,35.,135.95,35.35)}
def encode(x):return json.dumps(x,separators=(',',':'),ensure_ascii=False).encode()
def sha(f):
 with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def extract(region,bounds,src,work):
 start=time.monotonic()
 w,s,e,n=bounds
 out=work/region;out.mkdir(exist_ok=False,parents=True)
 pbf=src/(region+'.osm.pbf')
 factory=osm.geom.GeoJSONFactory()
 data=osm.FileProcessor(str(pbf)).with_locations('flex_mem').with_areas(osm.filter.KeyFilter('natural','landuse','water','waterway')).with_filter(osm.filter.KeyFilter('highway','natural','place','landuse','water','waterway','tourism','amenity','railway','mountain_pass'))
 buffers=collections.defaultdict(bytearray);counts=collections.Counter();uid=0;names=[]
 def flush(key):
  with (out/key).open('ab') as h:h.write(buffers[key])
  buffers[key].clear()
 def store(i,j,g):
  key=f'{i}_{j}'
  buffers[key].extend(encode([uid,kind,label,flags,g])+b'\n')
  if len(buffers[key])>=131072:flush(key)
 def flat(line):return [round(v*100000) for p in line for v in p[:2]]
 def emit(rings):
  coords=rings[0]
  if len(coords)<2:return
  xx,yy=zip(*coords);x0=max(int(w*20),math.floor(min(xx)*20));x1=min(round(e*20)-1,math.floor(max(xx)*20))
  y0=max(round(s*20),math.floor(min(yy)*20));y1=min(round(n*20)-1,math.floor(max(yy)*20))
  if x0>x1 or y0>y1:return
  poly=kind in ['lake','urban','wood','grass']
  obj=None
  if len(coords)>800 or (x1-x0+1)*(y1-y0+1)>12:
   obj=shape(dict(type='Polygon' if poly else 'LineString',coordinates=rings if poly else coords))
  else:chunk=list(map(flat,rings))
  for i in range(x0,x1+1):
   for j in range(y0,y1+1):
    if obj is None:store(i,j,chunk);continue
    cut=clip_by_rect(obj,i/20-.00001,j/20-.00001,(i+1)/20+.00001,(j+1)/20+.00001)
    if cut.is_empty:continue
    for item in getattr(cut,'geoms',[cut]):
     if item.geom_type=='Polygon':store(i,j,list(map(flat,mapping(item)['coordinates'])))
     elif item.geom_type=='LineString':store(i,j,[flat(item.coords)])
  counts[kind]+=1
 for f in data:
  t=f.tags
  if f.is_node():
   x,y=f.location.lon,f.location.lat
   if not(w<=x<e and s<=y<n):continue
   kind=('peak' if t.get('natural')=='peak' else 'town' if t.get('place') in ['city','town','village','ward'] else 'place' if 'place' in t else 'trailhead' if t.get('highway')=='trailhead' else t.get('tourism') or t.get('amenity'))
   if kind not in ['peak','town','place','trailhead','parking','toilets','shelter','alpine_hut','wilderness_hut','viewpoint']:continue
   label=(t.get('name:ja') or t.get('name') or '')[:60]
   if not label and kind in ['town','place','peak']:continue
   uid+=1;flags=0
   a,b=round(x*100000),round(y*100000)
   store(int(x*20),int(y*20),[[a,b]])
   if label and kind in ['peak','town','place']:names.append([label,kind,a,b])
   counts[kind]+=1
   continue
  if not f.is_way() and not f.is_area():continue
  if f.is_way():
   hw=t.get('highway')
   kind=('coast' if t.get('natural')=='coastline' else 'river' if t.get('waterway') in ['river','canal'] else 'stream' if t.get('waterway') in ['stream','drain','ditch'] else 'rail' if t.get('railway')=='rail' else 'track' if hw=='track' else 'trail' if hw in ['path','footway','bridleway','steps','cycleway'] else 'main' if hw in ['motorway','trunk','primary','secondary'] else 'road' if hw in ['tertiary','unclassified','residential','living_street','service','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link','pedestrian'] else '')
   if not kind or len(f.nodes)<2:continue
   loc=f.nodes[0].location
   if loc.valid() and not (w-.5<loc.lon<e+.5 and s-.5<loc.lat<n+.5) and len(f.nodes)<5:continue
  else:
   land=t.get('landuse');nat=t.get('natural')
   kind='wood' if land=='forest' or nat=='wood' else 'grass' if nat in ['grassland','scrub'] or land in ['meadow','grass'] else 'lake' if nat=='water' or land in ['reservoir','basin'] or t.get('waterway')=='riverbank' else 'urban' if land in ['residential','commercial','industrial'] else ''
   if not kind:continue
  label=(t.get('name:ja') or t.get('name') or '')[:60];uid+=1
  flags=int(t.get('bridge','no')!='no')+2*int(t.get('tunnel','no')!='no')+4*int(t.get('access') in ['no','private'])
  try:
   if f.is_way():emit([json.loads(factory.create_linestring(f))['coordinates']])
   else:
    for rings in json.loads(factory.create_multipolygon(f))['coordinates']:emit(rings)
  except (RuntimeError,ValueError):counts['error']+=1
 for key in buffers:flush(key)
 (out/'names.json').write_bytes(encode(names))
 meta=dict(region=region,bounds=bounds,source=sha(pbf),pbfBytes=pbf.stat().st_size,counts=counts,seconds=round(time.monotonic()-start,2))
 (out/'meta.json').write_bytes(encode(meta));print(meta,flush=True)
if __name__=='__main__':
 region=sys.argv[1]
 extract(region,REGIONS[region] if len(sys.argv)==2 else list(map(float,sys.argv[2:6])),Path('src'),Path('layers'))
