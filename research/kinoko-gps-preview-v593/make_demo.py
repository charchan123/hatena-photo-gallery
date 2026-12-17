"""Deterministic, entirely invented photo test assets; no photographs or metadata."""
import base64,io,json,math,random
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
P=Path(__file__).parent
species=[('ベニテングタケ',(180,49,38)),('タマゴタケ',(229,134,38)),('ムラサキヤマドリタケ',(112,83,141)),('未同定',(145,111,67))]
def art(i,variant=0):
    rng=random.Random(i*279+3);w,h=360,240;im=Image.new('RGB',(w,h));d=ImageDraw.Draw(im)
    for y in range(h):
        c=(int(36+y*.21),int(64+y*.16),int(40+y*.08))
        d.line((0,y,w,y),fill=c)
    for _ in range(250):
        x,y=rng.randrange(w),rng.randrange(h);r=rng.randrange(2,20)
        d.ellipse((x-r,y-r/3,x+r,y+r/3),fill=(rng.randrange(48,106),rng.randrange(66,123),rng.randrange(32,78)))
    im=im.filter(ImageFilter.GaussianBlur(3));d=ImageDraw.Draw(im)
    x=150+rng.randrange(-35,45);y=100+rng.randrange(-15,21);color=species[i%4][1]
    d.ellipse((x-54,y+94,x+54,y+112),fill=(38,48,30))
    d.rounded_rectangle((x-18,y+8,x+18,y+105),radius=11,fill=(219,200,163))
    d.line((x+8,y+25,x+8,y+91),fill=(173,145,109),width=4)
    d.ellipse((x-73,y-6,x+73,y+23),fill=(98,69,42))
    d.pieslice((x-74,y-58,x+74,y+57),180,360,fill=color)
    d.ellipse((x-63,y-34,x+23,y-13),fill=tuple(min(255,v+26) for v in color))
    if i%4==0:
        for _ in range(15):
            a,b=rng.randrange(-60,60),rng.randrange(-44,0)
            if (a/70)**2+(b/57)**2<.8:d.ellipse((x+a-4,y+b-2,x+a+4,y+b+2),fill=(244,227,190))
    for _ in range(55):
        a,b=rng.randrange(w),rng.randrange(185,h);d.line((a,b,a+rng.randrange(-10,11),b-rng.randrange(5,20)),fill=(86,106,51),width=2)
    if variant:im=im.resize((240,160))
    return im
def jpeg(im,quality=76):
    b=io.BytesIO();im.save(b,'JPEG',quality=quality,optimize=True);return b.getvalue()
def data(im):
    return 'data:image/jpeg;base64,'+base64.b64encode(jpeg(im)).decode()
photos=[]
groups=[('2025-10-12','架空・森の小径',1.000,2.000,8),('2025-10-12','架空・沢の森',1.055,2.065,5),('2025-09-21','架空・森の小径',1.0005,2.0005,6),('2024-10-05','架空・高原',1.010,2.012,5)]
for gi,(day,region,lat,lon,n) in enumerate(groups):
    for j in range(n):
        i=len(photos);hour=9 if gi!=1 else 13;minute=5+j*5
        coords=j not in (2,4);name=species[(j+gi)%4][0]
        photos.append(dict(id=f'syn-{i+1:03}',kind='JPEG' if j%2 else 'RAW',date=f'{day}T{hour:02}:{minute:02}:00',offset='+09:00',lat=round(lat+j*.00012,6) if coords else None,lon=round(lon+j*.00015,6) if coords else None,alt=840+gi*53+j*7 if coords and j!=1 else None,camera='模擬カメラ A' if j%2==0 else '模擬カメラ B',region=region,names=[name] if name!='未同定' else [],candidate='未同定' if name=='未同定' else '',thumbKey=(j+gi)%4,guide=name if name!='未同定' else '',article='模擬ブログ記事 '+day if j%3==0 else '',research='模擬研究室・候補名あり' if name=='未同定' else ''))
photos.append(dict(id='syn-025',kind='JPEG',date=None,offset=None,lat=None,lon=None,alt=None,camera='模擬カメラ B',region='',names=[],candidate='未同定',thumbKey=3))
# one missing GPS with known region, one not known at all; B is a mock recorded log near syn-003.
photos[4]['region']='架空・森の小径';photos[2]['region']='';photos[10]['region']='';photos[10]['date']='2025-10-12T13:10:45'
log=[dict(date='2025-10-12T09:14:40',offset='+09:00',lat=1.00022,lon=2.00031,accuracy=6,segment=1,paused=False),dict(date='2025-10-12T09:15:20',offset='+09:00',lat=1.00027,lon=2.00035,accuracy=6,segment=1,paused=False)]
(P/'synthetic-photos.json').write_text(json.dumps(dict(schema='kinoko-photo-review-v1',synthetic=True,photos=photos,track=log,thumbnails=[data(art(i)) for i in range(4)]),ensure_ascii=False,separators=(',',':')),encoding='utf8')
# write sample summary from actual scanner with entirely synthetic files and mocked metadata
from photo_scan import run,parse_meta
import tempfile
with tempfile.TemporaryDirectory() as t:
    root=Path(t)/'in';root.mkdir();out=Path(t)/'out'
    for i,p in enumerate(photos):(root/(str(i)+('.jpg' if p['kind']=='JPEG' else '.rw2'))).write_bytes(('synthetic'+str(i)).encode())
    def reader(exe,paths,stop):
        result=[]
        for f in paths:
            p=photos[int(f.stem)]
            m=dict(lat=p['lat'],lon=p['lon'],alt=p['alt'],date=p['date'],offset=p['offset'],model='Mock Camera A' if p['camera'].endswith('A') else 'Mock Camera B',format=p['kind'],exif=True,warning=False,error=False)
            result.append(m)
        return result
    r=run(root,out,'mock',reader=reader,progress=lambda _:None)
    r['synthetic_sample']=True
    (P/'summary-shareable-sample.html').write_text((out/'summary-shareable.html').read_text(encoding='utf8').replace('<h1>写真GPS調査・集計結果</h1>','<h1>写真GPS調査・集計結果（合成サンプル）</h1><p>実写真・実位置ではありません。</p>'),encoding='utf8')
    (P/'summary-shareable-sample.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
