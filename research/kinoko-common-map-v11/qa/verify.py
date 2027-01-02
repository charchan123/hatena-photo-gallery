"""Read only, standard library and cryptography. No application JS dependencies."""
from pathlib import Path as P
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from hashlib import sha256,pbkdf2_hmac
from base64 import b64decode
import struct,json,sys,math
sha=lambda b:sha256(b).hexdigest()
def object_from_pairs(pairs):
 assert len(dict(pairs))==len(pairs)
 return dict(pairs)
def plain(b,passphrase=b'qa-common-11-sample'):
 assert b[:8]==b'KMAPENC1' and 68<len(b)<128*1024*1024
 key=pbkdf2_hmac('sha256',passphrase,b[8:24],600000,32)
 return AESGCM(key).decrypt(b[24:36],b[36:],b[:36])
def check(b,registry):
 assert b[:8]==b'KNMAP43\n'
 n=int.from_bytes(b[8:12],'little');assert 10<n<2097152
 h=json.loads(b[12:12+n],object_pairs_hook=object_from_pairs);body=b[12+n:]
 # Writer places integrity last. Use original UTF-8 so JS exponent formatting need not be emulated.
 assert b[12:12+n].endswith(b',"integrity":"'+h['integrity'].encode()+b'"}')
 assert sha(b[12:12+n].rsplit(b',"integrity":',1)[0]+b'}')==h['integrity']
 c=h['common'];o=c['origin'];source=registry[c['source']]
 assert c['version']==2 and o['base']==source['fileHash'] and o['osm']==source['osmHash'] and o['method']=='local-unsigned'
 assert c['crs']=='EPSG:3857' and c['edition']==source['edition']
 west,south,east,north=c['bounds'];w,s,e,n=source['bounds']
 assert w<=west<east<=e and s<=south<north<=n
 assert c['interval']==[100,50,25][c['quality']]*(2 if c['style']=='route' else 1)
 values=struct.unpack('<65536h',b64decode(h['dem16'],validate=True));assert -3000<=min(values)<=max(values)<=4000
 xyz=[]
 for z in c['levels']:
  assert 12<=z<=15
  N=1<<z;tileX=lambda x:N*(180+x)/360
  tileY=lambda y:N*(1-math.asinh(math.tan(math.radians(y)))/math.pi)/2
  xyz.extend((z,x,y) for y in range(math.floor(tileY(north)),math.ceil(tileY(south))) for x in range(math.floor(tileX(west)),math.ceil(tileX(east))))
 assert xyz==[(i['z'],i['x'],i['y']) for i in h['tiles']]
 at=0
 for t in h['tiles']:
  assert t['offset']==at and t['length']<=262144
  img=body[at:at+t['length']];assert sha(img)==t['sha256'] and img[:2]==b'\xff\xd8' and img[-2:]==b'\xff\xd9'
  at+=len(img)
 assert len(body)==at
 return len(xyz)
if __name__=='__main__':
 root=P(sys.argv[1]);reg=json.loads(P(sys.argv[2]).read_text().split('freeze(',1)[1].split(');',1)[0])
 assert len(reg)==4
 print('tiles public',check((root/'public.kmap').read_bytes(),reg),'encrypted',check(plain((root/'test.kmenc').read_bytes()),reg))
 for name in ['truncated.kmap','lab-only.kmap','damaged.kmenc']:
  b=(root/name).read_bytes()
  try:check(plain(b) if name.endswith('.kmenc') else b,reg)
  except (AssertionError,InvalidTag):print(name,'rejected');continue
  raise AssertionError('invalid sample accepted')
