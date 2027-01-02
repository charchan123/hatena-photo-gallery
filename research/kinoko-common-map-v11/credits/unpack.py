"""Extract public ODbL feature arrays as JSON Lines. Only local verified releases."""
import hashlib,gzip,json,sys,struct
from pathlib import Path
def extract(path,out=None):
 if path.stat().st_size>72000000:raise ValueError('oversize')
 f=path.read_bytes()
 if hashlib.sha256(f).hexdigest() not in [v['fileHash'] for v in json.loads((Path(__file__).resolve().parents[1]/'registry.js').read_text().split('freeze(',1)[1].split(');',1)[0]).values()]:raise ValueError('fixed releases only')
 if f[:8]!=b'KBASE01\n' or hashlib.sha256(f[:-32]).digest()!=f[-32:]:raise ValueError('invalid')
 n=struct.unpack('<I',f[8:12])[0]
 if n>8000000:raise ValueError('metadata')
 h=json.loads(f[12:12+n])
 if h.get('version')!=1:raise ValueError('version')
 off=0;count=0
 for k,(start,size,length,digest) in h['entries'].items():
  if type(start)!=int or start!=off or not 0<size<12000000 or not 16562<=length<=12000000:raise ValueError('range')
  blob=f[12+n+start:12+n+start+size]
  if hashlib.sha256(blob).hexdigest()!=digest:raise ValueError('hash')
  import io
  with gzip.GzipFile(fileobj=io.BytesIO(blob)) as z:plain=z.read(length+1)
  if len(plain)!=length:raise ValueError('length')
  data=plain[16562:];count+=data.count(b'\n')
  if out:out.write(data)
  off+=size
 if off+44+n!=len(f):raise ValueError('size')
 return count
if __name__=='__main__':
 with Path(sys.argv[2]).open('xb') as out:print(extract(Path(sys.argv[1]),out))
