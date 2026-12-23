"""Compare an unsigned SDK build with the recovered installation APK, excluding only signature records."""
from pathlib import Path
from zipfile import ZipFile
import sys,hashlib
expected='071fc9b0b4040aee9a6ae0a8923e383c39cb0363385c85f3bd35e54c533dca54'
apk,base,dex=map(Path,sys.argv[1:])
assert hashlib.sha256(apk.read_bytes()).hexdigest()==expected
with ZipFile(apk) as a,ZipFile(base) as b:
    assert a.testzip() is None and b.testzip() is None
    assert len(a.namelist())==len(set(a.namelist()))
    assert set(a.namelist())==set(b.namelist())|{'classes.dex','META-INF/TRIAL.SF','META-INF/TRIAL.RSA','META-INF/MANIFEST.MF'}
    for name in b.namelist():assert a.read(name)==b.read(name),name
    assert a.read('classes.dex')==dex.read_bytes()
    print('PASS original signed APK payload equals rebuilt SDK output:',len(b.namelist())+1,'entries')
