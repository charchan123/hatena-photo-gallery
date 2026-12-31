from pathlib import Path
import zipfile,hashlib
for f in sorted(Path('upload').glob('*.zip')):
 h=hashlib.sha256(f.read_bytes()).hexdigest()
 assert h in ['270bee37c798fa805ccf32982d6b0efeba0316a568e68bca38c1e2ef31094849','c9d5f05ad8db084fdcb9462f3e641cfbbe1858e27c31c1bd7a3541e958eec9f0','c051c5fac10bc6ee5595ca1f414304e9cfb5c2d3ad169e4eb15b821b9bdfe76d']
 with zipfile.ZipFile(f) as z:
  assert z.testzip()==None
  m='CONTENTS.sha256' if 'review' in f.name else 'PACKAGE-SHA256.txt'
  seen={m}
  for l in z.read(m).decode().splitlines():
   d,p=l.split(None,1)
   assert hashlib.sha256(z.read(p)).hexdigest()==d and p not in seen
   seen.add(p)
  print(f.name,h,len(seen),len(z.namelist()),set(z.namelist())-seen)
