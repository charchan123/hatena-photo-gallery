"""Offline app thumbnails built separately from existing public URLs.
Network is developer-side only; only raster pixels are written, no input bytes or tags.
Run with pinned portal-data.json as first arg; bounded allowlist, retries and errors recorded."""
import concurrent.futures as cf, hashlib, io, json, re, sys, time, urllib.request, urllib.error
from pathlib import Path
from PIL import Image, ImageOps
from urllib.parse import urlsplit
root=Path(__file__).resolve().parent
out=root/'thumbs';out.mkdir(exist_ok=True)
rows=json.loads(Path(sys.argv[1]).read_bytes())['observations']
pattern=re.compile(r'https://cdn-ak\.f\.st-hatena\.com/images/fotolife/e/exsudoporus_ruber/\d{8}/\d{14}\.(?:jpg|jpeg|png)',re.I)
urls=sorted({x['src'].split('?')[0] for x in rows})
if '--sample' in sys.argv:
    # Only the newest date for isolated UI verification; final delivery retains all fetched thumbnails.
    latest=max(x['capture'].get('date') or '' for x in rows)
    ids=set()
    snap=root/'public-snapshot.json'
    if snap.exists():
        ss=json.loads(snap.read_bytes())
        ids={pid for q in ss['proposals'][:4] for pid in q['photos']}
    urls=sorted({x['src'].split('?')[0] for x in rows if x['capture'].get('date') in (latest,'2026-09-19') or x['observation_id'] in ids})[:45]
def convert(u):
 key=hashlib.sha256(u.encode()).hexdigest();dest=out/(key+'.jpg')
 if dest.exists():
  try:
   with Image.open(dest) as im:
    assert not im.getexif() and not im.info.get('xmp') and max(im.size)<=320
    im.verify()
   return key,'cached'
  except Exception:dest.unlink()
 if not pattern.fullmatch(u):return key,'invalid-url'
 for attempt in range(2):
  try:
   req=urllib.request.Request(u+'?width=320',headers={'User-Agent':'Mozilla/5.0 public-photo-thumbnail local viewer'})
   with urllib.request.urlopen(req,timeout=18) as r:
    if not pattern.fullmatch(r.geturl().split('?')[0]):return key,'redirect-denied'
    raw=r.read(12_000_001)
   if len(raw)>12_000_000:return key,'size-limit'
   with Image.open(io.BytesIO(raw)) as im:
    if im.width*im.height>40_000_000:return key,'pixel-limit'
    im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((320,320),Image.Resampling.LANCZOS)
    clean=Image.new('RGB',im.size);clean.paste(im);clean.save(dest,'JPEG',quality=79,optimize=True)
   with Image.open(dest) as check:
    assert not check.getexif() and not check.info.get('xmp') and not check.info.get('iptc')
   return key,'ok'
  except urllib.error.HTTPError as e:
   if e.code in (403,404,429):return key,'http-'+str(e.code)
   if attempt==1:return key,'http-'+str(e.code)
  except Exception as e:
   if attempt==1:return key,type(e).__name__
  time.sleep(1)
 return key,'error'
results={}
with cf.ThreadPoolExecutor(max_workers=6) as pool:
 for i,(key,status) in enumerate(pool.map(convert,urls),1):
  results[key]=status
  if i%50==0:print(i,len(urls),sum(v in ('ok','cached') for v in results.values()),flush=True)
(root/'thumb-results.json').write_text(json.dumps(results,sort_keys=True,indent=2))
(root/'thumb-index.js').write_text('globalThis.THUMBS=new Set('+json.dumps(sorted(k for k,v in results.items() if v in ('ok','cached')))+');\n')
print('finished',len(results),sum(v in ('ok','cached') for v in results.values()),flush=True)
