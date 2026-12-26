#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
d=app/src/main/java/jp/kinoko/hybrid
x=$(mktemp -d)
trap 'rm -rf "$x"' EXIT
python3 - "$d/Store.kt" "$x/Store.kt" <<'PY'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
def halt(phase):return 'if(System.getProperty("cut.phase")=="'+phase+'") Runtime.getRuntime().halt(46)'
a='FileOutputStream(tmp).use { it.write(packet); it.fd.sync() }'
b='Files.move(tmp.toPath(),target.toPath(),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING)'
assert s.count(a)==s.count(b)==1
s=s.replace(a,halt("before")+'\nFileOutputStream(tmp).use { it.write(packet,0,packet.size/2);'+halt("partial")+
  '; it.write(packet,packet.size/2,packet.size-packet.size/2); it.fd.sync() }\n'+halt("synced"))
s=s.replace(b,b+'\nif(target.name.startsWith("demo")) { '+halt("committed")+' } else { '+halt("diagnosed")+' }')
Path(sys.argv[2]).write_text(s)
PY
kotlinc "$d/Track.kt" "$d/Checkpoint.kt" "$x/Store.kt" tests/PowerCut.kt -include-runtime -d "$x/cut.jar"
java -Xmx64m -jar "$x/cut.jar"
