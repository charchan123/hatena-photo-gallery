"""Offline image-match candidate tool; optional Pillow. No network; no write to inputs.
Prototype is intended for synthetic images or user-approved local PC work only.
"""
from pathlib import Path
from math import cos,pi
from hashlib import sha256
import io
from PIL import Image,ImageOps
Image.MAX_IMAGE_PIXELS=80_000_000
def signature(path):
    h=sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    with Image.open(path) as im:
        if im.width*im.height>80_000_000:raise ValueError('image too large')
        im=ImageOps.exif_transpose(im).convert('L')
        d=list(im.resize((9,8),Image.Resampling.LANCZOS).getdata())
        dh=sum((d[y*9+x]>d[y*9+x+1])<< (y*8+x) for y in range(8) for x in range(8))
        pix=list(im.resize((32,32),Image.Resampling.LANCZOS).getdata())
        coeff=[[cos((2*x+1)*u*pi/64) for x in range(32)] for u in range(8)]
        rows=[[sum(pix[y*32+x]*coeff[u][x] for x in range(32)) for u in range(8)] for y in range(32)]
        low=[sum(rows[y][u]*coeff[v][y] for y in range(32)) for v in range(8) for u in range(8)][1:]
        med=sorted(low)[len(low)//2];ph=sum((z>med)<<i for i,z in enumerate(low))
    return h.hexdigest(),dh,ph
def compare(query,reference):
    sha,d,p=query;rs,rd,rp=reference
    return dict(exact=sha==rs,dhash=(d^rd).bit_count(),phash=(p^rp).bit_count())
def candidates(query,index,limit=10):
    results=[]
    for id,ref in index.items():
        m=compare(query,ref);score=m['dhash']+m['phash']
        if m['exact'] or (m['dhash']<=12 and m['phash']<=12):
            results.append(dict(id=id,**m,score=score,confidence='完全一致（バイト）' if m['exact'] else '類似候補・要確認'))
    results.sort(key=lambda x:(not x['exact'],x['score'],x['id']))
    if len(results)>=2 and not results[0]['exact'] and results[1]['score']-results[0]['score']<=6:
        for x in results[:2]:x['confidence']='曖昧・複数候補'
    return results[:limit]
