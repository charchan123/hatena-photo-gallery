from pathlib import Path as P
from hashlib import sha256
import sys,gzip,struct,json,base64,collections,array
def sha(b):return sha256(b).hexdigest()
root=P(sys.argv[1]); origin=P(sys.argv[2])
orig=json.loads(P(sys.argv[3]).read_bytes())
for name,o in orig.items():
 b=(origin/name).read_bytes()
 assert len(b)==o['bytes'] and sha(b)==o['sha256']
print('raw verified',len(orig))
pins={}
for file in sorted(root.glob('*.kbase')):
 b=file.read_bytes();n=int.from_bytes(b[8:12],'little');m=json.loads(b[12:12+n]);data=b[12+n:-32]
 assert sha(b[:-32])==b[-32:].hex() and m['osmHash']==orig[m['region']+'.osm.pbf']['sha256']
 pins[b[-32:].hex()]={k:m[k] for k in ('bounds','region','date','edition','osmHash')}
 pins[b[-32:].hex()].update(length=len(b),fileHash=sha(b))
 low=4000;high=-4000;count=0;largest=0;total=0;vertices=0;longest=0;delta=0
 for key,(offset,size,l,ch) in m['entries'].items():
  packed=data[offset:offset+size];assert sha(packed)==ch
  raw=gzip.decompress(packed);assert len(raw)==l
  total+=l;largest=max(l,largest);g=array.array('h',raw[:16562]);low=min(low,min(g));high=max(high,max(g))
  i,j=map(int,key.split('_'))
  for line in raw[16562:].splitlines():
   ident,k,t,f,paths=json.loads(line);count+=1
   for path in paths:
    longest=max(longest,len(path));vertices+=len(path)//2
    x=path[::2];y=path[1::2];delta=max(delta,i*5000-max(x),j*5000-max(y),min(x)-(i+1)*5000,min(y)-(j+1)*5000)
 print(file.name,len(m['entries']),low,high,count,total,largest,vertices,longest,delta,flush=True)
P('registry.js').write_text('const sources=Object.freeze('+json.dumps(pins,indent=1)+');\n')
