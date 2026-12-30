"""Read-only packaging check for the two fixed public releases. Never expands unknown archives."""
from pathlib import Path,PurePosixPath
from hashlib import sha256
import zipfile,sys
pins={'kinoko-photo-register-v1.4.zip':'270bee37c798fa805ccf32982d6b0efeba0316a568e68bca38c1e2ef31094849',
      'kinoko-map-studio-v1.0.zip':'18eba0976906f081e958780de9e11153cdb27f8693a21b350fdef24afdaf0567'}
def check(path):
 if path.name not in pins or path.stat().st_size>100_000_000 or sha256(path.read_bytes()).hexdigest()!=pins[path.name]:
  raise ValueError('Unrecognized release')
 with zipfile.ZipFile(path) as z:
  items=z.infolist()
  if len(items)>2000 or sum(x.file_size for x in items)>200_000_000:raise ValueError('size')
  names=set()
  for f in items:
   p=PurePosixPath(f.filename)
   if p.is_absolute() or '..' in p.parts or ':' in str(p) or '\\' in str(p) or str(p).casefold() in names or (f.external_attr>>16)&0o170000==0o120000:raise ValueError('path')
   names.add(str(p).casefold())
  if z.testzip():raise ValueError('crc')
  sums=z.read('CONTENTS.sha256' if 'studio' in path.name else 'PACKAGE-SHA256.txt').decode().splitlines()
  for line in sums:
   wanted,name=line.split('  ',1)
   if sha256(z.read(name)).hexdigest()!=wanted:raise ValueError('content')
  print(path.name,len(names),'paths, manifest verified',len(sums))
if __name__=='__main__':
 for x in sys.argv[1:]:check(Path(x))
