"""Local WGS84 GeoTIFF elevation -> bounded KNMAP42 shaded relief / contours.
No network. Requires Python 3.10+, numpy, Pillow, contourpy.
Only north-up PixelIsArea EPSG:4326 metre DEM; reject unsupported georeferencing.
"""
import argparse, hashlib, io, json, math, pathlib, struct
import numpy as np
from PIL import Image, ImageDraw
import contourpy
WORLD=2*math.pi*6371008.8

def merc(lat,lon):return (lon+180)/360,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2
def unmerc(u,v):return np.degrees(np.arctan(np.sinh(np.pi*(1-2*v)))),u*360-180

class DEM:
    def __init__(self,path):
        with Image.open(path) as im:
            t=im.tag_v2; keys=t.get(34735,()); g={keys[i]:keys[i+3] for i in range(4,len(keys),4) if keys[i+1]==0 and keys[i+2]==1}
            scale,tie=t.get(33550,()),t.get(33922,())
            if g.get(2048)!=4326 or g.get(1025)!=1 or len(scale)!=3 or len(tie)!=6 or tuple(tie[:3])!=(0.,0.,0.) or min(scale[:2])<=0 or t.get(34264) or im.width*im.height>12_000_000:
                raise ValueError("Unsupported CRS/georeference/size; export north-up EPSG:4326 PixelIsArea metre DEM")
            self.a=np.array(im,dtype=np.float32)
            if self.a.ndim!=2:raise ValueError("Single-band DEM required")
            self.west,self.north=tie[3:5];self.dx,self.dy=scale[:2]
            self.a[self.a==float(t.get(42113,'-32768'))]=np.nan
            self.a[(self.a < -500)|(self.a>9000)]=np.nan
    def sample(self,lat,lon):
        # GeoTIFF area pixels: first sample at top-left + half a cell.
        x=(lon-self.west)/self.dx-.5;y=(self.north-lat)/self.dy-.5
        if np.any(x<0) or np.any(y<0) or np.any(x>=self.a.shape[1]-1) or np.any(y>=self.a.shape[0]-1):
            raise ValueError("Requested tile extends outside elevation coverage")
        i=np.floor(x).astype(int);j=np.floor(y).astype(int);a=x-i;b=y-j
        v=(self.a[j,i]*(1-a)+self.a[j,i+1]*a)*(1-b)+(self.a[j+1,i]*(1-a)+self.a[j+1,i+1]*a)*b
        if not np.isfinite(v).all():raise ValueError("DEM has missing values; choose a fully covered region")
        return v

def render(dem,z,x,y,anchor):
    n=2**z
    # 1-pixel margin, cell centers for colour; common integer tile boundary for contours.
    px=np.arange(-2,259,dtype=float)
    lon=(x+px[None,:]/256)/n*360-180
    lat=unmerc(0,(y+px[:,None]/256)/n)[0]
    h=dem.sample(lat,lon)
    # Hillshade derived from metre slopes, sun NW. No inferred trails/streams.
    m=WORLD*np.cos(np.radians(lat))/n/256
    gy,gx=np.gradient(h);gx/=m;gy/=m
    shade=np.clip((.707+.5*(gx+gy))/np.sqrt(1+gx*gx+gy*gy),0,1)
    hm=(h-anchor)/850
    c=np.stack([220+hm*14,231-hm*4,207-hm*20],axis=-1)
    c=np.clip(c+(shade[...,None]-.65)*40,0,255).astype('uint8')
    im=Image.fromarray(c[2:258,2:258]);g=ImageDraw.Draw(im)
    interval=100 if z<=14 else 50 if z<=16 else 20
    cg=contourpy.contour_generator(x=px,y=px,z=h,line_type='Separate')
    for lev in range(math.ceil(float(h.min())/interval)*interval,math.floor(float(h.max())/interval)*interval+1,interval):
        major=lev%(interval*5)==0
        for line in cg.lines(lev):
            if len(line)>1:g.line([tuple(p) for p in line],fill=(138,105,72) if major else (166,139,104),width=2 if major else 1)
    buf=io.BytesIO();im.save(buf,'JPEG',quality=80,optimize=True,subsampling=0)
    return buf.getvalue()

def build(inp,out,lat,lon,radius,lo,hi,title,attribution,revision,demo=False):
    if not (-80<=lat<=80 and -179<=lon<=179 and 100<=radius<=5000 and 12<=lo<=hi<=18):raise ValueError("Invalid range")
    if not all(0<len(s)<=m for s,m in [(title,80),(attribution,200),(revision,80)]):raise ValueError("Attribution required")
    inp=pathlib.Path(inp);out=pathlib.Path(out)
    if out.exists() or out.suffix.lower()!='.kmap' or inp.resolve()==out.resolve():raise ValueError("New .kmap required")
    u,v=merc(lat,lon);d=radius/(WORLD*math.cos(math.radians(lat)))
    coords=[]
    for z in range(lo,hi+1):
        n=2**z
        coords += [(z,x,y) for x in range(math.floor((u-d)*n),math.ceil((u+d)*n)) for y in range(math.floor((v-d)*n),math.ceil((v+d)*n))]
        if len(coords)>320:raise ValueError("320-tile limit; reduce area or zoom")
    dem=DEM(inp);elevation=float(dem.sample(np.array(lat),np.array(lon)))
    entries=[];payload=bytearray()
    for z,x,y in coords:
        b=render(dem,z,x,y,elevation)
        if len(b)>256*1024 or len(payload)+len(b)>24*1024**2:raise ValueError("Map byte limit")
        entries.append(dict(z=z,x=x,y=y,offset=len(payload),length=len(b),sha256=hashlib.sha256(b).hexdigest(),mime='image/jpeg'));payload.extend(b)
    h=dict(schema=1,kind='local',style='topo',title=title,attribution=attribution,revision=revision,tiles=entries)
    if not demo:h.update(planCenter=[lat,lon],planRadius=radius)
    if demo:h['demoAnchor']=[lat,lon];h['demoRadius']=radius
    raw=json.dumps(h,separators=(',',':'),ensure_ascii=False).encode()
    with out.open('xb') as f:f.write(b'KNMAP42\n'+struct.pack('<I',len(raw))+raw+payload)
    print(f'{len(entries)} tiles; {len(payload)} image bytes; package {out.stat().st_size} bytes')
    return entries

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input');p.add_argument('output');p.add_argument('--lat',type=float,required=True);p.add_argument('--lon',type=float,required=True);p.add_argument('--radius',type=int,default=1000);p.add_argument('--min',type=int,default=14);p.add_argument('--max',type=int,default=17)
    p.add_argument('--title',required=True);p.add_argument('--attribution',required=True);p.add_argument('--revision',required=True);p.add_argument('--rights-confirmed',action='store_true');p.add_argument('--public-demo',action='store_true',help='Only public non-sensitive demonstration locations')
    a=p.parse_args()
    if not a.rights_confirmed:p.error('Confirm source rights first')
    try:build(a.input,a.output,a.lat,a.lon,a.radius,a.min,a.max,a.title,a.attribution,a.revision,a.public_demo)
    except Exception as e:raise SystemExit('Conversion stopped; check CRS, coverage, rights, and limits. No source modification.')
