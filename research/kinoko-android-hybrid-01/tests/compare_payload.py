"""Compare an unsigned SDK build with the recovered installation APK, excluding only signature records."""
from pathlib import Path
from zipfile import ZipFile
import sys,hashlib
expected='27b05a5e39d7959e9e1b7605b0fdd2984ed3e1908955eff291313e58099c2fb3'
apk,base,dex=map(Path,sys.argv[1:])
assert hashlib.sha256(apk.read_bytes()).hexdigest()==expected
with ZipFile(apk) as a,ZipFile(base) as b:
    assert a.testzip() is None and b.testzip() is None
    assert len(a.namelist())==len(set(a.namelist()))
    assert set(a.namelist())==set(b.namelist())|{'classes.dex','META-INF/TRIAL.SF','META-INF/TRIAL.RSA','META-INF/MANIFEST.MF'}
    for name in b.namelist():assert a.read(name)==b.read(name),name
    assert a.read('classes.dex')==dex.read_bytes()
    print('PASS original signed APK payload equals rebuilt SDK output:',len(b.namelist())+1,'entries')
