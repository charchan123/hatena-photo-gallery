"""Local preflight for this single-signer, no-lineage preview. No device changes."""
from pathlib import Path
import re, subprocess, sys,os
def check(apk):
    tools=Path(os.environ['BUILD_TOOLS'])
    cert=subprocess.check_output(['java','-jar',tools/'lib/apksigner.jar','verify','--print-certs',apk],text=True)
    signers=re.findall('certificate SHA-256 digest: ([0-9a-f]+)',cert)
    if len(signers)!=1: raise SystemExit('FAIL signer count')
    aapt='aapt.exe' if os.name=='nt' else 'aapt'
    info=subprocess.check_output([tools/aapt,'dump','badging',apk],text=True,encoding='utf-8')
    pkg,v=re.search(r"package: name='([^']+)' versionCode='(\d+)'",info).groups()
    return pkg,signers[0],int(v)
before,candidate=map(check,sys.argv[1:])
if before[0]!=candidate[0]: raise SystemExit('SEPARATE application ID')
if before[1]!=candidate[1]: raise SystemExit('REJECT signer mismatch')
if before[2]>=candidate[2]: raise SystemExit('REJECT versionCode did not increase')
print('PASS local update preflight; verify on Android separately')
