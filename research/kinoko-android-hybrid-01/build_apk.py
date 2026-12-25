"""Manual Android SDK build. Use a dedicated, externally managed test key."""
import os,sys,subprocess,tempfile,zipfile,hashlib,shutil
from pathlib import Path
root=Path(__file__).resolve().parent
m=root/'app/src/main'
sdk=Path(os.environ['ANDROID_HOME'])
jar=Path(os.getenv('PLATFORM_JAR',str(sdk/'platforms/android-36/android.jar')))
bt=Path(os.getenv('BUILD_TOOLS',str(sdk/'build-tools/36.0.0')))
k=Path(os.environ['KOTLIN_HOME'])
key=Path(os.environ['TRIAL_KEYSTORE']).resolve()
out=root/'build'
out.mkdir(exist_ok=True)
assert key.is_file() and root not in key.parents
def exe(p):
    return str(p)+('.exe' if os.name=='nt' else '')
def call(*args):
    subprocess.run([str(x) for x in args],check=True)
def sign(*args):
    call('java','-jar',bt/'lib/apksigner.jar',*args)
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp)
    xml=(m/'AndroidManifest.xml').read_text(encoding='utf-8')
    (t/'AndroidManifest.xml').write_text(xml.replace('<manifest ','<manifest package="jp.kinoko.hybrid.preview022" '),encoding='utf-8')
    call(exe(bt/'aapt2'),'compile','--dir',m/'res','-o',t/'res.zip')
    call(exe(bt/'aapt2'),'link','-I',jar,'--min-sdk-version',30,'--target-sdk-version',36,
         '--version-code',4,'--version-name','0.2.2','-A',m/'assets','-o',t/'base.apk','--manifest',t/'AndroidManifest.xml',t/'res.zip')
    call('java','-Xmx512m','-cp',k/'lib/*','org.jetbrains.kotlin.cli.jvm.K2JVMCompiler','-kotlin-home',k,
         '-jvm-target','1.8','-classpath',jar,'-d',t/'main.jar',m/'java')
    call('java','-Xmx512m','-cp',bt/'lib/d8.jar','com.android.tools.r8.D8','--min-api',30,'--release',
         '--lib',jar,'--output',t,t/'main.jar',k/'lib/kotlin-stdlib.jar')
    with zipfile.ZipFile(t/'base.apk','a',zipfile.ZIP_DEFLATED) as z:z.write(t/'classes.dex','classes.dex')
    call(exe(bt/'zipalign'),'-f',4,t/'base.apk',t/'aligned.apk')
    apk=out/'kinoko-hybrid-022.apk'
    password=['--ks-pass','file:'+os.environ['TRIAL_PASS_FILE']] if 'TRIAL_PASS_FILE' in os.environ else []
    sign('sign','--ks',key,*password,'--v4-signing-enabled','false','--out',apk,t/'aligned.apk')
    sign('verify','--verbose','--print-certs',apk)
    call(exe(bt/'zipalign'),'-c',4,apk)
    call(exe(bt/'aapt'),'dump','badging',apk)
    print(hashlib.sha256(apk.read_bytes()).hexdigest(),apk.name)
